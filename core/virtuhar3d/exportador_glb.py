"""Exportador normativo GLB glTF 2.0 para o perfil VIRTUHAR3D.

Garante:
- Unidade em metros (conversão centralizada se necessário), eixo Y para cima, frente +Z
- Uma única cena e um único nó raiz nomeado com o `id` da peça
- Escala (1, 1, 1) em todos os nós (geometria assada em metros)
- Nós vazios (empties) `ponto_*` como filhos diretos do nó raiz com TRS (`translation`/`rotation`)
- Texturas embutidas estritamente em `image/webp` com `EXT_texture_webp`
- Saída determinística (mesmo hash em execuções repetidas — AC-18)
"""

import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
import trimesh

from core.virtuhar3d.manifesto import AssetSpec, PontoEncaixeSpec
from core.virtuhar3d.texturas import codificar_webp


def _rotacao_quat_de_eixos(
    eixo_y: tuple[float, float, float], eixo_z: tuple[float, float, float]
) -> list[float]:
    """
    Constrói quaternion glTF `[x, y, z, w]` a partir dos vetores `+Y` (extração)
    e `+Z` (orientação) da seção 5.1, completando sistema destro com `+X = Y × Z`.
    """
    vy = np.asarray(eixo_y, dtype=np.float64)
    vy = vy / np.linalg.norm(vy)
    vz = np.asarray(eixo_z, dtype=np.float64)
    # Ortogonaliza Z contra Y caso haja pequena imprecisão
    vz = vz - np.dot(vz, vy) * vy
    vz = vz / np.linalg.norm(vz)
    vx = np.cross(vy, vz)
    vx = vx / np.linalg.norm(vx)

    mat4 = np.eye(4, dtype=np.float64)
    mat4[:3, 0] = vx
    mat4[:3, 1] = vy
    mat4[:3, 2] = vz

    # trimesh retorna [w, x, y, z]; glTF usa [x, y, z, w]
    qw, qx, qy, qz = trimesh.transformations.quaternion_from_matrix(mat4)
    quat = [round(float(qx), 6), round(float(qy), 6), round(float(qz), 6), round(float(qw), 6)]
    # Canonicaliza sinal para determinismo
    if quat[3] < 0:
        quat = [-v for v in quat]
    return [0.0 if abs(v) < 1e-6 else v for v in quat]


def _alinhar_4_bytes(dados: bytes, byte_pad: bytes) -> bytes:
    resto = len(dados) % 4
    if resto == 0:
        return dados
    return dados + (byte_pad * (4 - resto))


def _empacotar_glb(gltf_doc: dict, bin_bytes: bytes) -> bytes:
    """Empacota documento glTF JSON + buffer BIN em container binário GLB v2 determinístico."""
    json_raw = json.dumps(
        gltf_doc, separators=(",", ":"), sort_keys=True, ensure_ascii=False
    ).encode("utf-8")
    json_chunk = _alinhar_4_bytes(json_raw, b" ")
    bin_chunk = _alinhar_4_bytes(bin_bytes, b"\x00")

    total_len = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    json_hdr = struct.pack("<II", len(json_chunk), 0x4E4F534A)
    bin_hdr = struct.pack("<II", len(bin_chunk), 0x004E4942)
    return header + json_hdr + json_chunk + bin_hdr + bin_chunk


def _desempacotar_glb(glb_bytes: bytes) -> tuple[dict, bytes]:
    magic, version, declared = struct.unpack("<III", glb_bytes[:12])
    if magic != 0x46546C67 or version != 2:
        raise ValueError("GLB inválido.")
    offset = 12
    gltf_doc = None
    bin_bytes = b""
    while offset + 8 <= declared:
        clen, ctype = struct.unpack("<II", glb_bytes[offset : offset + 8])
        start = offset + 8
        end = start + clen
        if ctype == 0x4E4F534A:
            gltf_doc = json.loads(glb_bytes[start:end].decode("utf-8"))
        elif ctype == 0x004E4942:
            bin_bytes = glb_bytes[start:end]
        offset = end
    if gltf_doc is None:
        raise ValueError("Chunk JSON ausente no GLB.")
    return gltf_doc, bin_bytes


def exportar_glb_virtuhar3d(
    malha_ou_submalhas: trimesh.Trimesh | list[tuple[str, trimesh.Trimesh]],
    spec: AssetSpec,
    caminho_saida: str | Path,
    textura_atlas: Image.Image | None = None,
    material_nome: str | None = None,
    escala_entrada_para_metros: float = 1.0,
) -> Path:
    """
    Exporta um asset normativo glTF 2.0 (.glb) pronto para o VIRTUHAR3D:
    - Nó raiz único nomeado `spec.id`
    - Sub-malhas filhas com nomes em minúsculas (`_`) e escala (1,1,1) assada em metros
    - Nós vazios `ponto_*` filhos diretos do nó raiz com TRS exato
    - Textura embutida diretamente como `image/webp` (`EXT_texture_webp`)
    """
    itens: list[tuple[str, trimesh.Trimesh]]
    if isinstance(malha_ou_submalhas, trimesh.Trimesh):
        itens = [(spec.id.replace("-", "_"), malha_ou_submalhas.copy())]
    else:
        itens = [(nome, m.copy()) for nome, m in malha_ou_submalhas]

    cena = trimesh.Scene()
    for nome_no, malha in itens:
        if abs(escala_entrada_para_metros - 1.0) > 1e-9:
            malha.apply_scale(float(escala_entrada_para_metros))
        malha.fix_normals()
        cena.add_geometry(malha, node_name=nome_no, geom_name=nome_no)

    glb_bruto = cena.export(file_type="glb")
    doc, bin_raw = _desempacotar_glb(glb_bruto)
    bin_mut = bytearray(bin_raw)

    # 1. Cabeçalho determinístico sem timestamp
    doc["asset"] = {"generator": "mak3d-studio-virtuhar3d", "version": "2.0"}
    for chave_proibida in ("animations", "cameras"):
        doc.pop(chave_proibida, None)
    if "extensions" in doc and "KHR_lights_punctual" in doc["extensions"]:
        doc["extensions"].pop("KHR_lights_punctual", None)

    # 2. Renomear material único (AC-08 / seção 4.4) e embutir atlas WebP (AC-04 / AC-07)
    nome_mat = material_nome or f"{spec.tipo}_principal"
    materiais = doc.get("materials") or [{}]
    if len(materiais) > spec.materiais_max:
        # Unifica referências ao material 0 caso trimesh tenha duplicado
        for mesh in doc.get("meshes", []):
            for prim in mesh.get("primitives", []):
                prim["material"] = 0
        materiais = [materiais[0]]

    materiais[0]["name"] = nome_mat
    pbr = materiais[0].setdefault("pbrMetallicRoughness", {})
    pbr.setdefault("metallicFactor", 0.25)
    pbr.setdefault("roughnessFactor", 0.48)

    if textura_atlas is not None:
        webp_bytes = codificar_webp(textura_atlas, max_px=spec.textura_max_px)
        # Remove qualquer imagem PNG que o trimesh possa ter serializado antes
        doc["images"] = []
        doc["textures"] = []
        doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]

        # Alinha offset do novo bufferView em 4 bytes
        while len(bin_mut) % 4 != 0:
            bin_mut.append(0)
        offset_webp = len(bin_mut)
        bin_mut.extend(webp_bytes)

        buffer_views = doc.setdefault("bufferViews", [])
        bv_idx = len(buffer_views)
        buffer_views.append(
            {
                "buffer": 0,
                "byteLength": len(webp_bytes),
                "byteOffset": offset_webp,
            }
        )
        doc["images"].append(
            {
                "bufferView": bv_idx,
                "mimeType": "image/webp",
                "name": f"{nome_mat}_albedo",
            }
        )
        doc["textures"].append(
            {
                "extensions": {"EXT_texture_webp": {"source": 0}},
                "sampler": 0,
            }
        )
        pbr["baseColorTexture"] = {"index": 0}
        pbr["baseColorFactor"] = [1.0, 1.0, 1.0, 1.0]

        ext_used = set(doc.get("extensionsUsed", []))
        ext_used.add("EXT_texture_webp")
        doc["extensionsUsed"] = sorted(ext_used)
        ext_req = set(doc.get("extensionsRequired", []))
        ext_req.add("EXT_texture_webp")
        doc["extensionsRequired"] = sorted(ext_req)
        # Atualiza byteLength total do buffer 0
        doc["buffers"][0]["byteLength"] = len(bin_mut)

    doc["materials"] = materiais

    # 3. Reconstruir hierarquia limpa: nó 0 = raiz único com `spec.id`,
    #    filhos = nós de malha (sem escala) + empties `ponto_*`
    mesh_nodes_orig = [n for n in doc.get("nodes", []) if "mesh" in n]
    novos_nos: list[dict] = [{"children": [], "name": spec.id}]
    filhos_raiz: list[int] = []

    for idx_m, no_mesh in enumerate(mesh_nodes_orig):
        nome_filho = no_mesh.get("name") or f"malha_{idx_m}"
        no_limpo: dict = {"mesh": no_mesh["mesh"], "name": nome_filho}
        if "translation" in no_mesh:
            t = [round(float(v), 6) for v in no_mesh["translation"]]
            if any(abs(v) > 1e-6 for v in t):
                no_limpo["translation"] = t
        novos_nos.append(no_limpo)
        filhos_raiz.append(len(novos_nos) - 1)

    for ponto in spec.pontos:
        no_ponto = _construir_no_empty(ponto)
        novos_nos.append(no_ponto)
        filhos_raiz.append(len(novos_nos) - 1)

    novos_nos[0]["children"] = filhos_raiz
    doc["nodes"] = novos_nos
    doc["scene"] = 0
    doc["scenes"] = [{"name": spec.id, "nodes": [0]}]

    destino = Path(caminho_saida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(_empacotar_glb(doc, bytes(bin_mut)))
    return destino


def _construir_no_empty(ponto: PontoEncaixeSpec) -> dict:
    """Cria nó glTF vazio (empty) com translation e rotation (sem scale)."""
    tx, ty, tz = (round(float(v), 6) for v in ponto.posicao_m)
    tx = 0.0 if abs(tx) < 1e-6 else tx
    ty = 0.0 if abs(ty) < 1e-6 else ty
    tz = 0.0 if abs(tz) < 1e-6 else tz

    no: dict = {
        "name": ponto.nome,
        "translation": [tx, ty, tz],
    }
    quat = _rotacao_quat_de_eixos(ponto.eixo_y, ponto.eixo_z)
    if quat != [0.0, 0.0, 0.0, 1.0]:
        no["rotation"] = quat
    return no
