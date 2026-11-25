"""Módulos paramétricos de peças de hardware do mak3d Studio."""

from core.pecas.cooler import construir_cooler, gerar_cooler
from core.pecas.gpu import construir_gpu, gerar_gpu
from core.pecas.hard_disk import construir_hard_disk, gerar_hard_disk
from core.pecas.memoria_ram import construir_memoria_ram, gerar_memoria_ram
from core.pecas.ssd_nvme import construir_ssd_nvme, gerar_ssd_nvme

__all__ = [
    "construir_cooler",
    "construir_gpu",
    "construir_hard_disk",
    "construir_memoria_ram",
    "construir_ssd_nvme",
    "gerar_cooler",
    "gerar_gpu",
    "gerar_hard_disk",
    "gerar_memoria_ram",
    "gerar_ssd_nvme",
]
