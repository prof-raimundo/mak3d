"""Testes de integração, critérios AC-01..AC-18 e regressão golden da Fatia Vertical VIRTUHAR3D."""

import hashlib
from pathlib import Path
import tempfile
import unittest

import trimesh

from core.virtuhar3d import (
    carregar_manifesto,
    construir_asset_manifesto,
    exportar_glb_virtuhar3d,
    gerar_fragmento_pecas_json,
    salvar_relatorios_validacao,
    validar_asset_glb,
)
from core.virtuhar3d.exportador_glb import _desempacotar_glb

MANIFESTO_PATH = Path(__file__).resolve().parent.parent / "exemplos" / "virtuhar3d_mvp.yaml"


class TestVirtuhar3DFatiaVertical(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifesto = carregar_manifesto(MANIFESTO_PATH)

    def test_manifesto_contem_tres_ativos_fatia_vertical(self) -> None:
        ids = [a.id for a in self.manifesto.assets]
        self.assertEqual(ids, ["placa-mae-lga1151", "ram-ddr4-8gb", "ram-ddr3-4gb"])
        self.assertEqual(self.manifesto.licenca_padrao["tipo"], "CC0")

    def test_geracao_e_validacao_ac01_a_ac17(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            relatorios = []
            for spec in self.manifesto.assets:
                res = construir_asset_manifesto(spec)
                destino = base / spec.arquivo
                exportar_glb_virtuhar3d(
                    res.malha,
                    spec=spec,
                    caminho_saida=destino,
                    textura_atlas=res.textura_atlas,
                    material_nome=res.material_nome,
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
                relatorios.append(rel)

            json_p, md_p = salvar_relatorios_validacao(relatorios, self.manifesto, base / "rel")
            self.assertTrue(json_p.is_file())
            self.assertTrue(md_p.is_file())

    def test_ac18_determinismo_byte_a_byte(self) -> None:
        """Executar duas vezes o pipeline deve produzir SHA-256 idêntico em todos os GLBs."""
        with tempfile.TemporaryDirectory() as tmp:
            d1 = Path(tmp) / "run1"
            d2 = Path(tmp) / "run2"
            for spec in self.manifesto.assets:
                r1 = construir_asset_manifesto(spec)
                p1 = exportar_glb_virtuhar3d(
                    r1.malha, spec, d1 / spec.arquivo, r1.textura_atlas, r1.material_nome
                )
                r2 = construir_asset_manifesto(spec)
                p2 = exportar_glb_virtuhar3d(
                    r2.malha, spec, d2 / spec.arquivo, r2.textura_atlas, r2.material_nome
                )
                h1 = hashlib.sha256(p1.read_bytes()).hexdigest()
                h2 = hashlib.sha256(p2.read_bytes()).hexdigest()
                self.assertEqual(h1, h2, f"Não-determinístico para {spec.id}")

    def test_golden_poses_placa_mae_lga1151(self) -> None:
        """Teste golden (seção 11.2): trava as posições/orientações de soquete e slots RAM na placa-mãe."""
        spec = self.manifesto.obter_asset("placa-mae-lga1151")
        res = construir_asset_manifesto(spec)
        with tempfile.TemporaryDirectory() as tmp:
            glb = exportar_glb_virtuhar3d(
                res.malha, spec, Path(tmp) / "placa.glb", res.textura_atlas, res.material_nome
            )
            doc, _ = _desempacotar_glb(glb.read_bytes())

        nos = {n["name"]: n for n in doc["nodes"]}
        golden_pos = {
            "ponto_soquete": [-0.032, 0.0056, -0.025],
            "ponto_ram1": [0.068, 0.0056, -0.015],
            "ponto_ram2": [0.088, 0.0056, -0.015],
            "ponto_hdmi_placa": [-0.1525, 0.01, -0.065],
        }
        for nome, esperado in golden_pos.items():
            self.assertIn(nome, nos)
            pos = nos[nome]["translation"]
            for a, b in zip(pos, esperado):
                self.assertAlmostEqual(a, b, places=5, msg=f"Desvio em {nome}")

        # ponto_hdmi_placa deve ter rotação não-identidade (eixo +Y apontando para -X)
        self.assertIn("rotation", nos["ponto_hdmi_placa"])

    def test_entalhes_jedec_ddr4_vs_ddr3_fisicamente_distintos(self) -> None:
        """Verifica que DDR4 (MO-309: 64,60 mm) e DDR3 (MO-269: 54,68 mm) têm entalhes em posições Z distintas."""
        spec_ddr4 = self.manifesto.obter_asset("ram-ddr4-8gb")
        spec_ddr3 = self.manifesto.obter_asset("ram-ddr3-4gb")
        m4 = construir_asset_manifesto(spec_ddr4).malha
        m3 = construir_asset_manifesto(spec_ddr3).malha

        # DDR4 tem dissipador mais espesso (7,5 mm) que DDR3 nua com chips (4,0 mm)
        self.assertAlmostEqual(float(m4.extents[0]), 0.0075, delta=0.0002)
        self.assertAlmostEqual(float(m3.extents[0]), 0.0040, delta=0.0002)

        # Verifica abertura física via interseção CSG (`manifold`) na coordenada do respectivo entalhe
        # e presença de material PCB sólido onde está o entalhe do outro padrão!
        z_ddr4 = (0.13335 / 2.0) - 0.06460  # +0.002075 m
        z_ddr3 = (0.13335 / 2.0) - 0.05468  # +0.011995 m
        self.assertAlmostEqual(abs(z_ddr3 - z_ddr4) * 1000.0, 9.92, delta=0.05)

        sonda_ddr4 = trimesh.creation.box(extents=(0.001, 0.002, 0.0008))
        sonda_ddr4.apply_translation((0.0, 0.002, z_ddr4))
        sonda_ddr3 = trimesh.creation.box(extents=(0.001, 0.002, 0.0008))
        sonda_ddr3.apply_translation((0.0, 0.002, z_ddr3))

        def _vol_intersecao(malha: trimesh.Trimesh, sonda: trimesh.Trimesh) -> float:
            inter = trimesh.boolean.intersection([malha, sonda], engine="manifold")
            return 0.0 if inter.is_empty else float(inter.volume)

        self.assertAlmostEqual(_vol_intersecao(m4, sonda_ddr4), 0.0, places=12, msg="DDR4 deve estar vazada no entalhe MO-309")
        self.assertGreater(_vol_intersecao(m4, sonda_ddr3), 0.0, msg="DDR4 deve ser sólida na posição do entalhe DDR3")
        self.assertGreater(_vol_intersecao(m3, sonda_ddr4), 0.0, msg="DDR3 deve ser sólida na posição do entalhe DDR4")
        self.assertAlmostEqual(_vol_intersecao(m3, sonda_ddr3), 0.0, places=12, msg="DDR3 deve estar vazada no entalhe MO-269")

    def test_fragmento_pecas_json_compativel_com_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            frag_path = Path(tmp) / "pecas_fragmento.json"
            payload = gerar_fragmento_pecas_json(self.manifesto, frag_path)
            self.assertEqual(payload["schemaVersion"], "1.0.0")
            self.assertEqual(len(payload["pecas"]), 3)
            for peca in payload["pecas"]:
                for campo in (
                    "id",
                    "nome",
                    "tipo",
                    "modelo3d",
                    "pontosDeEncaixe",
                    "sensivelESD",
                    "consumoW",
                    "atributos",
                    "textoAlternativo",
                    "descricao",
                    "licenca",
                ):
                    self.assertIn(campo, peca)
                self.assertEqual(peca["licenca"]["tipo"], "CC0")
                self.assertIn("url", peca["licenca"])


if __name__ == "__main__":
    unittest.main()
