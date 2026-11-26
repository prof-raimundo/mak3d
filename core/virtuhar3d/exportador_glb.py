"""Exportador normativo GLB glTF 2.0 para o perfil VIRTUHAR3D.

Garante:
- Unidade em metros, eixo Y para cima, frente +Z
- Uma única cena e um único nó raiz nomeado com o `id` da peça
- Escala (1, 1, 1) em todos os nós (geometria assada em metros)
- Nós de sub-malha nomeados (incluindo nós animáveis com pivô local `translation`, AC-16)
- Nós vazios (empties) `ponto_*` como filhos diretos do nó raiz com TRS (`translation`/`rotation`)
- Texturas embutidas estritamente em `image/webp` com `EXT_texture_webp` (1 ou mais materiais)
- Saída determinística (mesmo hash em execuções repetidas — AC-18)
"""

from dataclasses import dataclass
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
import trimesh

from core.virtuhar3d.manifesto import AssetSpec, PontoEncaixeSpec
from core.virtuhar3d.texturas import codificar_webp


@dataclass(frozen=True)
class SubMalhaExport:
    """Sub-malha nomeada com pivô local opcional (para nós animáveis como `ventoinha` e `interruptor`)."""

    nome: str
    malha: trimesh.Trimesh
    pivo_m: tuple[float, float, float] = (0.0, 0.0, 0.0)
    material_idx: int = 0


@dataclass(frozen=True)
class MaterialAtlasSpec:
    """Definição de um material PBR com textura WebP embutida."""

    nome: str
    textura: Image.Image | None = None
    metallic: float = 0.25
    roughness: float = 0.48
    base_color_factor: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)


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
    vz = vz - np.dot(vz, vy) * vy
    vz = vz / np.linalg.norm(vz)
    vx = np.cross(vy, vz)
    vx = vx / np.linalg.norm(vx)

    mat4 = np.eye(4, dtype=np.float64)
    mat4[:3, 0] = vx
    mat4[:3, 1] = vy
    mat4[:3, 2] = vz

    qw, qx, qy, qz = trimesh.transformations.quaternion_from_matrix(mat4)
    quat = [round(float(qx), 6), round(float(qy), 6), round(float(qz), 6), round(float(qw), 6)]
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
    malha_ou_submalhas: (
        trimesh.Trimesh | list[tuple[str, trimesh.Trimesh]] | list[SubMalhaExport]
    ),
    spec: AssetSpec,
    caminho_saida: str | Path,
    textura_atlas: Image.Image | None = None,
    material_nome: str | None = None,
    escala_entrada_para_metros: float = 1.0,
    materiais_specs: list[MaterialAtlasSpec] | None = None,
) -> Path:
    """
    Exporta um asset normativo glTF 2.0 (.glb) pronto para o VIRTUHAR3D:
    - Nó raiz único nomeado `spec.id`
    - Sub-malhas filhas com nomes exatos (ex.: `dissipador`, `ventoinha`, `interruptor`, `tela`)
      e pivô local opcional via `translation`
    - Nós vazios `ponto_*` filhos diretos do nó raiz com TRS exato
    - Texturas embutidas diretamente como `image/webp` (`EXT_texture_webp`)
    """
    submalhas: list[SubMalhaExport] = []
    if isinstance(malha_ou_submalhas, trimesh.Trimesh):
        submalhas = [SubMalhaExport(spec.id.replace("-", "_"), malha_ou_submalhas.copy())]
    else:
        for item in malha_ou_submalhas:
            if isinstance(item, SubMalhaExport):
                submalhas.append(
                    SubMalhaExport(
                        nome=item.nome,
                        malha=item.malha.copy(),
                        pivo_m=item.pivo_m,
                        material_idx=item.material_idx,
                    )
                )
            else:
                nome, m = item
                submalhas.append(SubMalhaExport(nome, m.copy()))

    cena = trimesh.Scene()
    for sm in submalhas:
        m = sm.malha
        if abs(escala_entrada_para_metros - 1.0) > 1e-9:
            m.apply_scale(float(escala_entrada_para_metros))
        m.fix_normals()
        cena.add_geometry(m, node_name=sm.nome, geom_name=sm.nome)

    glb_bruto = cena.export(file_type="glb")
    doc, bin_raw = _desempacotar_glb(glb_bruto)
    bin_mut = bytearray(bin_raw)

    # 1. Cabeçalho determinístico sem timestamp
    doc["asset"] = {"generator": "mak3d-studio-virtuhar3d", "version": "2.0"}
    for chave_proibida in ("animations", "cameras"):
        doc.pop(chave_proibida, None)
    if "extensions" in doc and "KHR_lights_punctual" in doc["extensions"]:
        doc["extensions"].pop("KHR_lights_punctual", None)

    # 2. Construir lista de materiais PBR + texturas WebP embutidas (AC-04 / AC-07 / AC-08)
    if materiais_specs is not None:
        lista_mats = list(materiais_specs)
    else:
        lista_mats = [
            MaterialAtlasSpec(
                nome=material_nome or f"{spec.tipo}_principal",
                textura=textura_atlas,
            )
        ]

    if len(lista_mats) > spec.materiais_max:
        raise ValueError(
            f"Asset '{spec.id}' declarou {len(lista_mats)} materiais > materiaisMax={spec.materiais_max}."
        )

    doc["images"] = []
    doc["textures"] = []
    doc["samplers"] = []
    novos_materiais: list[dict] = []
    usou_webp = False

    for mat_spec in lista_mats:
        pbr: dict = {
            "baseColorFactor": [float(v) for v in mat_spec.base_color_factor],
            "metallicFactor": round(float(mat_spec.metallic), 4),
            "roughnessFactor": round(float(mat_spec.roughness), 4),
        }
        if mat_spec.textura is not None:
            usou_webp = True
            if not doc["samplers"]:
                doc["samplers"] = [
                    {"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}
                ]
            webp_bytes = codificar_webp(mat_spec.textura, max_px=spec.textura_max_px)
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
            img_idx = len(doc["images"])
            doc["images"].append(
                {
                    "bufferView": bv_idx,
                    "mimeType": "image/webp",
                    "name": f"{mat_spec.nome}_albedo",
                }
            )
            tex_idx = len(doc["textures"])
            doc["textures"].append(
                {
                    "extensions": {"EXT_texture_webp": {"source": img_idx}},
                    "sampler": 0,
                }
            )
            pbr["baseColorTexture"] = {"index": tex_idx}

        novos_materiais.append(
            {
                "name": mat_spec.nome,
                "pbrMetallicRoughness": pbr,
            }
        )

    if not usou_webp:
        doc.pop("images", None)
        doc.pop("textures", None)
        doc.pop("samplers", None)
    else:
        ext_used = set(doc.get("extensionsUsed", []))
        ext_used.add("EXT_texture_webp")
        doc["extensionsUsed"] = sorted(ext_used)
        ext_req = set(doc.get("extensionsRequired", []))
        ext_req.add("EXT_texture_webp")
        doc["extensionsRequired"] = sorted(ext_req)
        doc["buffers"][0]["byteLength"] = len(bin_mut)

    doc["materials"] = novos_materiais

    # Mapeia material_idx e pivô por nome de sub-malha
    submalha_por_nome = {sm.nome: sm for sm in submalhas}
    meshes_doc = doc.get("meshes", [])
    mesh_nodes_orig = [n for n in doc.get("nodes", []) if "mesh" in n]

    # 3. Reconstruir hierarquia limpa: nó 0 = raiz único com `spec.id`,
    #    filhos = nós de malha (com pivô local opcional e sem escala) + empties `ponto_*`
    novos_nos: list[dict] = [{"children": [], "name": spec.id}]
    filhos_raiz: list[int] = []

    for idx_m, no_mesh in enumerate(mesh_nodes_orig):
        nome_filho = no_mesh.get("name") or f"malha_{idx_m}"
        sm_ref = submalha_por_nome.get(nome_filho)
        mesh_idx = int(no_mesh["mesh"])
        mat_idx = sm_ref.material_idx if sm_ref is not None else 0
        for prim in meshes_doc[mesh_idx].get("primitives", []):
            prim["material"] = mat_idx

        no_limpo: dict = {"mesh": mesh_idx, "name": nome_filho}
        if sm_ref is not None:
            px, py, pz = (round(float(v), 6) for v in sm_ref.pivo_m)
            if any(abs(v) > 1e-6 for v in (px, py, pz)):
                no_limpo["translation"] = [
                    0.0 if abs(px) < 1e-6 else px,
                    0.0 if abs(py) < 1e-6 else py,
                    0.0 if abs(pz) < 1e-6 else pz,
                ]
        elif "translation" in no_mesh:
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
