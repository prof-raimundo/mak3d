"""Servidor REST FastAPI headless do mak3d Studio (`v2.5.0`) com fila assíncrona de jobs."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import threading
from typing import Any
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from core.exportador import FORMATOS_SUPORTADOS, exportar_modelo
from core.materiais import ACABAMENTOS_METAL, PRESETS_PBR, obter_materiais
from core.paths import SAIDA_DIR, garantir_diretorio_saida, gerar_caminho_saida
from core.pecas import ConfiguracaoPC, construir_pc_completo
from core.plugins import obter_registro_plugins
from core.validador import ResultadoValidacao, validar_geometria
from motor_depth_v2 import detectar_backends_disponiveis
from motor_reconstrucao_360 import detectar_hardware_ia, reconstruir_imagem_360

VERSAO_API = "2.5.0"


class HardwareRequest(BaseModel):
    peca_id: str = Field(..., description="ID da peça nativa ou plugin (ex: ssd_nvme, gpu, suporte_gpu_rgb)")
    formato: str = Field("glb", description="Formato de saída: glb, gltf, stl ou obj")
    preset_pbr: str = Field("Padrão (Stealth Dark)")
    acabamento_metal: str = Field("Escovado")
    cor_pcb: str | None = None
    cor_metal: str | None = None
    cor_rgb: str | None = None
    parametros: dict[str, Any] = Field(default_factory=dict)


class PCBuildRequest(BaseModel):
    formato_gabinete: str = "Mid-Tower ATX"
    formato_placa_mae: str = "ATX"
    qtd_ram: int = 2
    ram_rgb: bool = True
    incluir_ssd_nvme: bool = True
    formato_hd: str = "3.5"
    gpu_fans: int = 3
    qtd_coolers_frontais: int = 3
    incluir_cooler_traseiro: bool = True
    incluir_water_cooler: bool = True
    incluir_psu: bool = True
    incluir_vidro_lateral: bool = True
    fator_explosao: float = 0.0
    preset_pbr: str = "Padrão (Stealth Dark)"
    acabamento_metal: str = "Escovado"
    formato: str = "glb"


@dataclass
class EstadoJob:
    job_id: str
    tipo: str
    status: str = "pending"
    criado_em: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    concluido_em: str | None = None
    arquivo: str | None = None
    download_url: str | None = None
    telemetria: dict[str, Any] | None = None
    erro: str | None = None

    def para_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "tipo": self.tipo,
            "status": self.status,
            "criado_em": self.criado_em,
            "concluido_em": self.concluido_em,
            "arquivo": self.arquivo,
            "download_url": self.download_url,
            "telemetria": self.telemetria,
            "erro": self.erro,
        }


class GerenciadorJobs:
    """Fila assíncrona simples em thread pool para tarefas de IA 360° e imagem."""

    def __init__(self, max_workers: int = 2) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._lock = threading.Lock()
        self._jobs: dict[str, EstadoJob] = {}

    def submeter(self, tipo: str, fn, *args, **kwargs) -> EstadoJob:
        job_id = uuid.uuid4().hex[:12]
        estado = EstadoJob(job_id=job_id, tipo=tipo, status="pending")
        with self._lock:
            self._jobs[job_id] = estado

        def _executar():
            with self._lock:
                estado.status = "running"
            try:
                arquivo_path, telemetria = fn(*args, **kwargs)
                with self._lock:
                    estado.status = "completed"
                    estado.arquivo = arquivo_path.name
                    estado.download_url = f"/api/v1/arquivos/{arquivo_path.name}"
                    estado.telemetria = telemetria
                    estado.concluido_em = datetime.now(timezone.utc).isoformat()
            except Exception as exc:
                with self._lock:
                    estado.status = "failed"
                    estado.erro = str(exc)
                    estado.concluido_em = datetime.now(timezone.utc).isoformat()

        self._executor.submit(_executar)
        return estado

    def obter(self, job_id: str) -> EstadoJob | None:
        with self._lock:
            return self._jobs.get(job_id)


def _serializar_telemetria(
    res: ResultadoValidacao, tamanho_bytes: int, formato: str
) -> dict[str, Any]:
    return {
        "num_geometrias": res.num_geometrias,
        "total_vertices": res.total_vertices,
        "total_faces": res.total_faces,
        "todas_watertight": res.todas_watertight,
        "normais_consistentes": res.normais_consistentes,
        "dimensoes_cm": list(res.dimensoes_cm),
        "volume_cm3": round(res.volume_cm3, 3),
        "formato": formato,
        "tamanho_bytes": tamanho_bytes,
    }


def criar_app(diretorio_saida: Path | str | None = None) -> FastAPI:
    """Factory do servidor FastAPI configurável (facilita testes isolados)."""
    pasta_saida = garantir_diretorio_saida(diretorio_saida or SAIDA_DIR)
    jobs = GerenciadorJobs(max_workers=2)
    registro = obter_registro_plugins()

    api = FastAPI(
        title="mak3d Studio API",
        version=VERSAO_API,
        description="API REST headless para geração paramétrica CSG, PC Builder e reconstrução 360°.",
    )

    @api.get("/health")
    def health():
        hw = detectar_hardware_ia()
        return {
            "status": "ok",
            "versao": VERSAO_API,
            "backends_depth": detectar_backends_disponiveis(),
            "hardware_ia": {
                "acelerador": hw.acelerador_principal,
                "nucleos_cpu": hw.nucleos_cpu,
                "motores_360": hw.motores_disponiveis,
            },
        }

    @api.get("/api/v1/catalogo")
    def listar_catalogo():
        pecas = [
            {
                "id": p.id,
                "nome": p.nome,
                "descricao": p.descricao,
                "parametros_padrao": p.parametros_padrao,
                "origem": p.origem,
            }
            for p in registro.listar_pecas()
        ]
        return {
            "pecas": pecas,
            "presets_pbr": list(PRESETS_PBR.keys()),
            "acabamentos_metal": list(ACABAMENTOS_METAL.keys()),
            "formatos_suportados": list(FORMATOS_SUPORTADOS),
        }

    @api.post("/api/v1/hardware")
    def gerar_hardware_endpoint(req: HardwareRequest):
        try:
            mats = obter_materiais(
                preset=req.preset_pbr,
                cor_pcb=req.cor_pcb,
                cor_metal=req.cor_metal,
                cor_rgb=req.cor_rgb,
                acabamento_metal=req.acabamento_metal,
            )
            cena = registro.construir_peca(
                req.peca_id, materiais=mats, **req.parametros
            )
            destino = gerar_caminho_saida(
                req.peca_id, extensao=req.formato, diretorio=pasta_saida
            )
            arquivo = exportar_modelo(cena, destino, formato=req.formato)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        res = validar_geometria(cena)
        return {
            "peca_id": req.peca_id,
            "arquivo": arquivo.name,
            "download_url": f"/api/v1/arquivos/{arquivo.name}",
            "telemetria": _serializar_telemetria(
                res, arquivo.stat().st_size, req.formato
            ),
        }

    @api.post("/api/v1/pc-build")
    def gerar_pc_build_endpoint(req: PCBuildRequest):
        cfg = ConfiguracaoPC(
            formato_gabinete=req.formato_gabinete,
            formato_placa_mae=req.formato_placa_mae,
            qtd_ram=req.qtd_ram,
            ram_rgb=req.ram_rgb,
            incluir_ssd_nvme=req.incluir_ssd_nvme,
            formato_hd=req.formato_hd,
            gpu_fans=req.gpu_fans,
            qtd_coolers_frontais=req.qtd_coolers_frontais,
            incluir_cooler_traseiro=req.incluir_cooler_traseiro,
            incluir_water_cooler=req.incluir_water_cooler,
            incluir_psu=req.incluir_psu,
            incluir_vidro_lateral=req.incluir_vidro_lateral,
            fator_explosao=req.fator_explosao,
        )
        try:
            mats = obter_materiais(
                preset=req.preset_pbr, acabamento_metal=req.acabamento_metal
            )
            cena, relatorio = construir_pc_completo(cfg=cfg, materiais=mats)
            destino = gerar_caminho_saida(
                f"pc_{req.formato_placa_mae.lower()}",
                extensao=req.formato,
                diretorio=pasta_saida,
            )
            arquivo = exportar_modelo(cena, destino, formato=req.formato)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        res = validar_geometria(cena)
        return {
            "arquivo": arquivo.name,
            "download_url": f"/api/v1/arquivos/{arquivo.name}",
            "compatibilidade": {
                "compativel": relatorio.compativel,
                "folga_gpu_cm": relatorio.folga_gpu_cm,
                "erros": relatorio.erros,
                "avisos": relatorio.avisos,
            },
            "telemetria": _serializar_telemetria(
                res, arquivo.stat().st_size, req.formato
            ),
        }

    @api.post("/api/v1/jobs/reconstrucao-360", status_code=202)
    async def submeter_job_360(
        imagem: UploadFile = File(...),
        motor: str = Form("volumetrico_local"),
        formato: str = Form("glb"),
        dimensao_max_cm: float = Form(15.0),
        resolucao_voxel: int = Form(64),
        alvo_triangulos: int = Form(0),
        remover_fundo: bool = Form(False),
        usar_depth_ai: bool = Form(False),
    ):
        conteudo = await imagem.read()
        if not conteudo:
            raise HTTPException(status_code=400, detail="Arquivo de imagem vazio.")

        sufixo = Path(imagem.filename or "upload.png").suffix or ".png"
        tmp_img = pasta_saida / f"_upload_{uuid.uuid4().hex[:8]}{sufixo}"
        tmp_img.write_bytes(conteudo)

        def _tarefa_360() -> tuple[Path, dict[str, Any]]:
            try:
                res360 = reconstruir_imagem_360(
                    caminho_img=tmp_img,
                    motor=motor,
                    dimensao_max_cm=dimensao_max_cm,
                    resolucao_voxel=resolucao_voxel,
                    alvo_triangulos=alvo_triangulos,
                    remover_fundo=remover_fundo,
                    usar_depth_ai=usar_depth_ai,
                )
                destino = gerar_caminho_saida(
                    f"api_360_{res360.motor_utilizado}",
                    extensao=formato,
                    diretorio=pasta_saida,
                )
                arquivo = exportar_modelo(res360.malha, destino, formato=formato)
                res_geom = validar_geometria(res360.malha)
                telemetria = _serializar_telemetria(
                    res_geom, arquivo.stat().st_size, formato
                )
                telemetria["pos_processamento"] = {
                    "faces_antes": res360.relatorio_pos.faces_antes,
                    "faces_depois": res360.relatorio_pos.faces_depois,
                    "metodo_decimacao": res360.relatorio_pos.metodo_decimacao,
                }
                return arquivo, telemetria
            finally:
                try:
                    tmp_img.unlink(missing_ok=True)
                except OSError:
                    pass

        estado = jobs.submeter("reconstrucao_360", _tarefa_360)
        return estado.para_dict()

    @api.get("/api/v1/jobs/{job_id}")
    def consultar_job(job_id: str):
        estado = jobs.obter(job_id)
        if estado is None:
            raise HTTPException(status_code=404, detail=f"Job não encontrado: {job_id}")
        return estado.para_dict()

    @api.get("/api/v1/arquivos/{nome_arquivo}")
    def baixar_arquivo(nome_arquivo: str):
        if "/" in nome_arquivo or "\\" in nome_arquivo or ".." in nome_arquivo:
            raise HTTPException(status_code=400, detail="Nome de arquivo inválido.")
        alvo = (pasta_saida / nome_arquivo).resolve()
        if alvo.parent != pasta_saida.resolve() or not alvo.is_file():
            raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
        return FileResponse(path=str(alvo), filename=alvo.name)

    return api


app = criar_app()
