"""Montador de Cena 3D (PC Builder Paramétrico) com MountPoints e validação física."""

from dataclasses import dataclass, field
from pathlib import Path
import trimesh
from trimesh.visual.material import PBRMaterial

from core.exportador import exportar_modelo
from core.materiais import obter_materiais
from core.mount_points import acoplar_cena
from core.pecas.cooler import construir_cooler
from core.pecas.fonte_psu import construir_fonte_psu
from core.pecas.gabinete import (
    ESPECIFICACOES_GABINETE,
    construir_gabinete,
    obter_mount_points_gabinete,
)
from core.pecas.gpu import construir_gpu
from core.pecas.hard_disk import construir_hard_disk
from core.pecas.memoria_ram import construir_memoria_ram
from core.pecas.placa_mae import (
    DIMENSOES_PLACA_MAE,
    construir_placa_mae,
    obter_mount_points_placa_mae,
)
from core.pecas.ssd_nvme import construir_ssd_nvme
from core.pecas.water_cooler import construir_water_cooler


@dataclass
class ConfiguracaoPC:
    """Especificação declarativa de uma montagem de PC 3D."""

    formato_gabinete: str = "Mid-Tower ATX"
    formato_placa_mae: str = "ATX"
    qtd_ram: int = 2
    ram_rgb: bool = True
    incluir_ssd_nvme: bool = True
    formato_hd: str = "3.5"  # "3.5", "2.5" ou "Nenhum"
    gpu_fans: int = 3  # 0 (sem GPU), 2 (Dual Fan), 3 (Triple Fan)
    qtd_coolers_frontais: int = 3
    incluir_cooler_traseiro: bool = True
    incluir_water_cooler: bool = True
    incluir_psu: bool = True
    incluir_vidro_lateral: bool = True
    fator_explosao: float = 0.0  # 0.0 (Montado) .. 1.0 (Vista Explodida)


@dataclass
class RelatorioCompatibilidade:
    """Resultado da validação mecânica/física de uma montagem de PC."""

    compativel: bool
    folga_gpu_cm: float | None
    erros: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)

    def formatar_markdown(self) -> str:
        linhas = []
        status = "✅ Compatível" if self.compativel else "❌ Incompatível"
        folga_txt = (
            f" | Folga livre da GPU: **{self.folga_gpu_cm:.1f} cm**"
            if self.folga_gpu_cm is not None
            else ""
        )
        linhas.append(f"**Compatibilidade Mecânica:** {status}{folga_txt}")
        for err in self.erros:
            linhas.append(f"- ❌ **Erro:** {err}")
        for av in self.avisos:
            linhas.append(f"- ⚠️ **Aviso:** {av}")
        return "\n".join(linhas)


def validar_compatibilidade_pc(cfg: ConfiguracaoPC) -> RelatorioCompatibilidade:
    """Verifica compatibilidade física entre gabinete, placa-mãe, GPU e ventoinhas."""
    erros: list[str] = []
    avisos: list[str] = []

    if cfg.formato_gabinete not in ESPECIFICACOES_GABINETE:
        erros.append(f"Gabinete desconhecido: '{cfg.formato_gabinete}'.")
        return RelatorioCompatibilidade(False, None, erros, avisos)

    if cfg.formato_placa_mae not in DIMENSOES_PLACA_MAE:
        erros.append(f"Formato de placa-mãe desconhecido: '{cfg.formato_placa_mae}'.")
        return RelatorioCompatibilidade(False, None, erros, avisos)

    spec_gab = ESPECIFICACOES_GABINETE[cfg.formato_gabinete]

    # 1. Placa-mãe vs Gabinete
    if cfg.formato_placa_mae == "ATX" and not bool(spec_gab["suporta_atx"]):
        erros.append(
            "Placa-Mãe ATX (30.5 cm) não cabe no Gabinete Compacto mATX. "
            "Troque o gabinete para 'Mid-Tower ATX' ou a placa-mãe para 'mATX'."
        )

    # 2. Quantidade de RAM
    if cfg.qtd_ram not in (0, 1, 2, 4):
        erros.append("Quantidade de módulos de RAM deve ser 0, 1, 2 ou 4.")

    # 3. Quantidade de coolers frontais
    max_fans = int(spec_gab["max_fans_frontais"])
    if cfg.qtd_coolers_frontais > max_fans:
        avisos.append(
            f"O gabinete '{cfg.formato_gabinete}' suporta no máximo {max_fans} "
            f"coolers frontais de 120mm (limitado automaticamente para {max_fans})."
        )

    # 4. Folga da GPU considerando coolers frontais
    folga_gpu: float | None = None
    if cfg.gpu_fans in (2, 3):
        comp_gpu = 28.0 if cfg.gpu_fans == 3 else 21.0
        espaco_interno_x = float(spec_gab["profundidade_x"]) - 3.5
        if cfg.qtd_coolers_frontais > 0:
            espaco_interno_x -= 2.5
        folga_gpu = espaco_interno_x - comp_gpu
        if folga_gpu < 0.0:
            erros.append(
                f"GPU ({comp_gpu:.1f} cm) excede o espaço interno disponível "
                f"({espaco_interno_x:.1f} cm)."
            )
        elif folga_gpu < 4.5:
            avisos.append(
                f"Montagem justa: folga entre a GPU e o painel frontal é de "
                f"apenas {folga_gpu:.1f} cm."
            )
    elif cfg.gpu_fans != 0:
        erros.append("gpu_fans deve ser 0 (sem GPU), 2 (Dual Fan) ou 3 (Triple Fan).")

    return RelatorioCompatibilidade(
        compativel=len(erros) == 0,
        folga_gpu_cm=folga_gpu,
        erros=erros,
        avisos=avisos,
    )


def _indices_slots_ram(qtd_ram: int) -> list[int]:
    """Seleciona slots DIMM seguindo padrão real de dual-channel (A2/B2)."""
    if qtd_ram == 1:
        return [1]
    if qtd_ram == 2:
        return [1, 3]
    if qtd_ram == 4:
        return [0, 1, 2, 3]
    return []


def construir_pc_completo(
    cfg: ConfiguracaoPC | None = None,
    materiais: dict[str, PBRMaterial] | None = None,
    validar_estrito: bool = True,
) -> tuple[trimesh.Scene, RelatorioCompatibilidade]:
    """
    Monta um PC completo em uma única cena `trimesh.Scene` utilizando pontos
    de ancoragem (`MountPoint`), preservando hierarquia de nós e suportando
    Vista Explodida (`cfg.fator_explosao`).
    """
    config = cfg or ConfiguracaoPC()
    relatorio = validar_compatibilidade_pc(config)
    if validar_estrito and not relatorio.compativel:
        raise ValueError("Configuração incompatível: " + " | ".join(relatorio.erros))

    mats = materiais or obter_materiais()
    cena_pc = trimesh.Scene()
    expl = float(config.fator_explosao)

    # 1. Gabinete (base de referência da cena)
    cena_gab = construir_gabinete(
        formato=config.formato_gabinete,
        incluir_vidro_lateral=config.incluir_vidro_lateral,
        fator_explosao_vidro=expl,
        materiais=mats,
    )
    acoplar_cena(
        cena_pc,
        cena_gab,
        "gabinete",
        trimesh.transformations.identity_matrix(),
    )
    mounts_gab = obter_mount_points_gabinete(config.formato_gabinete)

    # 2. Placa-Mãe ancorada na bandeja do gabinete
    mp_mb = mounts_gab["placa_mae"]
    mat_mb = mp_mb.matriz_transformacao(fator_explosao=expl)
    cena_mb = construir_placa_mae(formato=config.formato_placa_mae, materiais=mats)
    acoplar_cena(cena_pc, cena_mb, "placa_mae", mat_mb)
    mounts_mb = obter_mount_points_placa_mae(config.formato_placa_mae)

    # 3. Módulos de Memória RAM nos slots DIMM da Placa-Mãe
    for slot_idx in _indices_slots_ram(config.qtd_ram):
        mp_ram = mounts_mb[f"slot_dimm_{slot_idx}"]
        mat_ram = mp_ram.matriz_transformacao(fator_explosao=expl, matriz_base=mat_mb)
        cena_ram = construir_memoria_ram(rgb=config.ram_rgb, materiais=mats)
        acoplar_cena(cena_pc, cena_ram, f"ram_slot_{slot_idx}", mat_ram)

    # 4. SSD NVMe M.2 2280 no slot M.2 da Placa-Mãe
    if config.incluir_ssd_nvme:
        mp_m2 = mounts_mb["slot_m2_0"]
        mat_m2 = mp_m2.matriz_transformacao(fator_explosao=expl, matriz_base=mat_mb)
        cena_ssd = construir_ssd_nvme(materiais=mats)
        acoplar_cena(cena_pc, cena_ssd, "ssd_nvme", mat_m2)

    # 5. Placa de Vídeo (GPU) no slot PCIe x16 primário
    if config.gpu_fans in (2, 3):
        mp_pcie = mounts_mb["slot_pcie_0"]
        mat_gpu = mp_pcie.matriz_transformacao(fator_explosao=expl, matriz_base=mat_mb)
        cena_gpu = construir_gpu(num_fans=config.gpu_fans, materiais=mats)
        acoplar_cena(cena_pc, cena_gpu, "gpu", mat_gpu)

    # 6. Water Cooler AIO 240mm acoplado ao soquete CPU
    if config.incluir_water_cooler:
        mp_cpu = mounts_mb["cpu_socket"]
        mat_aio = mp_cpu.matriz_transformacao(fator_explosao=expl, matriz_base=mat_mb)
        cena_aio = construir_water_cooler(materiais=mats)
        acoplar_cena(cena_pc, cena_aio, "water_cooler_aio", mat_aio)

    # 7. Fonte ATX (PSU) na baia inferior traseira
    if config.incluir_psu:
        mp_psu = mounts_gab["bay_psu"]
        mat_psu = mp_psu.matriz_transformacao(fator_explosao=expl)
        cena_psu = construir_fonte_psu(materiais=mats)
        acoplar_cena(cena_pc, cena_psu, "fonte_psu", mat_psu)

    # 8. Hard Disk na baia inferior frontal
    if config.formato_hd in ("3.5", "2.5"):
        mp_hd = mounts_gab["bay_hdd_0"]
        mat_hd = mp_hd.matriz_transformacao(fator_explosao=expl)
        cena_hd = construir_hard_disk(formato=config.formato_hd, materiais=mats)
        acoplar_cena(cena_pc, cena_hd, "hard_disk", mat_hd)

    # 9. Coolers Frontais 120mm (limitados ao máximo suportado pelo gabinete)
    max_fans = int(ESPECIFICACOES_GABINETE[config.formato_gabinete]["max_fans_frontais"])
    qtd_frontais = min(max(0, int(config.qtd_coolers_frontais)), max_fans)
    for idx in range(qtd_frontais):
        mp_fan = mounts_gab[f"fan_front_{idx}"]
        mat_fan = mp_fan.matriz_transformacao(fator_explosao=expl)
        cena_fan = construir_cooler(num_pas=9, materiais=mats)
        acoplar_cena(cena_pc, cena_fan, f"cooler_frontal_{idx}", mat_fan)

    # 10. Cooler Traseiro Exaustor 120mm
    if config.incluir_cooler_traseiro:
        mp_rear = mounts_gab["fan_rear"]
        mat_rear = mp_rear.matriz_transformacao(fator_explosao=expl)
        cena_rear = construir_cooler(num_pas=9, materiais=mats)
        acoplar_cena(cena_pc, cena_rear, "cooler_traseiro", mat_rear)

    return cena_pc, relatorio


def gerar_pc_completo(
    nome_arquivo: str | Path = "pc_completo.glb",
    cfg: ConfiguracaoPC | None = None,
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> tuple[str, RelatorioCompatibilidade]:
    """Monta e exporta o PC completo no formato solicitado."""
    cena, relatorio = construir_pc_completo(cfg=cfg, materiais=materiais)
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino), relatorio
