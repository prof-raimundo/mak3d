"""Módulos paramétricos de peças de hardware do mak3d Studio."""

from core.pecas.cooler import gerar_cooler
from core.pecas.gpu import gerar_gpu
from core.pecas.hard_disk import gerar_hard_disk
from core.pecas.memoria_ram import gerar_memoria_ram
from core.pecas.ssd_nvme import gerar_ssd_nvme

__all__ = [
    "gerar_cooler",
    "gerar_gpu",
    "gerar_hard_disk",
    "gerar_memoria_ram",
    "gerar_ssd_nvme",
]
