import os
from pathlib import Path
import tempfile
import time
import unittest

from core.paths import (
    BASE_DIR,
    SAIDA_DIR,
    garantir_diretorio_saida,
    gerar_caminho_saida,
    limpar_saidas_antigas,
    sanitizar_prefixo,
)


class TestPaths(unittest.TestCase):
    def test_base_e_saida_sao_absolutos(self):
        self.assertTrue(BASE_DIR.is_absolute())
        self.assertTrue(SAIDA_DIR.is_absolute())
        self.assertEqual(SAIDA_DIR.parent, BASE_DIR)

    def test_sanitizar_prefixo(self):
        self.assertEqual(sanitizar_prefixo("GPU Triple/Fan!!"), "GPU_Triple_Fan")
        self.assertEqual(sanitizar_prefixo("   "), "modelo")

    def test_gerar_caminho_unico_evita_colisao(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = gerar_caminho_saida("gpu custom", diretorio=tmp, unico=True)
            p2 = gerar_caminho_saida("gpu custom", diretorio=tmp, unico=True)
            self.assertNotEqual(p1, p2)
            self.assertEqual(p1.parent, Path(tmp).resolve())
            self.assertEqual(p1.suffix, ".glb")
            self.assertTrue(p1.name.startswith("gpu_custom_"))

    def test_gerar_caminho_fixo(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = gerar_caminho_saida("ssd_nvme", extensao=".STL", diretorio=tmp, unico=False)
            self.assertEqual(p.name, "ssd_nvme.stl")

    def test_garantir_diretorio_cria_subpastas(self):
        with tempfile.TemporaryDirectory() as tmp:
            alvo = Path(tmp) / "sub" / "saida"
            criado = garantir_diretorio_saida(alvo)
            self.assertTrue(criado.is_dir())

    def test_limpar_saidas_antigas_mantem_mais_recentes(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            arquivos = []
            base_time = time.time() - 100
            for idx in range(5):
                arq = pasta / f"modelo_{idx}.glb"
                arq.write_bytes(b"glb")
                os.utime(arq, (base_time + idx, base_time + idx))
                arquivos.append(arq)

            # Arquivo .gitkeep não deve ser tocado
            gitkeep = pasta / ".gitkeep"
            gitkeep.write_text("", encoding="utf-8")

            removidos = limpar_saidas_antigas(max_arquivos=2, diretorio=pasta)
            self.assertEqual(removidos, 3)
            self.assertTrue(gitkeep.exists())
            restantes = sorted(p.name for p in pasta.glob("*.glb"))
            self.assertEqual(restantes, ["modelo_3.glb", "modelo_4.glb"])


if __name__ == "__main__":
    unittest.main()
