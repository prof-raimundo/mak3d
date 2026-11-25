from pathlib import Path
import tempfile
import unittest

import numpy as np

from core.exportador import exportar_modelo
from core.materiais import obter_materiais
from core.mount_points import MountPoint
from core.pecas import (
    ConfiguracaoPC,
    construir_fonte_psu,
    construir_gabinete,
    construir_pc_completo,
    construir_placa_mae,
    construir_water_cooler,
    gerar_pc_completo,
    validar_compatibilidade_pc,
)
from core.validador import validar_geometria, validar_glb


class TestPCBuilderAndComponents(unittest.TestCase):
    def test_novas_pecas_individuais_watertight(self):
        cenas = [
            ("placa_mae_atx", construir_placa_mae("ATX")),
            ("placa_mae_matx", construir_placa_mae("mATX")),
            ("fonte_psu", construir_fonte_psu()),
            ("water_cooler", construir_water_cooler()),
            ("gabinete_atx", construir_gabinete("Mid-Tower ATX")),
            ("gabinete_matx", construir_gabinete("Compacto mATX")),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for nome, cena in cenas:
                res = validar_geometria(cena)
                self.assertTrue(res.valido_basico, f"{nome} inválido")
                self.assertTrue(
                    res.todas_watertight,
                    f"{nome} possui geometrias abertas: {res.geometrias_nao_watertight}",
                )
                self.assertTrue(res.normais_consistentes, f"{nome} normais inconsistentes")
                self.assertGreater(res.volume_cm3, 10.0)

                glb = Path(tmp) / f"{nome}.glb"
                exportar_modelo(cena, glb, formato="glb")
                res_glb = validar_glb(glb)
                self.assertTrue(res_glb.todas_watertight)

    def test_mount_point_matriz_e_explosao(self):
        mp = MountPoint(
            nome="slot_teste",
            categoria="pcie",
            posicao=(1.0, 2.0, 3.0),
            rotacao_deg=(90.0, 0.0, 0.0),
            vetor_explosao=(0.0, 0.0, 10.0),
        )
        m0 = mp.matriz_transformacao(fator_explosao=0.0)
        m1 = mp.matriz_transformacao(fator_explosao=1.0)
        np.testing.assert_allclose(m0[:3, 3], [1.0, 2.0, 3.0])
        np.testing.assert_allclose(m1[:3, 3], [1.0, 2.0, 13.0])
        # Determinante +1 garante rotação própria (sem espelhamento)
        self.assertAlmostEqual(float(np.linalg.det(m0[:3, :3])), 1.0, places=5)

    def test_compatibilidade_pc_detecta_incompatibilidade_atx_em_matx(self):
        cfg_invalida = ConfiguracaoPC(
            formato_gabinete="Compacto mATX",
            formato_placa_mae="ATX",
            gpu_fans=3,
        )
        rel = validar_compatibilidade_pc(cfg_invalida)
        self.assertFalse(rel.compativel)
        self.assertTrue(any("ATX" in e for e in rel.erros))
        with self.assertRaises(ValueError):
            construir_pc_completo(cfg_invalida)

        # Compacto mATX + placa mATX + 3 coolers gera aviso de limite de fans, mas é compatível
        cfg_matx = ConfiguracaoPC(
            formato_gabinete="Compacto mATX",
            formato_placa_mae="mATX",
            gpu_fans=2,
            qtd_coolers_frontais=3,
        )
        rel_matx = validar_compatibilidade_pc(cfg_matx)
        self.assertTrue(rel_matx.compativel)
        self.assertGreater(rel_matx.folga_gpu_cm or 0.0, 5.0)
        self.assertGreater(len(rel_matx.avisos), 0)

    def test_pc_completo_montado_vs_explodido_hierarquia_e_export(self):
        mats = obter_materiais(preset="Crimson Gaming", acabamento_metal="Escovado")
        cfg_montado = ConfiguracaoPC(
            formato_gabinete="Mid-Tower ATX",
            formato_placa_mae="ATX",
            qtd_ram=4,
            ram_rgb=True,
            incluir_ssd_nvme=True,
            formato_hd="3.5",
            gpu_fans=3,
            qtd_coolers_frontais=3,
            incluir_cooler_traseiro=True,
            incluir_water_cooler=True,
            incluir_psu=True,
            incluir_vidro_lateral=True,
            fator_explosao=0.0,
        )
        cfg_explodido = ConfiguracaoPC(**{**cfg_montado.__dict__, "fator_explosao": 1.0})

        cena_montado, rel = construir_pc_completo(cfg_montado, materiais=mats)
        cena_explodido, _ = construir_pc_completo(cfg_explodido, materiais=mats)

        self.assertTrue(rel.compativel)
        self.assertIn("Compatível", rel.formatar_markdown())

        # Verifica hierarquia de nós preservada
        nos = set(cena_montado.graph.nodes_geometry)
        for prefixo in (
            "gabinete/",
            "placa_mae/",
            "ram_slot_0/",
            "ram_slot_3/",
            "ssd_nvme/",
            "gpu/",
            "water_cooler_aio/",
            "fonte_psu/",
            "hard_disk/",
            "cooler_frontal_0/",
            "cooler_traseiro/",
        ):
            self.assertTrue(
                any(n.startswith(prefixo) for n in nos),
                f"Prefixo ausente na cena do PC: {prefixo}",
            )

        res_m = validar_geometria(cena_montado)
        res_e = validar_geometria(cena_explodido)
        self.assertTrue(res_m.todas_watertight)
        self.assertTrue(res_m.normais_consistentes)
        self.assertTrue(res_e.todas_watertight)

        # Vista explodida deve expandir o bounding-box significativamente em X e Z
        self.assertGreater(res_e.dimensoes_cm[0], res_m.dimensoes_cm[0] + 10.0)
        self.assertGreater(res_e.dimensoes_cm[2], res_m.dimensoes_cm[2] + 10.0)

        with tempfile.TemporaryDirectory() as tmp:
            glb_path, _ = gerar_pc_completo(
                Path(tmp) / "pc_completo.glb", cfg=cfg_montado, materiais=mats
            )
            res_glb = validar_glb(glb_path)
            self.assertTrue(res_glb.valido_basico)
            self.assertTrue(res_glb.todas_watertight)

            stl_path = exportar_modelo(
                cena_montado, Path(tmp) / "pc_completo.stl", formato="stl"
            )
            self.assertTrue(stl_path.is_file())
            self.assertGreater(stl_path.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
