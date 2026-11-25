"""Motor de Reconstrução 360° Volumétrica (Fase 5 — Local Marching Cubes + Workers IA).

Arquitetura híbrida:
1. `volumetrico_local` (nativo, zero dependências extras): extrai um sólido 360°
   orgânico *watertight* via Marching Cubes (`skimage`) combinando silhueta RGBA
   (`distance_transform_edt`) e profundidade neural (Depth Anything V2) ou luminância,
   sem borda retangular e com projeção de textura dilatada sem halos.
2. Workers Isolados (`triposr`, `trellis`, `hunyuan3d`): orquestra modelos pesados
   de *Single-Image-to-3D* em subproceso isolado (ex.: venv CUDA Python 3.11/3.12),
   mantendo o núcleo Python 3.14 limpo e aplicando pós-processamento automático.
"""

from collections.abc import Callable
from dataclasses import dataclass
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from skimage.measure import marching_cubes
import trimesh

from core.pos_processamento import (
    RelatorioPosProcessamento,
    pos_processar_malha_360,
    projetar_uv_planar,
)
from motor_depth_v2 import estimar_mapa_profundidade, normalizar_mapa_profundidade
from motor_imagem_v2 import preparar_imagem

MOTORES_360: dict[str, str] = {
    "Volumétrico 360° Local (Marching Cubes + Depth AI)": "volumetrico_local",
    "TripoSR (Worker Isolado — CUDA/CPU)": "triposr",
    "TRELLIS (Worker Isolado — CUDA)": "trellis",
    "Hunyuan3D-2 (Worker Isolado — CUDA)": "hunyuan3d",
}

_ENV_WORKERS: dict[str, str] = {
    "triposr": "MAK3D_TRIPOSR_CMD",
    "trellis": "MAK3D_TRELLIS_CMD",
    "hunyuan3d": "MAK3D_HUNYUAN3D_CMD",
}


@dataclass(frozen=True)
class InfoHardwareIA:
    """Diagnóstico de aceleração de hardware e motores 360° disponíveis."""

    tem_cuda: bool
    tem_directml: bool
    nucleos_cpu: int
    acelerador_principal: str
    motores_disponiveis: dict[str, bool]
    aviso_cpu: str

    def formatar_markdown(self) -> str:
        ativos = [k for k, ok in self.motores_disponiveis.items() if ok]
        return (
            f"**Hardware IA:** `{self.acelerador_principal}` ({self.nucleos_cpu} threads CPU) | "
            f"**Motores 360° prontos:** `{', '.join(ativos)}` | {self.aviso_cpu}"
        )


@dataclass
class ResultadoReconstrucao360:
    """Resultado completo da reconstrução 360° + pós-processamento."""

    malha: trimesh.Trimesh
    motor_utilizado: str
    relatorio_pos: RelatorioPosProcessamento
    aviso: str = ""


def detectar_hardware_ia() -> InfoHardwareIA:
    """Detecta CUDA, DirectML, CPU e disponibilidade dos workers 360° externos."""
    tem_cuda = False
    tem_directml = False

    if importlib.util.find_spec("onnxruntime") is not None:
        try:
            import onnxruntime as ort

            provs = set(ort.get_available_providers())
            tem_cuda = "CUDAExecutionProvider" in provs
            tem_directml = "DmlExecutionProvider" in provs
        except Exception:
            pass

    if not tem_cuda and importlib.util.find_spec("torch") is not None:
        try:
            import torch

            tem_cuda = bool(torch.cuda.is_available())
        except Exception:
            pass

    if tem_cuda:
        acelerador = "GPU CUDA"
        aviso = "Aceleração CUDA ativa."
    elif tem_directml:
        acelerador = "GPU DirectML"
        aviso = "Aceleração DirectML disponível para modelos ONNX."
    else:
        acelerador = "CPU"
        aviso = (
            "Modo CPU: `Volumétrico 360° Local` roda em ~1–3s; "
            "workers pesados (TripoSR/TRELLIS/Hunyuan3D) requerem GPU CUDA recomendada."
        )

    motores = {
        "volumetrico_local": True,
        "triposr": bool(os.environ.get(_ENV_WORKERS["triposr"], "").strip()),
        "trellis": bool(os.environ.get(_ENV_WORKERS["trellis"], "").strip()),
        "hunyuan3d": bool(os.environ.get(_ENV_WORKERS["hunyuan3d"], "").strip()),
    }

    return InfoHardwareIA(
        tem_cuda=tem_cuda,
        tem_directml=tem_directml,
        nucleos_cpu=os.cpu_count() or 1,
        acelerador_principal=acelerador,
        motores_disponiveis=motores,
        aviso_cpu=aviso,
    )


def reconstruir_360_volumetrico_local(
    caminho_img: str | Path | Image.Image,
    dimensao_max_cm: float = 15.0,
    espessura_relativa: float = 0.35,
    resolucao_voxel: int = 84,
    remover_fundo: bool = True,
    usar_depth_ai: bool = False,
    backend_depth: str = "auto",
    simetrico_verso: bool = True,
    suavizacao_3d: float = 0.9,
    estimador_profundidade: Callable[[Image.Image], np.ndarray] | None = None,
) -> tuple[trimesh.Trimesh, Image.Image]:
    """
    Reconstrói um sólido 360° orgânico fechado (*watertight*) sem borda retangular
    utilizando campo volumétrico contínuo (EDT da silhueta + relevo frontal/traseiro)
    e extração de isosuperfície por Marching Cubes.
    """
    if resolucao_voxel < 24 or resolucao_voxel > 192:
        raise ValueError("resolucao_voxel deve estar entre 24 e 192.")
    if espessura_relativa <= 0.05 or espessura_relativa > 1.5:
        raise ValueError("espessura_relativa deve estar entre 0.05 e 1.5.")

    img_rgba = preparar_imagem(caminho_img, remover_fundo=remover_fundo)
    w_orig, h_orig = img_rgba.size
    escala_grid = float(resolucao_voxel) / float(max(w_orig, h_orig))
    res_x = max(16, int(round(w_orig * escala_grid)))
    res_y = max(16, int(round(h_orig * escala_grid)))

    img_grid = img_rgba.resize((res_x, res_y), Image.Resampling.LANCZOS)
    arr_rgba = np.asarray(img_grid, dtype=np.float32)
    alfa = arr_rgba[:, :, 3] / 255.0

    # Silhueta binária (canal alfa quando transparente, senão luminância)
    if float(alfa.min()) < 0.98:
        mascara = alfa >= 0.5
    else:
        cinza = np.asarray(img_grid.convert("L"), dtype=np.float32) / 255.0
        mascara = cinza < 0.92

    if not np.any(mascara):
        raise ValueError("Nenhum objeto detectado na imagem para reconstrução 360°.")

    # Perfil orgânico arredondado a partir da distância interna até a borda da silhueta
    edt = distance_transform_edt(mascara).astype(np.float32)
    edt_max = float(edt.max())
    if edt_max <= 1e-6:
        raise ValueError("Silhueta fina demais para gerar volume 360°.")
    perfil_silhueta = np.sqrt(np.clip(edt / edt_max, 0.0, 1.0))

    # Modulação de profundidade (Depth Anything V2 ou Luminância)
    if usar_depth_ai:
        if estimador_profundidade is not None:
            mapa_full = np.asarray(estimador_profundidade(img_rgba), dtype=np.float32)
            mapa_res = np.asarray(
                Image.fromarray(mapa_full, mode="F").resize(
                    (res_x, res_y), Image.Resampling.BILINEAR
                ),
                dtype=np.float32,
            )
            depth_norm = normalizar_mapa_profundidade(
                mapa_res, mascara_alfa=mascara.astype(np.float32)
            )
        else:
            alfa_full = np.asarray(img_rgba.getchannel("A"), dtype=np.float32) / 255.0
            mapa_full = estimar_mapa_profundidade(
                img_rgba, backend=backend_depth, mascara_alfa=alfa_full
            )
            depth_norm = np.asarray(
                Image.fromarray(mapa_full, mode="F").resize(
                    (res_x, res_y), Image.Resampling.BILINEAR
                ),
                dtype=np.float32,
            )
            depth_norm = np.clip(depth_norm, 0.0, 1.0) * mascara
    else:
        lum = np.asarray(img_grid.convert("L"), dtype=np.float32) / 255.0
        depth_norm = normalizar_mapa_profundidade(
            lum, mascara_alfa=mascara.astype(np.float32), percentis=(2.0, 98.0)
        )

    depth_norm = gaussian_filter(depth_norm, sigma=1.0)

    # Construção do campo escalar 3D (Y, X, Z) com padding zero garantido nas 6 faces
    res_z = max(14, int(round(max(res_x, res_y) * float(espessura_relativa))))
    meia_z = (res_z - 4) / 2.0
    t_frente = perfil_silhueta * (0.45 + 0.55 * depth_norm) * meia_z
    t_verso = (
        t_frente
        if simetrico_verso
        else perfil_silhueta * 0.65 * meia_z
    )

    pad = 2
    vol_y = res_y + 2 * pad
    vol_x = res_x + 2 * pad
    vol_z = res_z + 2 * pad

    z_coords = np.linspace(
        -(res_z / 2.0 + pad), (res_z / 2.0 + pad), vol_z, dtype=np.float32
    )
    campo = np.full((vol_y, vol_x, vol_z), -2.0, dtype=np.float32)

    z_centro = (t_frente - t_verso) / 2.0
    z_raio = (t_frente + t_verso) / 2.0
    campo_interno = z_raio[:, :, None] - np.abs(z_coords[None, None, :] - z_centro[:, :, None])
    campo_interno = np.where(mascara[:, :, None], campo_interno, -2.0)
    campo[pad : pad + res_y, pad : pad + res_x, :] = campo_interno

    if suavizacao_3d > 0:
        campo = gaussian_filter(campo, sigma=float(suavizacao_3d))

    # Garante casca externa negativa estrita para fechamento topológico perfeito
    campo[0, :, :] = -2.0
    campo[-1, :, :] = -2.0
    campo[:, 0, :] = -2.0
    campo[:, -1, :] = -2.0
    campo[:, :, 0] = -2.0
    campo[:, :, -1] = -2.0

    verts_zyx, faces, _, _ = marching_cubes(campo, level=0.0)

    # Converte coordenadas da grade (row=Y invertido, col=X, slice=Z) para espaço 3D (X, Y, Z)
    x_cm = verts_zyx[:, 1] - (pad + res_x / 2.0)
    y_cm = -(verts_zyx[:, 0] - (pad + res_y / 2.0))
    z_cm = verts_zyx[:, 2] - (vol_z / 2.0)
    vertices = np.column_stack((x_cm, y_cm, z_cm)).astype(np.float32)

    # Inverte winding por causa do eixo Y invertido e valida normais externas
    faces_corrigidas = faces[:, ::-1].copy()
    malha = trimesh.Trimesh(vertices=vertices, faces=faces_corrigidas, process=True)
    trimesh.repair.fix_winding(malha)
    trimesh.repair.fix_normals(malha)

    # Projeta textura RGBA dilatada alinhada exatamente à grade original da imagem
    limites_xy = (-res_x / 2.0, res_x / 2.0, -res_y / 2.0, res_y / 2.0)
    malha = projetar_uv_planar(malha, img_rgba, limites_xy=limites_xy)

    # Escala inicial para dimensao_max_cm
    maior = float(np.max(malha.extents))
    if maior > 1e-6:
        malha.apply_scale(float(dimensao_max_cm) / maior)

    return malha, img_rgba


def executar_worker_360_externo(
    motor: str,
    caminho_img: str | Path,
    timeout_segundos: int = 300,
) -> trimesh.Trimesh | trimesh.Scene:
    """
    Executa um worker isolado de IA 360° (`triposr`, `trellis`, `hunyuan3d`) em
    subprocesso separado configurado por variável de ambiente:
    - `MAK3D_TRIPOSR_CMD`
    - `MAK3D_TRELLIS_CMD`
    - `MAK3D_HUNYUAN3D_CMD`

    O template de comando aceita os placeholders `{input}` e `{output}` (ex.:
    `C:/venvs/triposr/Scripts/python.exe run.py --input {input} --output {output}`).
    """
    if motor not in _ENV_WORKERS:
        raise ValueError(f"Worker externo desconhecido: '{motor}'.")

    env_var = _ENV_WORKERS[motor]
    template = os.environ.get(env_var, "").strip()
    if not template:
        raise RuntimeError(
            f"Worker '{motor}' não configurado neste ambiente. Defina a variável "
            f"de ambiente `{env_var}` apontando para o comando do worker isolado "
            f"(ex.: `python worker.py --input {{input}} --output {{output}}`) ou "
            f"selecione o motor nativo 'Volumétrico 360° Local'."
        )

    img_origem = Path(caminho_img).resolve()
    if not img_origem.is_file():
        raise FileNotFoundError(f"Imagem de entrada não encontrada: {img_origem}")

    with tempfile.TemporaryDirectory(prefix=f"mak3d_{motor}_") as tmp_dir:
        saida_glb = Path(tmp_dir) / "saida_worker.glb"
        comando = template.format(input=str(img_origem), output=str(saida_glb))

        proc = subprocess.run(
            comando,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout_segundos,
            check=False,
        )
        if proc.returncode != 0:
            detalhe = (proc.stderr or proc.stdout or "").strip()[-400:]
            raise RuntimeError(
                f"Worker '{motor}' falhou (exit {proc.returncode}): {detalhe}"
            )
        if not saida_glb.is_file():
            raise RuntimeError(
                f"Worker '{motor}' concluiu mas não gerou o arquivo esperado: {saida_glb}"
            )

        return trimesh.load(saida_glb, force="scene")


def reconstruir_imagem_360(
    caminho_img: str | Path | Image.Image,
    motor: str = "volumetrico_local",
    dimensao_max_cm: float = 15.0,
    espessura_relativa: float = 0.35,
    resolucao_voxel: int = 84,
    alvo_triangulos: int = 0,
    remover_fundo: bool = True,
    usar_depth_ai: bool = False,
    backend_depth: str = "auto",
    simetrico_verso: bool = True,
    garantir_watertight: bool = True,
    auto_orientar: bool = True,
    estimador_profundidade: Callable[[Image.Image], np.ndarray] | None = None,
) -> ResultadoReconstrucao360:
    """
    Orquestrador principal da Fase 5: executa o motor 360° escolhido e aplica o
    pipeline de pós-processamento automático (watertight, decimação, escala, orientação).
    """
    motor_id = MOTORES_360.get(motor, motor).strip().lower()
    hw = detectar_hardware_ia()
    aviso = "" if hw.tem_cuda else hw.aviso_cpu

    if motor_id == "volumetrico_local":
        malha_bruta, img_rgba = reconstruir_360_volumetrico_local(
            caminho_img=caminho_img,
            dimensao_max_cm=dimensao_max_cm,
            espessura_relativa=espessura_relativa,
            resolucao_voxel=resolucao_voxel,
            remover_fundo=remover_fundo,
            usar_depth_ai=usar_depth_ai,
            backend_depth=backend_depth,
            simetrico_verso=simetrico_verso,
            estimador_profundidade=estimador_profundidade,
        )
        # Se não houve decimação/remesh que altere topologia, preserva UVs originais
        precisa_reprojetar = alvo_triangulos > 0 and len(malha_bruta.faces) > alvo_triangulos
        malha_final, rel_pos = pos_processar_malha_360(
            malha_bruta,
            dimensao_max_cm=dimensao_max_cm,
            alvo_triangulos=alvo_triangulos,
            garantir_watertight=garantir_watertight,
            auto_orientar=auto_orientar,
            eixo_vertical="Y",
            imagem_textura=img_rgba if precisa_reprojetar else None,
        )
        if not precisa_reprojetar and not rel_pos.remesh_aplicado:
            # Garante textura PBR dilatada preservada após escala/orientação
            malha_final.visual = malha_bruta.visual
    elif motor_id in _ENV_WORKERS:
        if isinstance(caminho_img, Image.Image):
            with tempfile.TemporaryDirectory() as tmp:
                tmp_png = Path(tmp) / "input.png"
                caminho_img.save(tmp_png)
                bruta = executar_worker_360_externo(motor_id, tmp_png)
        else:
            bruta = executar_worker_360_externo(motor_id, caminho_img)

        malha_final, rel_pos = pos_processar_malha_360(
            bruta,
            dimensao_max_cm=dimensao_max_cm,
            alvo_triangulos=alvo_triangulos,
            garantir_watertight=garantir_watertight,
            auto_orientar=auto_orientar,
            eixo_vertical="Y",
        )
    else:
        raise ValueError(
            f"Motor 360° inválido: '{motor}'. Opções: {list(MOTORES_360.values())}"
        )

    return ResultadoReconstrucao360(
        malha=malha_final,
        motor_utilizado=motor_id,
        relatorio_pos=rel_pos,
        aviso=aviso,
    )
