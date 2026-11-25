"""Módulos paramétricos de peças de hardware e PC Builder do mak3d Studio."""

from core.pecas.cooler import construir_cooler, gerar_cooler
from core.pecas.fonte_psu import construir_fonte_psu, gerar_fonte_psu
from core.pecas.gabinete import (
    ESPECIFICACOES_GABINETE,
    construir_gabinete,
    gerar_gabinete,
    obter_mount_points_gabinete,
)
from core.pecas.gpu import construir_gpu, gerar_gpu
from core.pecas.hard_disk import construir_hard_disk, gerar_hard_disk
from core.pecas.memoria_ram import construir_memoria_ram, gerar_memoria_ram
from core.pecas.pc_builder import (
    ConfiguracaoPC,
    RelatorioCompatibilidade,
    construir_pc_completo,
    gerar_pc_completo,
    validar_compatibilidade_pc,
)
from core.pecas.placa_mae import (
    DIMENSOES_PLACA_MAE,
    construir_placa_mae,
    gerar_placa_mae,
    obter_mount_points_placa_mae,
)
from core.pecas.ssd_nvme import construir_ssd_nvme, gerar_ssd_nvme
from core.pecas.water_cooler import construir_water_cooler, gerar_water_cooler

__all__ = [
    "ConfiguracaoPC",
    "DIMENSOES_PLACA_MAE",
    "ESPECIFICACOES_GABINETE",
    "RelatorioCompatibilidade",
    "construir_cooler",
    "construir_fonte_psu",
    "construir_gabinete",
    "construir_gpu",
    "construir_hard_disk",
    "construir_memoria_ram",
    "construir_pc_completo",
    "construir_placa_mae",
    "construir_ssd_nvme",
    "construir_water_cooler",
    "gerar_cooler",
    "gerar_fonte_psu",
    "gerar_gabinete",
    "gerar_gpu",
    "gerar_hard_disk",
    "gerar_memoria_ram",
    "gerar_pc_completo",
    "gerar_placa_mae",
    "gerar_ssd_nvme",
    "gerar_water_cooler",
    "obter_mount_points_gabinete",
    "obter_mount_points_placa_mae",
    "validar_compatibilidade_pc",
]
