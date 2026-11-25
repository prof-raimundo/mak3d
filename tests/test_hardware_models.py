from pathlib import Path
import tempfile
import unittest

import catalogo_3d
from core.pecas.cooler import gerar_cooler
from core.pecas.gpu import gerar_gpu
from core.pecas.memoria_ram import gerar_memoria_ram
from core.pecas.ssd_nvme import gerar_ssd_nvme
from core.validador import validar_glb
from gerar_hd_v2 import criar_hard_disk_detalhado


class TestHardwareModels(unittest.TestCase):
    def _verificar_glb_solido(self, caminho: Path):
        resultado = validar_glb(caminho)
        self.assertTrue(resultado.valido_basico, f"GLB inválido: {resultado}")
        self.assertGreater(resultado.tamanho_bytes or 0, 0)
        self.assertTrue(
            resultado.todas_watertight,
            f"Geometrias não-watertight em {caminho.name}: {resultado.geometrias_nao_watertight}",
        )
        self.assertTrue(
            resultado.normais_consistentes,
            f"Normais inconsistentes em {caminho.name}",
        )
        return resultado

    def test_core_pecas_ssd_nvme(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida = Path(tmp) / "ssd_nvme.glb"
            gerar_ssd_nvme(str(saida))
            self._verificar_glb_solido(saida)

    def test_core_pecas_memoria_ram_com_e_sem_rgb(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida_rgb = Path(tmp) / "ram_rgb.glb"
            saida_sem_rgb = Path(tmp) / "ram_plain.glb"
            gerar_memoria_ram(str(saida_rgb), rgb=True)
            gerar_memoria_ram(str(saida_sem_rgb), rgb=False)
            res_rgb = self._verificar_glb_solido(saida_rgb)
            res_plain = self._verificar_glb_solido(saida_sem_rgb)
            self.assertGreater(res_rgb.num_geometrias, res_plain.num_geometrias)

    def test_core_pecas_cooler_120mm(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida = Path(tmp) / "cooler_120mm.glb"
            gerar_cooler(str(saida), num_pas=9)
            self._verificar_glb_solido(saida)

    def test_core_pecas_gpu_dual_e_triple_fan(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida_2 = Path(tmp) / "gpu_2fan.glb"
            saida_3 = Path(tmp) / "gpu_3fan.glb"
            gerar_gpu(str(saida_2), num_fans=2)
            gerar_gpu(str(saida_3), num_fans=3)
            self._verificar_glb_solido(saida_2)
            self._verificar_glb_solido(saida_3)

    def test_hard_disk_v2_formatos_35_e_25(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida_35 = Path(tmp) / "hd_35.glb"
            saida_25 = Path(tmp) / "hd_25.glb"
            criar_hard_disk_detalhado(str(saida_35), formato="3.5")
            criar_hard_disk_detalhado(str(saida_25), formato="2.5")
            self._verificar_glb_solido(saida_35)
            self._verificar_glb_solido(saida_25)

    def test_catalogo_3d_compatibilidade(self):
        with tempfile.TemporaryDirectory() as tmp:
            ssd = Path(tmp) / "cat_ssd.glb"
            ram = Path(tmp) / "cat_ram.glb"
            gpu = Path(tmp) / "cat_gpu.glb"
            catalogo_3d.gerar_ssd_nvme(str(ssd))
            catalogo_3d.gerar_memoria_ram(str(ram))
            catalogo_3d.gerar_gpu(str(gpu), num_fans=3)
            self._verificar_glb_solido(ssd)
            self._verificar_glb_solido(ram)
            self._verificar_glb_solido(gpu)


if __name__ == "__main__":
    unittest.main()
