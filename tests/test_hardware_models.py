from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from core.materiais import obter_materiais
from core.pecas import (
    gerar_cooler,
    gerar_gpu,
    gerar_hard_disk,
    gerar_memoria_ram,
    gerar_ssd_nvme,
)
from core.validador import validar_glb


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

    def test_biblioteca_materiais_centralizada(self):
        mats = obter_materiais()
        for chave in (
            "pcb_preto",
            "pcb_verde",
            "ouro",
            "aluminio",
            "espelho",
            "metal_escuro",
            "cobre",
            "chip_silicio",
            "plastico_fosco",
            "rgb_ciano",
        ):
            self.assertIn(chave, mats)

    def test_hard_disk_formatos_35_e_25(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida_35 = Path(tmp) / "hd_35.glb"
            saida_25 = Path(tmp) / "hd_25.glb"
            self.assertEqual(gerar_hard_disk(saida_35, formato="3.5"), str(saida_35))
            self.assertEqual(gerar_hard_disk(saida_25, formato="2.5"), str(saida_25))
            self._verificar_glb_solido(saida_35)
            self._verificar_glb_solido(saida_25)

        with self.assertRaises(ValueError):
            gerar_hard_disk("invalido.glb", formato="5.25")

    def test_ssd_nvme(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida = Path(tmp) / "ssd_nvme.glb"
            self.assertEqual(gerar_ssd_nvme(saida), str(saida))
            self._verificar_glb_solido(saida)

    def test_memoria_ram_com_e_sem_rgb(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida_rgb = Path(tmp) / "ram_rgb.glb"
            saida_sem_rgb = Path(tmp) / "ram_plain.glb"
            gerar_memoria_ram(saida_rgb, rgb=True)
            gerar_memoria_ram(saida_sem_rgb, rgb=False)
            res_rgb = self._verificar_glb_solido(saida_rgb)
            res_plain = self._verificar_glb_solido(saida_sem_rgb)
            self.assertGreater(res_rgb.num_geometrias, res_plain.num_geometrias)

    def test_cooler_120mm(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida = Path(tmp) / "cooler_120mm.glb"
            gerar_cooler(saida, num_pas=9)
            self._verificar_glb_solido(saida)

        with self.assertRaises(ValueError):
            gerar_cooler("invalido.glb", num_pas=2)

    def test_gpu_dual_triple_e_backplate_custom(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida_2 = Path(tmp) / "gpu_2fan.glb"
            saida_3 = Path(tmp) / "gpu_3fan.glb"
            gerar_gpu(saida_2, num_fans=2)
            gerar_gpu(saida_3, num_fans=3)
            self._verificar_glb_solido(saida_2)
            self._verificar_glb_solido(saida_3)

            # Backplate gerado a partir de imagem PNG
            logo_path = Path(tmp) / "backplate.png"
            img = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rectangle((10, 10, 118, 54), fill=(255, 255, 255, 255))
            img.save(logo_path)

            saida_bp = Path(tmp) / "gpu_custom_bp.glb"
            gerar_gpu(saida_bp, num_fans=2, imagem_backplate=logo_path)
            self._verificar_glb_solido(saida_bp)

        with self.assertRaises(ValueError):
            gerar_gpu("invalido.glb", num_fans=4)


if __name__ == "__main__":
    unittest.main()
