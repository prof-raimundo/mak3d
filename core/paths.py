from datetime import datetime
from pathlib import Path
import re
import uuid

BASE_DIR = Path(__file__).resolve().parent.parent
SAIDA_DIR = BASE_DIR / "saida_glb"

_CARACTERES_INVALIDOS = re.compile(r"[^a-zA-Z0-9_-]+")


def sanitizar_prefixo(prefixo: str) -> str:
    """Remove caracteres inválidos para garantir nomes de arquivo portáveis."""
    limpo = _CARACTERES_INVALIDOS.sub("_", prefixo.strip()).strip("_")
    return limpo or "modelo"


def garantir_diretorio_saida(diretorio: Path | str | None = None) -> Path:
    """Garante a existência do diretório de saída e retorna seu Path absoluto."""
    alvo = Path(diretorio).resolve() if diretorio is not None else SAIDA_DIR
    alvo.mkdir(parents=True, exist_ok=True)
    return alvo


def gerar_caminho_saida(
    prefixo: str,
    extensao: str = "glb",
    diretorio: Path | str | None = None,
    unico: bool = True,
) -> Path:
    """
    Gera um caminho absoluto seguro dentro do diretório de saída.

    Quando `unico=True`, inclui timestamp e sufixo aleatório curto para evitar
    colisões entre requisições simultâneas no Gradio.
    """
    pasta = garantir_diretorio_saida(diretorio)
    base = sanitizar_prefixo(prefixo)
    ext = extensao.lstrip(".").lower() or "glb"

    if unico:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        token = uuid.uuid4().hex[:6]
        nome = f"{base}_{stamp}_{token}.{ext}"
    else:
        nome = f"{base}.{ext}"

    return pasta / nome


def limpar_saidas_antigas(
    max_arquivos: int = 50,
    diretorio: Path | str | None = None,
    extensoes: tuple[str, ...] = (".glb", ".gltf", ".stl", ".obj"),
) -> int:
    """
    Mantém apenas os `max_arquivos` modelos mais recentes no diretório de saída.
    Retorna a quantidade de arquivos removidos.
    """
    if max_arquivos < 0:
        raise ValueError("max_arquivos deve ser maior ou igual a zero.")

    pasta = garantir_diretorio_saida(diretorio)
    extensoes_norm = {e.lower() for e in extensoes}
    arquivos = [
        arq
        for arq in pasta.iterdir()
        if arq.is_file() and arq.suffix.lower() in extensoes_norm
    ]
    arquivos.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    removidos = 0
    for antigo in arquivos[max_arquivos:]:
        try:
            antigo.unlink()
            removidos += 1
        except OSError:
            continue
    return removidos
