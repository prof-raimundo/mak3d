import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw
import trimesh

from core.exportador import exportar_modelo
from core.pos_processamento import (
    auto_orientar_malha,
    decimar_malha,
    gerar_textura_dilatada,
    normalizar_escala_cm,
    pos_processar_malha_360,
    reparar_watertight,
)
from core.validador import validar_geometria, validar_glb
from motor_reconstrucao_360 import (
    detectar_hardware_ia,
    executar_worker_360_externo,
    reconstruir_imagem_360,
)


def _criar_objeto_rgba_organico(destino: Path) -> Path:
    """Cria uma imagem RGBA transparente contendo um círculo/emblema colorido."""
    img = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((20, 20, 120, 120), fill=(40, 150, 230, 255))
    draw.ellipse((45, 45, 95, 95), fill=(240, 190, 60, 255))
    img.save(destino)
    return destino


class TestReconstrucao360EPosProcessamento(unittest.TestCase):
    def test_detectar_hardware_ia(self):
        hw = detectar_hardware_ia()
        self.assertGreaterEqual(hw.nucleos_cpu, 1)
        self.assertTrue(hw.motores_disponiveis["volumetrico_local"])
        self.assertIn("Hardware IA", hw.formatar_markdown())

    def test_textura_dilatada_elimina_halos_transparentes(self):
        img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rectangle((10, 10, 22, 22), fill=(200, 100, 50, 255))
        dilatada = np.asarray(gerar_textura_dilatada(img))
        # Canto que era preto transparente deve herdar a cor exata da borda opaca
        self.assertEqual(tuple(dilatada[0, 0]), (200, 100, 50))

    def test_auto_orientacao_e_escala_cm(self):
        caixa = trimesh.creation.box(extents=(2.0, 4.0, 1.0))
        caixa.apply_translation((10.0, -5.0, 3.0))

        escalada, fator = normalizar_escala_cm(caixa, dimensao_max_cm=16.0)
        self.assertAlmostEqual(fator, 4.0, places=4)
        self.assertAlmostEqual(float(np.max(escalada.extents)), 16.0, places=3)

        orientada = auto_orientar_malha(escalada, eixo_vertical="Y")
        self.assertAlmostEqual(float(orientada.bounds[0][1]), 0.0, places=4)
        centro = (orientada.bounds[0] + orientada.bounds[1]) / 2.0
        self.assertAlmostEqual(float(centro[0]), 0.0, places=4)
        self.assertAlmostEqual(float(centro[2]), 0.0, places=4)

    def test_reparar_watertight_fecha_malha_aberta(self):
        # Cria uma caixa e remove 2 faces para torná-la aberta (não-watertight)
        caixa = trimesh.creation.box(extents=(4.0, 4.0, 4.0))
        aberta = trimesh.Trimesh(
            vertices=caixa.vertices, faces=caixa.faces[:-2], process=False
        )
        self.assertFalse(aberta.is_watertight)

        reparada, _ = reparar_watertight(aberta, resolucao_remesh=32)
        self.assertTrue(reparada.is_watertight)
        self.assertGreater(abs(float(reparada.volume)), 40.0)

    def test_decimacao_reduz_triangulos_mantendo_watertight(self):
        esfera = trimesh.creation.icosphere(subdivisions=4, radius=5.0)
        self.assertGreater(len(esfera.faces), 4000)

        reduzida, metodo = decimar_malha(esfera, alvo_triangulos=1200)
        self.assertNotEqual(metodo, "original")
        self.assertLess(len(reduzida.faces), len(esfera.faces))
        self.assertTrue(reduzida.is_watertight)

    def test_reconstrucao_360_volumetrico_local_watertight_e_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            img_path = _criar_objeto_rgba_organico(Path(tmp) / "emblema.png")

            # Estimador de profundidade sintético para testar caminho Depth AI
            def _depth_fake(img_pil: Image.Image) -> np.ndarray:
                h, w = img_pil.height, img_pil.width
                yy, xx = np.meshgrid(
                    np.linspace(-1, 1, h, dtype=np.float32),
                    np.linspace(-1, 1, w, dtype=np.float32),
                    indexing="ij",
                )
                return np.clip(1.0 - np.sqrt(xx**2 + yy**2), 0.0, 1.0)

            res = reconstruir_imagem_360(
                img_path,
                motor="volumetrico_local",
                dimensao_max_cm=14.0,
                espessura_relativa=0.35,
                resolucao_voxel=56,
                alvo_triangulos=5000,
                remover_fundo=False,
                usar_depth_ai=True,
                estimador_profundidade=_depth_fake,
            )

            self.assertEqual(res.motor_utilizado, "volumetrico_local")
            self.assertTrue(res.relatorio_pos.watertight_depois)
            self.assertIn("Pós-Processamento 360°", res.relatorio_pos.formatar_markdown())

            # Base apoiada em Y = 0 e maior dimensão exatamente 14.0 cm
            self.assertAlmostEqual(float(res.malha.bounds[0][1]), 0.0, places=3)
            self.assertAlmostEqual(float(np.max(res.malha.extents)), 14.0, delta=0.1)

            val = validar_geometria(res.malha)
            self.assertTrue(val.valido_basico)
            self.assertTrue(val.todas_watertight)
            self.assertGreater(val.volume_cm3, 10.0)

            glb = exportar_modelo(res.malha, Path(tmp) / "obj360.glb", formato="glb")
            stl = exportar_modelo(res.malha, Path(tmp) / "obj360.stl", formato="stl")
            self.assertTrue(validar_glb(glb).todas_watertight)
            self.assertTrue(stl.is_file())
            self.assertGreater(stl.stat().st_size, 1000)

    def test_worker_externo_isolado_ponta_a_ponta(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            img_path = _criar_objeto_rgba_organico(pasta / "entrada.png")
            worker_script = pasta / "fake_triposr_worker.py"
            worker_script.write_text(
                "import sys, trimesh\n"
                "out = sys.argv[2]\n"
                "m = trimesh.creation.icosphere(subdivisions=2, radius=1.0)\n"
                "m.export(out, file_type='glb')\n",
                encoding="utf-8",
            )

            cmd = f'"{sys.executable}" "{worker_script}" "{{input}}" "{{output}}"'
            with patch.dict(os.environ, {"MAK3D_TRIPOSR_CMD": cmd}):
                hw = detectar_hardware_ia()
                self.assertTrue(hw.motores_disponiveis["triposr"])

                res = reconstruir_imagem_360(
                    img_path,
                    motor="triposr",
                    dimensao_max_cm=12.0,
                    garantir_watertight=True,
                    auto_orientar=True,
                )
                self.assertEqual(res.motor_utilizado, "triposr")
                self.assertTrue(res.relatorio_pos.watertight_depois)
                self.assertAlmostEqual(float(np.max(res.malha.extents)), 12.0, delta=0.1)
                self.assertAlmostEqual(float(res.malha.bounds[0][1]), 0.0, places=3)

        # Sem variável de ambiente configurada deve gerar mensagem clara
        with patch.dict(os.environ, {"MAK3D_TRELLIS_CMD": ""}):
            with self.assertRaises(RuntimeError):
                executar_worker_360_externo("trellis", "qualquer.png")


if __name__ == "__main__":
    unittest.main()
