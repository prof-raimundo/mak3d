"""Testes de integração, critérios AC-01..AC-18 e regressão golden do Pacote MVP VIRTUHAR3D (Fatia + Lotes A–D)."""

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


class TestVirtuhar3DMvpCompleto(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifesto = carregar_manifesto(MANIFESTO_PATH)

    def test_manifesto_contem_16_ativos_mvp_e_auxiliar(self) -> None:
        ids = [a.id for a in self.manifesto.assets]
        self.assertEqual(len(ids), 18)
        esperados = {
            "placa-mae-lga1151",
            "ram-ddr4-8gb",
            "ram-ddr3-4gb",
            "cpu-lga1151-i3",
            "cpu-am4-ryzen",
            "cooler-lga1151",
            "pasta-termica",
            "pasta-gota",
            "fonte-500w",
            "cabo-atx-24p",
            "cabo-eps-8p",
            "cabo-video-hdmi",
            "cabo-forca-ac",
            "cabo-forca-nema",
            "bancada-esd",
            "monitor-virtual",
            "pulseira-esd",
            "chave-fenda",
        }
        self.assertEqual(set(ids), esperados)
        self.assertEqual(self.manifesto.licenca_padrao["tipo"], "CC0")

    def test_geracao_e_validacao_ac01_a_ac17_todos_os_lotes(self) -> None:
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
                    r1.malha,
                    spec,
                    d1 / spec.arquivo,
                    r1.textura_atlas,
                    r1.material_nome,
                    materiais_specs=r1.materiais_specs,
                )
                r2 = construir_asset_manifesto(spec)
                p2 = exportar_glb_virtuhar3d(
                    r2.malha,
                    spec,
                    d2 / spec.arquivo,
                    r2.textura_atlas,
                    r2.material_nome,
                    materiais_specs=r2.materiais_specs,
                )
                h1 = hashlib.sha256(p1.read_bytes()).hexdigest()
                h2 = hashlib.sha256(p2.read_bytes()).hexdigest()
                self.assertEqual(h1, h2, f"Não-determinístico para {spec.id}")

    def test_golden_poses_placa_mae_lga1151(self) -> None:
        """Teste golden (seção 11.2/11.3): garante que Lote A preserva 100% das poses da Fatia Vertical."""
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

        # Pontos reservados V1 já presentes no Lote A
        for p_v1 in ("ponto_sata1", "ponto_sata2", "ponto_m2"):
            self.assertIn(p_v1, nos)
        self.assertIn("rotation", nos["ponto_hdmi_placa"])

    def test_d04_cooler_sobre_cpu_e_nos_animaveis_ac16(self) -> None:
        """Valida D-04 (`ponto_soquete` do cooler a -4 mm), pivôs de `ventoinha`/`interruptor` e `tela` D-07."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)

            # Cooler: ponto_soquete a -0.004 m e nó `ventoinha` com pivô elevado
            spec_cooler = self.manifesto.obter_asset("cooler-lga1151")
            rc = construir_asset_manifesto(spec_cooler)
            glb_c = exportar_glb_virtuhar3d(
                rc.malha, spec_cooler, base / "cooler.glb", rc.textura_atlas, rc.material_nome
            )
            doc_c, _ = _desempacotar_glb(glb_c.read_bytes())
            nos_c = {n["name"]: n for n in doc_c["nodes"]}
            self.assertAlmostEqual(nos_c["ponto_soquete"]["translation"][1], -0.004, places=5)
            self.assertIn("ventoinha", nos_c)
            self.assertGreater(nos_c["ventoinha"]["translation"][1], 0.04)

            # Fonte: nós `ventoinha` e `interruptor` (D-10)
            spec_fonte = self.manifesto.obter_asset("fonte-500w")
            rf = construir_asset_manifesto(spec_fonte)
            glb_f = exportar_glb_virtuhar3d(
                rf.malha, spec_fonte, base / "fonte.glb", rf.textura_atlas, rf.material_nome
            )
            doc_f, _ = _desempacotar_glb(glb_f.read_bytes())
            nos_f = {n["name"]: n for n in doc_f["nodes"]}
            self.assertIn("ventoinha", nos_f)
            self.assertIn("interruptor", nos_f)

            # Monitor: nó `tela` separado com material `monitor_tela` (D-07)
            spec_mon = self.manifesto.obter_asset("monitor-virtual")
            rm = construir_asset_manifesto(spec_mon)
            glb_m = exportar_glb_virtuhar3d(
                rm.malha, spec_mon, base / "monitor.glb", materiais_specs=rm.materiais_specs
            )
            doc_m, _ = _desempacotar_glb(glb_m.read_bytes())
            nos_m = {n["name"]: n for n in doc_m["nodes"]}
            mats_m = [m["name"] for m in doc_m["materials"]]
            self.assertIn("tela", nos_m)
            self.assertEqual(mats_m, ["monitor_corpo", "monitor_tela"])

    def test_entalhes_jedec_ddr4_vs_ddr3_fisicamente_distintos(self) -> None:
        spec_ddr4 = self.manifesto.obter_asset("ram-ddr4-8gb")
        spec_ddr3 = self.manifesto.obter_asset("ram-ddr3-4gb")
        m4 = construir_asset_manifesto(spec_ddr4).malha
        m3 = construir_asset_manifesto(spec_ddr3).malha
        assert isinstance(m4, trimesh.Trimesh) and isinstance(m3, trimesh.Trimesh)

        self.assertAlmostEqual(float(m4.extents[0]), 0.0075, delta=0.0002)
        self.assertAlmostEqual(float(m3.extents[0]), 0.0040, delta=0.0002)

        z_ddr4 = (0.13335 / 2.0) - 0.06460
        z_ddr3 = (0.13335 / 2.0) - 0.05468
        self.assertAlmostEqual(abs(z_ddr3 - z_ddr4) * 1000.0, 9.92, delta=0.05)

        sonda_ddr4 = trimesh.creation.box(extents=(0.001, 0.002, 0.0008))
        sonda_ddr4.apply_translation((0.0, 0.002, z_ddr4))
        sonda_ddr3 = trimesh.creation.box(extents=(0.001, 0.002, 0.0008))
        sonda_ddr3.apply_translation((0.0, 0.002, z_ddr3))

        def _vol_intersecao(malha: trimesh.Trimesh, sonda: trimesh.Trimesh) -> float:
            inter = trimesh.boolean.intersection([malha, sonda], engine="manifold")
            return 0.0 if inter.is_empty else float(inter.volume)

        self.assertAlmostEqual(_vol_intersecao(m4, sonda_ddr4), 0.0, places=12)
        self.assertGreater(_vol_intersecao(m4, sonda_ddr3), 0.0)
        self.assertGreater(_vol_intersecao(m3, sonda_ddr4), 0.0)
        self.assertAlmostEqual(_vol_intersecao(m3, sonda_ddr3), 0.0, places=12)

    def test_fragmento_pecas_json_15_pecas_catalogo_mvp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            frag_path = Path(tmp) / "pecas_fragmento.json"
            payload = gerar_fragmento_pecas_json(self.manifesto, frag_path)
            self.assertEqual(payload["schemaVersion"], "1.0.0")
            # 17 peças do catálogo (exclui auxiliar pasta-gota)
            self.assertEqual(len(payload["pecas"]), 17)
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


if __name__ == "__main__":
    unittest.main()
