from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageDraw

import catalogo_3d
from core.csg_utils import imagem_para_malha_3d, imagem_para_placa_relevo
from core.validador import validar_geometria, validar_glb


def _criar_imagem_silhueta(destino: Path) -> Path:
    """Cria imagem sintética (quadrado escuro sobre fundo branco) para testes CAD."""
    img = Image.new("RGBA", (128, 128), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle((24, 24, 104, 104), fill=(20, 20, 20, 255))
    img.save(destino)
    return destino


def _criar_imagem_gradiente(destino: Path) -> Path:
    """Cria imagem sintética com gradiente para testes de relevo."""
    x = np.linspace(0, 255, 96, dtype=np.uint8)
    y = np.linspace(0, 255, 64, dtype=np.uint8)
    gx, gy = np.meshgrid(x, y)
    rgba = np.dstack((gx, gy, np.full_like(gx, 128), np.full_like(gx, 255)))
    Image.fromarray(rgba, mode="RGBA").save(destino)
    return destino


class TestImagePipelineAndValidator(unittest.TestCase):
    def test_silhueta_3d_gera_solido_watertight(self):
        with tempfile.TemporaryDirectory() as tmp:
            img_path = _criar_imagem_silhueta(Path(tmp) / "logo.png")
            for fn in (catalogo_3d.imagem_para_silhueta_3d, imagem_para_malha_3d):
                malha = fn(str(img_path), largura_cm=10.0, espessura_cm=0.4)
                res_mem = validar_geometria(malha)
                self.assertTrue(res_mem.valido_basico)
                self.assertTrue(res_mem.todas_watertight)

                saida = Path(tmp) / f"{fn.__name__}.glb"
                malha.export(str(saida), file_type="glb")
                res_glb = validar_glb(saida)
                self.assertTrue(res_glb.valido_basico)
                self.assertTrue(res_glb.todas_watertight)

    def test_relevo_v1_exporta_glb_valido(self):
        with tempfile.TemporaryDirectory() as tmp:
            img_path = _criar_imagem_gradiente(Path(tmp) / "gradiente.png")
            for fn in (catalogo_3d.imagem_para_relevo_3d, imagem_para_placa_relevo):
                malha = fn(str(img_path), largura_cm=10.0, resolucao=32)
                saida = Path(tmp) / f"{fn.__name__}.glb"
                malha.export(str(saida), file_type="glb")
                res = validar_glb(saida)
                self.assertTrue(res.valido_basico)
                self.assertGreater(res.total_vertices, 500)
                self.assertGreater(res.total_faces, 500)

    def test_validador_erros_esperados(self):
        with tempfile.TemporaryDirectory() as tmp:
            inexistente = Path(tmp) / "nao_existe.glb"
            with self.assertRaises(FileNotFoundError):
                validar_glb(inexistente)

            vazio = Path(tmp) / "vazio.glb"
            vazio.write_bytes(b"")
            with self.assertRaises(ValueError):
                validar_glb(vazio)


if __name__ == "__main__":
    unittest.main()
