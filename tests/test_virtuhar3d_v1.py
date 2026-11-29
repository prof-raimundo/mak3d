"""Testes normativos da V1 (M02 — 25 assets: 16 MVP + 9 V1) e alinhamento milimétrico D-19/D-21..D-25."""

import hashlib
from pathlib import Path
import tempfile
import unittest

import numpy as np

from core.virtuhar3d import (
    carregar_manifesto,
    construir_asset_manifesto,
    exportar_glb_virtuhar3d,
    gerar_fragmento_pecas_json,
    validar_asset_glb,
)
from core.virtuhar3d.exportador_glb import _desempacotar_glb

MANIFESTO_V1_PATH = Path(__file__).resolve().parent.parent / "exemplos" / "virtuhar3d_v1.yaml"


class TestVirtuhar3DV1Completo(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifesto = carregar_manifesto(MANIFESTO_V1_PATH)

    def test_manifesto_v1_contem_25_ativos_e_24_pecas_catalogo(self) -> None:
        self.assertEqual(len(self.manifesto.assets), 34)
        with tempfile.TemporaryDirectory() as tmp:
            payload = gerar_fragmento_pecas_json(self.manifesto, Path(tmp) / "pecas.json")
            self.assertEqual(payload["schemaVersion"], "1.0.0")
            self.assertEqual(len(payload["pecas"]), 33)
            for p in payload["pecas"]:
                self.assertEqual(p["licenca"]["tipo"], "CC0")
                self.assertIsInstance(p["consumoW"], int)

    def test_geracao_e_validacao_ac01_a_ac17_todos_25_ativos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for spec in self.manifesto.assets:
                res = construir_asset_manifesto(spec)
                destino = base / spec.arquivo
                exportar_glb_virtuhar3d(
                    res.malha,
                    spec=spec,
                    caminho_saida=destino,
                    textura_atlas=res.textura_atlas,
                    material_nome=res.material_nome,
                    materiais_specs=res.materiais_specs,
                )
                rel = validar_asset_glb(
                    destino,
                    spec=spec,
                    manifesto=self.manifesto,
                    textos_serigrafia=res.textos_serigrafia,
                    exigir_meshopt=False,
                )
                falhas = [f"{c.codigo}: {c.detalhe}" for c in rel.criterios if not c.aprovado]
                self.assertTrue(rel.aprovado, f"Falhas em {spec.id}: {falhas}")

    def test_ac18_determinismo_byte_a_byte_v1(self) -> None:
        v1_ids = (
            "gabinete-atx",
            "espelho-traseiro",
            "espacadores-atx",
            "cooler-torre-170mm",
            "ssd-sata-480gb",
            "gpu-gtx-pcie",
            "cabo-pcie-6p",
            "cabo-sata-dados",
            "cabo-painel-frontal",
        )
        with tempfile.TemporaryDirectory() as tmp:
            d1 = Path(tmp) / "r1"
            d2 = Path(tmp) / "r2"
            for aid in v1_ids:
                spec = self.manifesto.obter_asset(aid)
                r1 = construir_asset_manifesto(spec)
                p1 = exportar_glb_virtuhar3d(
                    r1.malha, spec, d1 / spec.arquivo, r1.textura_atlas, r1.material_nome, materiais_specs=r1.materiais_specs
                )
                r2 = construir_asset_manifesto(spec)
                p2 = exportar_glb_virtuhar3d(
                    r2.malha, spec, d2 / spec.arquivo, r2.textura_atlas, r2.material_nome, materiais_specs=r2.materiais_specs
                )
                self.assertEqual(
                    hashlib.sha256(p1.read_bytes()).hexdigest(),
                    hashlib.sha256(p2.read_bytes()).hexdigest(),
                    f"Não determinístico em {aid}",
                )

    def test_d21_d22_alinhamento_exato_cabos_e_reset_sw(self) -> None:
        """Verifica D-21 (`ponto_f_panel_reset`) e D-22 (deltas de cabos rígidos <= 0,5 mm na bancada)."""
        bancada = {p.nome: np.array(p.posicao_m) for p in self.manifesto.obter_asset("bancada-esd").pontos}
        mobo = {p.nome: np.array(p.posicao_m) for p in self.manifesto.obter_asset("placa-mae-lga1151").pontos}
        fonte = {p.nome: np.array(p.posicao_m) for p in self.manifesto.obter_asset("fonte-500w").pontos}
        monitor = {p.nome: np.array(p.posicao_m) for p in self.manifesto.obter_asset("monitor-virtual").pontos}

        # D-21: ponto_f_panel_reset presente na placa-mãe
        self.assertIn("ponto_f_panel_reset", mobo)
        # D-23: ponto_gabinete e 4 tomadas (NBR/NEMA 115V/230V) presentes na bancada
        self.assertIn("ponto_gabinete", bancada)
        for tom in (
            "ponto_tomada_nbr_115",
            "ponto_tomada_nbr_230",
            "ponto_tomada_nema_115",
            "ponto_tomada_nema_230",
        ):
            self.assertIn(tom, bancada)
        self.assertIn("ponto_energia_ac", fonte)

        # D-22: deltas exatos dos cabos MVP (<= 0,5 mm)
        p_mobo = bancada["ponto_placa_mae"]
        p_fonte = bancada["ponto_fonte"]
        p_mon = bancada["ponto_monitor"]

        pares = [
            ("cabo-atx-24p", "ponto_saida_24pinos", (p_fonte + fonte["ponto_saida_24pinos"]) - (p_mobo + mobo["ponto_24pinos"])),
            ("cabo-eps-8p", "ponto_saida_eps", (p_fonte + fonte["ponto_saida_eps"]) - (p_mobo + mobo["ponto_eps"])),
            ("cabo-video-hdmi", "ponto_hdmi_monitor", (p_mon + monitor["ponto_hdmi_monitor"]) - (p_mobo + mobo["ponto_hdmi_placa"])),
            ("cabo-forca-ac", "ponto_energia_ac", (p_fonte + fonte["ponto_energia_ac"]) - bancada["ponto_tomada_nbr_230"]),
            ("cabo-forca-nema", "ponto_energia_ac", (p_fonte + fonte["ponto_energia_ac"]) - bancada["ponto_tomada_nema_115"]),
        ]
        for cabo_id, ponto_fim, delta_esperado in pares:
            pontos_cabo = {p.nome: np.array(p.posicao_m) for p in self.manifesto.obter_asset(cabo_id).pontos}
            erro_mm = float(np.linalg.norm(pontos_cabo[ponto_fim] - delta_esperado)) * 1000.0
            self.assertLessEqual(erro_mm, 0.5, f"{cabo_id}.{ponto_fim} desviou {erro_mm:.2f} mm")

        # Verifica que nenhum vértice do cabo HDMI invade o volume da tela do monitor (Z > -0.235 para Y > 0.88)
        spec_hdmi = self.manifesto.obter_asset("cabo-video-hdmi")
        res_hdmi = construir_asset_manifesto(spec_hdmi)
        verts_mundo = res_hdmi.malha.vertices + (p_mobo + mobo["ponto_hdmi_placa"])
        invadindo_tela = verts_mundo[
            (verts_mundo[:, 1] > 0.88)
            & (verts_mundo[:, 0] > -0.36)
            & (verts_mundo[:, 0] < 0.20)
            & (verts_mundo[:, 2] > -0.234)
        ]
        self.assertEqual(
            len(invadindo_tela),
            0,
            f"{len(invadindo_tela)} vértices do cabo HDMI invadiram o volume do monitor!",
        )

    def test_v1_nos_animaveis_e_folga_espacadores(self) -> None:
        """Verifica nós animáveis V1 (AC-16) e folga exata de 6,5 mm dos espaçadores no gabinete."""
        spec_gab = self.manifesto.obter_asset("gabinete-atx")
        pts_gab = {p.nome: p.posicao_m for p in spec_gab.pontos}
        self.assertAlmostEqual(pts_gab["ponto_placa_mae"][1] - pts_gab["ponto_espacadores"][1], 0.0065, places=5)

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for aid, nos_esperados in (
                ("placa-mae-lga1151", ("placa_principal", "led_cpu", "led_dram", "led_vga", "led_boot")),
                ("gabinete-atx", ("chassi", "botao_power")),
                ("cooler-torre-170mm", ("dissipador", "ventoinha")),
                ("gpu-gtx-pcie", ("gpu_corpo", "ventoinha_1", "ventoinha_2")),
                ("fan-120mm", ("moldura", "ventoinha")),
                ("placa-diagnostico-post", ("placa_post", "display_hex")),
            ):
                spec = self.manifesto.obter_asset(aid)
                res = construir_asset_manifesto(spec)
                glb = exportar_glb_virtuhar3d(res.malha, spec, base / f"{aid}.glb", res.textura_atlas, res.material_nome)
                doc, _ = _desempacotar_glb(glb.read_bytes())
                nomes = {n["name"] for n in doc["nodes"]}
                for no in nos_esperados:
                    self.assertIn(no, nomes)


if __name__ == "__main__":
    unittest.main()
