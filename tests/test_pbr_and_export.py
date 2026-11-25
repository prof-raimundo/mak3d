import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageDraw
import trimesh

from core.exportador import FORMATOS_SUPORTADOS, exportar_modelo
from core.materiais import (
    ACABAMENTOS_METAL,
    PRESETS_PBR,
    hex_para_rgba,
    obter_materiais,
)
from core.pecas import construir_gpu, construir_hard_disk, construir_ssd_nvme
from core.validador import (
    formatar_telemetria_markdown,
    validar_geometria,
    validar_glb,
)


class TestPBRAndMultiFormatExport(unittest.TestCase):
    def test_hex_para_rgba_varios_formatos(self):
        self.assertEqual(hex_para_rgba("#FF0000"), (1.0, 0.0, 0.0, 1.0))
        self.assertEqual(hex_para_rgba("#0F0"), (0.0, 1.0, 0.0, 1.0))
        r, g, b, a = hex_para_rgba("rgb(0, 127.5, 255)")
        self.assertAlmostEqual(r, 0.0, places=3)
        self.assertAlmostEqual(g, 0.5, places=3)
        self.assertAlmostEqual(b, 1.0, places=3)
        self.assertAlmostEqual(a, 1.0, places=3)

        with self.assertRaises(ValueError):
            hex_para_rgba("#12345")

    def test_presets_pbr_e_customizacao_dinamica(self):
        for preset in PRESETS_PBR:
            for acab in ACABAMENTOS_METAL:
                mats = obter_materiais(preset=preset, acabamento_metal=acab)
                self.assertIn("pcb_preto", mats)
                self.assertIn("rgb_ciano", mats)
                metal, rug = ACABAMENTOS_METAL[acab]
                self.assertAlmostEqual(mats["metal_escuro"].metallicFactor, metal)
                self.assertAlmostEqual(mats["metal_escuro"].roughnessFactor, rug)

        custom = obter_materiais(
            cor_pcb="#FF0000", cor_metal="#00FF00", cor_rgb="#0000FF"
        )
        # Trimesh armazena baseColorFactor como uint8 [0..255]
        self.assertEqual(int(custom["pcb_preto"].baseColorFactor[0]), 255)
        self.assertEqual(int(custom["pcb_preto"].baseColorFactor[1]), 0)
        self.assertEqual(int(custom["metal_escuro"].baseColorFactor[1]), 255)
        self.assertEqual(int(custom["rgb_ciano"].baseColorFactor[2]), 255)
        self.assertGreater(float(custom["rgb_ciano"].emissiveFactor[2]), 0.9)

        with self.assertRaises(ValueError):
            obter_materiais(preset="Inexistente")

    def test_exportacao_multi_formato_scene_e_escala_stl_mm(self):
        cena = construir_ssd_nvme()
        res_cena = validar_geometria(cena)
        self.assertGreater(res_cena.volume_cm3, 0.0)
        # SSD M.2 2280 tem ~2.2 x 8.0 cm
        self.assertAlmostEqual(res_cena.dimensoes_cm[0], 2.2, delta=0.1)
        self.assertAlmostEqual(res_cena.dimensoes_cm[1], 8.0, delta=0.1)

        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            for fmt in FORMATOS_SUPORTADOS:
                destino = exportar_modelo(cena, pasta / f"ssd.{fmt}", formato=fmt)
                self.assertTrue(destino.is_file())
                self.assertGreater(destino.stat().st_size, 100)

                if fmt == "gltf":
                    # Verifica que .gltf é autocontido (sem arquivos .bin soltos)
                    doc = json.loads(destino.read_text(encoding="utf-8"))
                    self.assertTrue(
                        all(
                            buf["uri"].startswith("data:application/octet-stream;base64,")
                            for buf in doc.get("buffers", [])
                        )
                    )
                    self.assertEqual(list(pasta.glob("*.bin")), [])
                elif fmt == "stl":
                    # Verifica escala x10 (cm -> mm): 22 mm x 80 mm
                    malha_stl = trimesh.load(destino)
                    self.assertAlmostEqual(float(malha_stl.extents[0]), 22.0, delta=0.5)
                    self.assertAlmostEqual(float(malha_stl.extents[1]), 80.0, delta=0.5)
                elif fmt == "glb":
                    res_glb = validar_glb(destino)
                    self.assertTrue(res_glb.todas_watertight)

        with self.assertRaises(ValueError):
            exportar_modelo(cena, "x.fbx", formato="fbx")

    def test_hd_com_etiqueta_e_gpu_com_preset_pbr(self):
        mats = obter_materiais(preset="Branco Neve (White Edition)", acabamento_metal="Polido")
        with tempfile.TemporaryDirectory() as tmp:
            etiqueta = Path(tmp) / "etiqueta.png"
            img = Image.new("RGBA", (128, 64), (30, 60, 180, 255))
            draw = ImageDraw.Draw(img)
            draw.rectangle((10, 10, 118, 54), fill=(255, 255, 255, 255))
            img.save(etiqueta)

            cena_hd = construir_hard_disk(
                formato="3.5", materiais=mats, imagem_etiqueta=etiqueta
            )
            self.assertIn("etiqueta_hd", cena_hd.graph.nodes_geometry)
            res_hd = validar_geometria(cena_hd)
            self.assertTrue(res_hd.todas_watertight)
            self.assertGreater(res_hd.volume_cm3, 100.0)

            cena_gpu = construir_gpu(num_fans=2, materiais=mats)
            res_gpu = validar_geometria(cena_gpu)
            self.assertTrue(res_gpu.todas_watertight)

            # Telemetria Markdown formatada em cm e mm
            txt_glb = formatar_telemetria_markdown(res_gpu, formato="glb", tamanho_export_bytes=20480)
            txt_stl = formatar_telemetria_markdown(res_gpu, formato="stl", tamanho_export_bytes=40960)
            self.assertIn("cm", txt_glb)
            self.assertIn("cm³", txt_glb)
            self.assertIn("mm", txt_stl)
            self.assertIn("Watertight", txt_stl)


if __name__ == "__main__":
    unittest.main()
