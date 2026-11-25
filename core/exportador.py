"""Exportador multi-formato (GLB, GLTF embutido, STL em mm para impressão 3D e OBJ)."""

import base64
import json
from pathlib import Path
import trimesh

FORMATOS_SUPORTADOS = ("glb", "gltf", "stl", "obj")

ROTULOS_FORMATO = {
    "GLB (Web / PBR — Padrão)": "glb",
    "STL (Impressão 3D — escala mm)": "stl",
    "OBJ (Wavefront)": "obj",
    "GLTF (JSON autocontido)": "gltf",
}


def _unificar_para_malha(objeto: trimesh.Trimesh | trimesh.Scene) -> trimesh.Trimesh:
    """Converte Trimesh ou Scene em uma cópia única Trimesh para exportação STL."""
    if isinstance(objeto, trimesh.Trimesh):
        return objeto.copy()
    if isinstance(objeto, trimesh.Scene):
        unificada = objeto.to_geometry()
        if not isinstance(unificada, trimesh.Trimesh):
            raise ValueError("A cena não contém geometria triangular exportável.")
        return unificada.copy()
    raise TypeError(f"Tipo não suportado para exportação: {type(objeto).__name__}")


def _exportar_gltf_autocontido(
    objeto: trimesh.Trimesh | trimesh.Scene, destino: Path
) -> Path:
    """
    Exporta glTF 2.0 em arquivo único `.gltf` com buffers binários e imagens
    embutidos via Data URI base64 (evita arquivos `.bin` externos soltos).
    """
    dados = trimesh.exchange.gltf.export_gltf(objeto, include_normals=True)
    if "model.gltf" not in dados:
        raise RuntimeError("Falha ao serializar glTF 2.0.")

    doc = json.loads(dados["model.gltf"].decode("utf-8"))

    for buf in doc.get("buffers", []):
        uri = buf.get("uri")
        if uri and uri in dados:
            b64 = base64.b64encode(dados[uri]).decode("ascii")
            buf["uri"] = f"data:application/octet-stream;base64,{b64}"

    for img in doc.get("images", []):
        uri = img.get("uri")
        if uri and uri in dados:
            mime = img.get("mimeType") or (
                "image/png" if uri.lower().endswith(".png") else "image/jpeg"
            )
            b64 = base64.b64encode(dados[uri]).decode("ascii")
            img["uri"] = f"data:{mime};base64,{b64}"

    destino.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return destino


def exportar_modelo(
    objeto: trimesh.Trimesh | trimesh.Scene,
    caminho_saida: str | Path,
    formato: str = "glb",
    escala_stl_mm: bool = True,
) -> Path:
    """
    Exporta uma malha ou cena Trimesh no formato solicitado (`glb`, `gltf`, `stl`, `obj`).

    Para `stl` com `escala_stl_mm=True`, converte automaticamente de centímetros
    (unidade interna do mak3d) para milímetros (`x10`), padrão de fatiadores 3D.
    """
    fmt = formato.strip().lower().lstrip(".")
    if fmt not in FORMATOS_SUPORTADOS:
        raise ValueError(
            f"Formato não suportado: '{formato}'. Use um de: {FORMATOS_SUPORTADOS}"
        )

    destino = Path(caminho_saida)
    if destino.suffix.lower().lstrip(".") != fmt:
        destino = destino.with_suffix(f".{fmt}")
    destino.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "glb":
        objeto.export(str(destino), file_type="glb")
    elif fmt == "gltf":
        _exportar_gltf_autocontido(objeto, destino)
    elif fmt == "stl":
        malha = _unificar_para_malha(objeto)
        if escala_stl_mm:
            malha.apply_scale(10.0)
        malha.fix_normals()
        malha.export(str(destino), file_type="stl")
    elif fmt == "obj":
        conteudo_obj = objeto.export(file_type="obj")
        if isinstance(conteudo_obj, bytes):
            destino.write_bytes(conteudo_obj)
        else:
            destino.write_text(str(conteudo_obj), encoding="utf-8")

    return destino
