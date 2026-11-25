import io
import json
from pathlib import Path
import tempfile
import time
import unittest

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from typer.testing import CliRunner

from api.server import VERSAO_API, criar_app
import cli
from core.paths import BASE_DIR
from core.plugins import RegistroPlugins, obter_registro_plugins
from core.validador import validar_geometria, validar_glb


def _criar_png_bytes() -> bytes:
    img = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((14, 14, 82, 82), fill=(50, 140, 220, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestPluginsCLIEAPI(unittest.TestCase):
    def test_plugins_carregamento_nativo_e_dinamico(self):
        reg = obter_registro_plugins(recarregar=True)
        ids = {p.id for p in reg.listar_pecas()}
        self.assertIn("ssd_nvme", ids)
        self.assertIn("suporte_gpu_rgb", ids)

        cena_suporte = reg.construir_peca("suporte_gpu_rgb", altura_cm=13.0)
        res = validar_geometria(cena_suporte)
        self.assertTrue(res.valido_basico)
        self.assertTrue(res.todas_watertight)

        # Testa carregamento de plugin externo dinâmico a partir de pasta temporária
        with tempfile.TemporaryDirectory() as tmp:
            plugin_arq = Path(tmp) / "cubo_custom.py"
            plugin_arq.write_text(
                "import trimesh\n"
                "def _build(lado=5.0, materiais=None):\n"
                "    s = trimesh.Scene()\n"
                "    m = trimesh.creation.box((lado, lado, lado))\n"
                "    if materiais:\n"
                "        m.visual.material = materiais['aluminio']\n"
                "    s.add_geometry(m, node_name='cubo')\n"
                "    return s\n"
                "def registrar(registro):\n"
                "    registro.registrar_peca(id='cubo_teste', nome='Cubo Teste', parametros_padrao={'lado': 4.0})(_build)\n",
                encoding="utf-8",
            )
            reg_isolado = RegistroPlugins()
            carregados = reg_isolado.carregar_pasta_plugins(tmp)
            self.assertEqual(carregados, ["cubo_teste"])
            cena = reg_isolado.construir_peca("cubo_teste", lado=6.0)
            self.assertAlmostEqual(float(cena.extents[0]), 6.0, places=3)

    def test_cli_list_hardware_pc_build_e_batch_yaml(self):
        runner = CliRunner()

        r_list = runner.invoke(cli.app, ["list"])
        self.assertEqual(r_list.exit_code, 0, r_list.output)
        self.assertIn("suporte_gpu_rgb", r_list.output)

        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            saida_stl = pasta / "ssd.stl"
            r_hw = runner.invoke(
                cli.app,
                ["hardware", "ssd_nvme", "--formato", "stl", "--saida", str(saida_stl)],
            )
            self.assertEqual(r_hw.exit_code, 0, r_hw.output)
            self.assertTrue(saida_stl.is_file())

            saida_plugin = pasta / "suporte.glb"
            r_pl = runner.invoke(
                cli.app,
                [
                    "hardware",
                    "suporte_gpu_rgb",
                    "--param",
                    "altura_cm=12.0",
                    "--saida",
                    str(saida_plugin),
                ],
            )
            self.assertEqual(r_pl.exit_code, 0, r_pl.output)
            self.assertTrue(validar_glb(saida_plugin).todas_watertight)

            saida_pc = pasta / "meu_pc.glb"
            r_pc = runner.invoke(
                cli.app,
                [
                    "pc-build",
                    "--placa-mae",
                    "mATX",
                    "--gabinete",
                    "Compacto mATX",
                    "--gpu-fans",
                    "2",
                    "--ram",
                    "2",
                    "--saida",
                    str(saida_pc),
                ],
            )
            self.assertEqual(r_pc.exit_code, 0, r_pc.output)
            self.assertTrue(validar_glb(saida_pc).todas_watertight)

            # Testa batch real usando exemplos/catalogo_batch.yaml
            batch_out = pasta / "lote"
            manifesto = BASE_DIR / "exemplos" / "catalogo_batch.yaml"
            r_batch = runner.invoke(
                cli.app, ["batch", str(manifesto), "--saida-dir", str(batch_out)]
            )
            self.assertEqual(r_batch.exit_code, 0, r_batch.output)
            rel_json = batch_out / "relatorio_batch.json"
            self.assertTrue(rel_json.is_file())
            dados_rel = json.loads(rel_json.read_text(encoding="utf-8"))
            self.assertEqual(dados_rel["total_gerados"], 4)
            for item in dados_rel["itens"]:
                self.assertTrue(Path(item["arquivo"]).is_file())
                self.assertTrue(item["watertight"])

    def test_api_rest_endpoints_e_job_assincrono_360(self):
        with tempfile.TemporaryDirectory() as tmp:
            api_app = criar_app(diretorio_saida=tmp)
            client = TestClient(api_app)

            # 1. Health & Catálogo
            r_health = client.get("/health")
            self.assertEqual(r_health.status_code, 200)
            self.assertEqual(r_health.json()["versao"], VERSAO_API)

            r_cat = client.get("/api/v1/catalogo")
            self.assertEqual(r_cat.status_code, 200)
            ids_api = {p["id"] for p in r_cat.json()["pecas"]}
            self.assertIn("suporte_gpu_rgb", ids_api)

            # 2. Hardware + Download
            r_hw = client.post(
                "/api/v1/hardware",
                json={
                    "peca_id": "suporte_gpu_rgb",
                    "formato": "glb",
                    "preset_pbr": "Crimson Gaming",
                    "parametros": {"altura_cm": 10.5},
                },
            )
            self.assertEqual(r_hw.status_code, 200, r_hw.text)
            payload_hw = r_hw.json()
            self.assertTrue(payload_hw["telemetria"]["todas_watertight"])

            r_dl = client.get(payload_hw["download_url"])
            self.assertEqual(r_dl.status_code, 200)
            self.assertGreater(len(r_dl.content), 500)

            # 3. PC Builder válido vs incompatível (422)
            r_pc_ok = client.post(
                "/api/v1/pc-build",
                json={
                    "formato_gabinete": "Mid-Tower ATX",
                    "formato_placa_mae": "ATX",
                    "qtd_ram": 2,
                    "gpu_fans": 3,
                },
            )
            self.assertEqual(r_pc_ok.status_code, 200, r_pc_ok.text)
            self.assertTrue(r_pc_ok.json()["compatibilidade"]["compativel"])

            r_pc_err = client.post(
                "/api/v1/pc-build",
                json={
                    "formato_gabinete": "Compacto mATX",
                    "formato_placa_mae": "ATX",
                },
            )
            self.assertEqual(r_pc_err.status_code, 422)

            # 4. Job assíncrono de Reconstrução 360°
            r_job = client.post(
                "/api/v1/jobs/reconstrucao-360",
                files={"imagem": ("obj.png", _criar_png_bytes(), "image/png")},
                data={
                    "motor": "volumetrico_local",
                    "formato": "glb",
                    "resolucao_voxel": "40",
                    "remover_fundo": "false",
                },
            )
            self.assertEqual(r_job.status_code, 202, r_job.text)
            job_id = r_job.json()["job_id"]

            estado_final = None
            for _ in range(40):
                r_poll = client.get(f"/api/v1/jobs/{job_id}")
                self.assertEqual(r_poll.status_code, 200)
                estado_final = r_poll.json()
                if estado_final["status"] in ("completed", "failed"):
                    break
                time.sleep(0.1)

            self.assertIsNotNone(estado_final)
            self.assertEqual(estado_final["status"], "completed", estado_final)
            self.assertTrue(estado_final["telemetria"]["todas_watertight"])
            r_dl_360 = client.get(estado_final["download_url"])
            self.assertEqual(r_dl_360.status_code, 200)
            self.assertGreater(len(r_dl_360.content), 1000)

            # 5. Segurança: bloqueio de path traversal
            r_sec = client.get("/api/v1/arquivos/..%5Cpyproject.toml")
            self.assertIn(r_sec.status_code, (400, 404))


if __name__ == "__main__":
    unittest.main()
