from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

from core.validador import validar_geometria, validar_glb
import motor_depth_v2
from motor_depth_v2 import (
    calcular_dimensoes_multiplo_14,
    compor_rgb_neutro,
    detectar_backends_disponiveis,
    estimar_mapa_profundidade,
    gerar_preview_profundidade,
    normalizar_mapa_profundidade,
    preparar_tensor_onnx,
    resolver_backend,
)
from motor_imagem_v2 import imagem_para_solido_relevo_com_preview


class _FakeOnnxSession:
    """Sessão ONNX simulada que valida formato NCHW múltiplo de 14 e gera cúpula 3D."""

    def __init__(self, shape_entrada=None):
        self.shape_entrada = shape_entrada or [1, 3, "height", "width"]
        self.ultimo_tensor = None

    def get_inputs(self):
        return [SimpleNamespace(name="pixel_values", shape=self.shape_entrada)]

    def run(self, output_names, feed_dict):
        tensor = feed_dict["pixel_values"]
        self.ultimo_tensor = tensor
        _, _, h, w = tensor.shape
        # Gera mapa de profundidade em cúpula (centro mais próximo, bordas mais distantes)
        yy, xx = np.meshgrid(
            np.linspace(-1.0, 1.0, h, dtype=np.float32),
            np.linspace(-1.0, 1.0, w, dtype=np.float32),
            indexing="ij",
        )
        cupula = np.clip(1.0 - np.sqrt(xx**2 + yy**2), 0.0, 1.0)
        return [cupula[None, :, :]]


class TestMotorDepthV2(unittest.TestCase):
    def test_backends_disponiveis_detecta_onnx(self):
        backends = detectar_backends_disponiveis()
        self.assertIn("onnx", backends)
        self.assertIn("torch", backends)
        self.assertTrue(backends["onnx"])
        self.assertEqual(resolver_backend("auto"), "onnx")
        self.assertEqual(resolver_backend("onnx"), "onnx")

        with self.assertRaises(ValueError):
            resolver_backend("invalido")

    def test_calcular_dimensoes_multiplo_14(self):
        for w, h in ((1920, 1080), (640, 480), (300, 900), (100, 100), (518, 518)):
            w_in, h_in = calcular_dimensoes_multiplo_14(w, h, lado_maximo=518)
            self.assertEqual(w_in % 14, 0)
            self.assertEqual(h_in % 14, 0)
            self.assertGreaterEqual(w_in, 14)
            self.assertGreaterEqual(h_in, 14)
            self.assertLessEqual(max(w_in, h_in), 532)

    def test_compor_rgb_neutro_remove_ruido_de_pixels_transparentes(self):
        # Pixels transparentes com RGB lixo (255, 0, 0) devem virar cinza neutro (128,128,128)
        arr = np.zeros((32, 32, 4), dtype=np.uint8)
        arr[:, :, 0] = 255  # Vermelho oculto no fundo transparente
        arr[8:24, 8:24] = (20, 40, 60, 255)  # Objeto opaco
        img = Image.fromarray(arr, mode="RGBA")

        rgb = np.asarray(compor_rgb_neutro(img))
        self.assertEqual(tuple(rgb[0, 0]), (128, 128, 128))
        self.assertEqual(tuple(rgb[16, 16]), (20, 40, 60))

    def test_normalizacao_mascarada_ignora_outliers_do_fundo(self):
        # Fundo tem picos extremos (-9999 / +9999); objeto ocupa o centro em [10.0 .. 20.0]
        mapa = np.full((64, 64), -9999.0, dtype=np.float32)
        mapa[0, 0] = 9999.0
        alfa = np.zeros((64, 64), dtype=np.float32)
        alfa[16:48, 16:48] = 1.0
        grad = np.linspace(10.0, 20.0, 32, dtype=np.float32)
        mapa[16:48, 16:48] = grad[None, :]

        norm = normalizar_mapa_profundidade(
            mapa, mascara_alfa=alfa, percentis=(0.0, 100.0)
        )
        # Fundo transparente zerado e objeto usando todo o intervalo [0.0, 1.0]
        self.assertAlmostEqual(float(norm[0, 0]), 0.0, places=5)
        self.assertAlmostEqual(float(norm[32, 16]), 0.0, places=5)
        self.assertAlmostEqual(float(norm[32, 47]), 1.0, places=5)
        self.assertAlmostEqual(float(norm[32, 31]), 15.0 / 31.0, places=2)

        # Inversão e gama
        inv = normalizar_mapa_profundidade(
            mapa, mascara_alfa=alfa, percentis=(0.0, 100.0), inverter=True
        )
        self.assertAlmostEqual(float(inv[32, 16]), 1.0, places=5)
        self.assertAlmostEqual(float(inv[32, 47]), 0.0, places=5)

        gama2 = normalizar_mapa_profundidade(
            mapa, mascara_alfa=alfa, percentis=(0.0, 100.0), gama=2.0
        )
        self.assertLess(float(gama2[32, 31]), float(norm[32, 31]))

    def test_preview_profundidade_rgb(self):
        z = np.linspace(0.0, 1.0, 48 * 32, dtype=np.float32).reshape(32, 48)
        alfa = np.ones((32, 48), dtype=np.float32)
        alfa[:, :8] = 0.0
        preview = gerar_preview_profundidade(z, mascara_alfa=alfa)
        self.assertEqual(preview.mode, "RGB")
        self.assertEqual(preview.size, (48, 32))

    def test_pipeline_onnx_mock_e_solido_watertight_sem_distorcao_de_etiqueta(self):
        # Simula um HD escuro com etiqueta branca brilhante no canto:
        # Depth AI em cúpula deve manter o centro mais alto que a etiqueta branca do canto.
        img = Image.new("RGBA", (200, 140), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rectangle((20, 15, 180, 125), fill=(25, 28, 32, 255))
        draw.rectangle((26, 20, 60, 45), fill=(255, 255, 255, 255))

        fake_session = _FakeOnnxSession()
        with patch.object(motor_depth_v2, "obter_sessao_onnx", return_value=fake_session):
            mapa = estimar_mapa_profundidade(img, backend="onnx")
            self.assertEqual(mapa.shape, (140, 200))
            self.assertIsNotNone(fake_session.ultimo_tensor)
            self.assertEqual(fake_session.ultimo_tensor.ndim, 4)
            self.assertEqual(fake_session.ultimo_tensor.shape[0], 1)
            self.assertEqual(fake_session.ultimo_tensor.shape[1], 3)
            self.assertEqual(fake_session.ultimo_tensor.shape[2] % 14, 0)
            self.assertEqual(fake_session.ultimo_tensor.shape[3] % 14, 0)

            # Centro escuro do objeto tem profundidade maior que a etiqueta branca no canto
            self.assertGreater(float(mapa[70, 100]), float(mapa[30, 40]))

            with tempfile.TemporaryDirectory() as tmp:
                img_path = Path(tmp) / "hd_etiqueta.png"
                img.save(img_path)

                malha, preview = imagem_para_solido_relevo_com_preview(
                    img_path,
                    largura_cm=12.0,
                    profundidade_relevo=0.5,
                    espessura_base=0.25,
                    resolucao=80,
                    suavizacao_sigma=1.0,
                    simetrico_3d=False,
                    remover_fundo=False,
                    usar_depth_ai=True,
                    backend_depth="onnx",
                    gama_profundidade=1.2,
                )
                self.assertEqual(preview.mode, "RGB")
                self.assertEqual(len(malha.vertices), len(malha.visual.uv))

                res_mem = validar_geometria(malha)
                self.assertTrue(res_mem.valido_basico)
                self.assertTrue(res_mem.todas_watertight)
                self.assertTrue(res_mem.normais_consistentes)
                self.assertGreater(float(malha.volume), 0.0)

                saida = Path(tmp) / "hd_depth_ai.glb"
                malha.export(str(saida), file_type="glb")
                res_glb = validar_glb(saida)
                self.assertTrue(res_glb.valido_basico)
                self.assertTrue(res_glb.todas_watertight)

    def test_preparar_tensor_onnx_formato_e_tipo(self):
        img = Image.new("RGB", (120, 80), (100, 150, 200))
        tensor = preparar_tensor_onnx(img, 140, 98)
        self.assertEqual(tensor.shape, (1, 3, 98, 140))
        self.assertEqual(tensor.dtype, np.float32)


if __name__ == "__main__":
    unittest.main()
