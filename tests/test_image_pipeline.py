from pathlib import Path
import tempfile
import time
import unittest

import numpy as np
from PIL import Image, ImageDraw

from core.csg_utils import imagem_para_malha_3d
from core.validador import validar_geometria, validar_glb
from motor_imagem_v2 import (
    imagem_para_silhueta_solida,
    imagem_para_solido_relevo,
)


def _criar_logo_com_furo_rgba(destino: Path) -> Path:
    """Cria imagem RGBA transparente com anel (exterior + furo interno) e ilha lateral."""
    img = Image.new("RGBA", (160, 128), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Quadrado principal opaco
    draw.rectangle((16, 20, 96, 108), fill=(40, 120, 220, 255))
    # Furo interno transparente
    draw.rectangle((36, 40, 76, 88), fill=(0, 0, 0, 0))
    # Segunda peça desconectada (multi-polígono)
    draw.rectangle((112, 32, 144, 96), fill=(220, 80, 40, 255))
    img.save(destino)
    return destino


def _criar_imagem_opaca_silhueta(destino: Path) -> Path:
    """Cria imagem opaca (fundo branco, forma escura) para fallback de luminância."""
    img = Image.new("RGB", (128, 128), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle((24, 24, 104, 104), fill=(20, 20, 20))
    img.save(destino)
    return destino


def _criar_imagem_gradiente_rgba(destino: Path) -> Path:
    """Cria imagem RGBA com objeto central em gradiente e borda transparente."""
    x = np.linspace(40, 255, 128, dtype=np.uint8)
    y = np.linspace(40, 255, 96, dtype=np.uint8)
    gx, gy = np.meshgrid(x, y)
    alfa = np.zeros_like(gx, dtype=np.uint8)
    alfa[12:-12, 16:-16] = 255
    rgba = np.dstack((gx, gy, np.full_like(gx, 140), alfa))
    Image.fromarray(rgba, mode="RGBA").save(destino)
    return destino


class TestImagePipelineV2AndValidator(unittest.TestCase):
    def test_silhueta_rgba_com_furo_e_multiplas_ilhas_watertight(self):
        with tempfile.TemporaryDirectory() as tmp:
            img_path = _criar_logo_com_furo_rgba(Path(tmp) / "logo_furo.png")
            malha = imagem_para_silhueta_solida(
                img_path, largura_cm=12.0, espessura_cm=0.4, remover_fundo=False
            )
            res_mem = validar_geometria(malha)
            self.assertTrue(res_mem.valido_basico)
            self.assertTrue(res_mem.todas_watertight)
            self.assertTrue(res_mem.normais_consistentes)
            self.assertGreater(float(malha.volume), 0.0)

            saida = Path(tmp) / "logo_furo.glb"
            malha.export(str(saida), file_type="glb")
            res_glb = validar_glb(saida)
            self.assertTrue(res_glb.valido_basico)
            self.assertTrue(res_glb.todas_watertight)

    def test_silhueta_opaca_fallback_e_wrapper_csg(self):
        with tempfile.TemporaryDirectory() as tmp:
            img_path = _criar_imagem_opaca_silhueta(Path(tmp) / "opaca.png")
            malha = imagem_para_malha_3d(
                img_path, largura_cm=10.0, espessura_cm=0.3, remover_fundo=False
            )
            res = validar_geometria(malha)
            self.assertTrue(res.valido_basico)
            self.assertTrue(res.todas_watertight)

    def test_solido_relevo_dupla_face_watertight_e_rapido(self):
        with tempfile.TemporaryDirectory() as tmp:
            img_path = _criar_imagem_gradiente_rgba(Path(tmp) / "gradiente.png")
            for simetrico in (False, True):
                t0 = time.perf_counter()
                malha = imagem_para_solido_relevo(
                    img_path,
                    largura_cm=12.0,
                    profundidade_relevo=0.4,
                    espessura_base=0.25,
                    resolucao=150,
                    suavizacao_sigma=1.2,
                    simetrico_3d=simetrico,
                    remover_fundo=False,
                )
                duracao = time.perf_counter() - t0
                self.assertLess(duracao, 3.0, f"Construção lenta demais: {duracao:.2f}s")

                # Verifica correspondência 1:1 vértice-UV e volume fechado
                self.assertEqual(len(malha.vertices), len(malha.visual.uv))
                res_mem = validar_geometria(malha)
                self.assertTrue(res_mem.valido_basico)
                self.assertTrue(res_mem.todas_watertight)
                self.assertTrue(res_mem.normais_consistentes)
                self.assertGreater(float(malha.volume), 0.0)

                saida = Path(tmp) / f"relevo_sim_{simetrico}.glb"
                malha.export(str(saida), file_type="glb")
                res_glb = validar_glb(saida)
                self.assertTrue(res_glb.valido_basico)
                self.assertTrue(res_glb.todas_watertight)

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
