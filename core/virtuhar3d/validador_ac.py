"""Validador automático dos critérios de aceite AC-01 a AC-18 para assets VIRTUHAR3D."""

from dataclasses import dataclass, field
import hashlib
import io
import json
import math
from pathlib import Path
import struct
from typing import Any

import numpy as np
from PIL import Image
import trimesh

from core.virtuhar3d.exportador_glb import _desempacotar_glb
from core.virtuhar3d.manifesto import AssetSpec, ManifestoVirtuhar3D
from core.virtuhar3d.texturas import TERMOS_PROIBIDOS_AC15


@dataclass
class ResultadoCriterio:
    codigo: str
    aprovado: bool
    detalhe: str


@dataclass
class RelatorioAsset:
    id: str
    arquivo: str
    triangulos: int
    triangulos_max: int
    bytes_glb: int
    bytes_max: int
    textura_px: tuple[int, int]
    textura_max_px: int
    materiais: int
    materiais_max: int
    pontos_encontrados: list[str]
    caixa_m: tuple[float, float, float]
    min_y_m: float
    sha256: str
    criterios: list[ResultadoCriterio] = field(default_factory=list)

    @property
    def aprovado(self) -> bool:
        return all(c.aprovado for c in self.criterios)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "arquivo": self.arquivo,
            "aprovado": self.aprovado,
            "triangulos": self.triangulos,
            "triangulosMax": self.triangulos_max,
            "bytesGlb": self.bytes_glb,
            "bytesMax": self.bytes_max,
            "texturaPx": list(self.textura_px),
            "texturaMaxPx": self.textura_max_px,
            "materiais": self.materiais,
            "materiaisMax": self.materiais_max,
            "pontosEncontrados": self.pontos_encontrados,
            "caixaM": [round(v, 6) for v in self.caixa_m],
            "minYM": round(self.min_y_m, 6),
            "sha256": self.sha256,
            "criterios": [
                {"codigo": c.codigo, "aprovado": c.aprovado, "detalhe": c.detalhe}
                for c in self.criterios
            ],
        }


def _quat_para_matriz_3x3(quat_xyzw: list[float] | None) -> np.ndarray:
    if not quat_xyzw:
        return np.eye(3, dtype=np.float64)
    qx, qy, qz, qw = quat_xyzw
    mat4 = trimesh.transformations.quaternion_matrix([qw, qx, qy, qz])
    return mat4[:3, :3]


def _angulo_graus(v1: np.ndarray, v2: np.ndarray) -> float:
    n1 = float(np.linalg.norm(v1))
    n2 = float(np.linalg.norm(v2))
    if n1 < 1e-12 or n2 < 1e-12:
        return 180.0
    cos_a = float(np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0))
    return math.degrees(math.acos(cos_a))


def _contar_triangulos_gltf(doc: dict) -> int:
    accessors = doc.get("accessors", [])
    total = 0
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            mode = prim.get("mode", 4)
            if mode != 4:
                continue
            if "indices" in prim:
                total += int(accessors[prim["indices"]]["count"]) // 3
            elif "POSITION" in prim.get("attributes", {}):
                total += int(accessors[prim["attributes"]["POSITION"]]["count"]) // 3
    return total


def _ler_dimensoes_imagens_webp(doc: dict, bin_bytes: bytes) -> tuple[bool, tuple[int, int], str]:
    imagens = doc.get("images", [])
    if not imagens:
        return True, (0, 0), "Sem texturas embutidas."

    bvs = doc.get("bufferViews", [])
    max_w, max_h = 0, 0
    for idx, img_def in enumerate(imagens):
        mime = img_def.get("mimeType", "")
        if mime != "image/webp":
            return False, (max_w, max_h), f"Imagem #{idx} com mimeType '{mime}' (esperado image/webp)."
        bv_idx = img_def.get("bufferView")
        if bv_idx is None:
            return False, (max_w, max_h), f"Imagem #{idx} externa ou sem bufferView."
        bv = bvs[bv_idx]
        off = int(bv.get("byteOffset", 0))
        length = int(bv["byteLength"])
        raw = bin_bytes[off : off + length]
        with Image.open(io.BytesIO(raw)) as pil_img:
            if pil_img.format != "WEBP":
                return False, (max_w, max_h), f"Imagem #{idx} não é WebP válido ({pil_img.format})."
            w, h = pil_img.size
            max_w = max(max_w, w)
            max_h = max(max_h, h)

    return True, (max_w, max_h), f"{len(imagens)} textura(s) WebP ({max_w}x{max_h}px)."


def _extrair_bounds_gltf(doc: dict) -> tuple[np.ndarray, np.ndarray]:
    """Calcula AABB global pelos metadados `min`/`max` dos accessors POSITION aplicando `translation` de cada nó."""
    accessors = doc.get("accessors", [])
    meshes = doc.get("meshes", [])
    nodes = doc.get("nodes", [])
    mins: list[np.ndarray] = []
    maxs: list[np.ndarray] = []

    usados_em_nos = False
    for node in nodes:
        if "mesh" not in node:
            continue
        usados_em_nos = True
        mesh = meshes[int(node["mesh"])]
        t = np.asarray(node.get("translation", [0.0, 0.0, 0.0]), dtype=np.float64)
        for prim in mesh.get("primitives", []):
            pos_idx = prim.get("attributes", {}).get("POSITION")
            if pos_idx is None:
                continue
            acc = accessors[pos_idx]
            if "min" in acc and "max" in acc:
                mins.append(np.asarray(acc["min"], dtype=np.float64) + t)
                maxs.append(np.asarray(acc["max"], dtype=np.float64) + t)

    if not usados_em_nos:
        for mesh in meshes:
            for prim in mesh.get("primitives", []):
                pos_idx = prim.get("attributes", {}).get("POSITION")
                if pos_idx is None:
                    continue
                acc = accessors[pos_idx]
                if "min" in acc and "max" in acc:
                    mins.append(np.asarray(acc["min"], dtype=np.float64))
                    maxs.append(np.asarray(acc["max"], dtype=np.float64))

    if not mins:
        return np.zeros(3), np.zeros(3)
    return np.min(mins, axis=0), np.max(maxs, axis=0)


def validar_asset_glb(
    glb_path: str | Path,
    spec: AssetSpec,
    manifesto: ManifestoVirtuhar3D,
    textos_serigrafia: list[str] | None = None,
    exigir_meshopt: bool = False,
) -> RelatorioAsset:
    """Executa auditoria completa AC-01 e AC-04..AC-17 em um arquivo `.glb`."""
    arq = Path(glb_path)
    if not arq.is_file():
        raise FileNotFoundError(f"Arquivo GLB não encontrado: {arq}")

    raw_bytes = arq.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    criterios: list[ResultadoCriterio] = []

    # AC-01: Cabeçalho GLB v2 íntegro
    magic, version, declared = struct.unpack("<III", raw_bytes[:12])
    ac01_ok = magic == 0x46546C67 and version == 2 and declared == len(raw_bytes)
    criterios.append(
        ResultadoCriterio(
            "AC-01",
            ac01_ok,
            f"GLB v{version}, tamanho declarado={declared} B, real={len(raw_bytes)} B.",
        )
    )

    doc, bin_bytes = _desempacotar_glb(raw_bytes)

    # AC-04: Extensões permitidas, sem Draco, sem animações/câmeras/luzes
    ext_used = set(doc.get("extensionsUsed", []))
    ext_req = set(doc.get("extensionsRequired", []))
    permitidas = {"EXT_texture_webp", "EXT_meshopt_compression", "KHR_materials_unlit"}
    nao_permitidas = (ext_used | ext_req) - permitidas
    tem_draco = "KHR_draco_mesh_compression" in (ext_used | ext_req)
    tem_anim = bool(doc.get("animations"))
    tem_cam = bool(doc.get("cameras"))
    tem_luz = "KHR_lights_punctual" in (doc.get("extensions") or {})
    meshopt_ok = (not exigir_meshopt) or ("EXT_meshopt_compression" in ext_used)
    ac04_ok = (not nao_permitidas) and (not tem_draco) and (not tem_anim) and (not tem_cam) and (not tem_luz) and meshopt_ok
    criterios.append(
        ResultadoCriterio(
            "AC-04",
            ac04_ok,
            f"extensionsUsed={sorted(ext_used)}, meshopt_exigido={exigir_meshopt}, extras={sorted(nao_permitidas)}.",
        )
    )

    # AC-05: Orçamento de triângulos
    tris = _contar_triangulos_gltf(doc)
    ac05_ok = 0 < tris <= spec.triangulos_max
    criterios.append(
        ResultadoCriterio("AC-05", ac05_ok, f"{tris} triângulos (máx. {spec.triangulos_max}).")
    )

    # AC-06: Tamanho de arquivo
    tamanho_b = len(raw_bytes)
    ac06_ok = tamanho_b <= spec.tamanho_max_bytes
    criterios.append(
        ResultadoCriterio(
            "AC-06",
            ac06_ok,
            f"{tamanho_b / 1024:.1f} KiB (máx. {spec.tamanho_max_bytes / 1024:.0f} KiB).",
        )
    )

    # AC-07: Texturas em WebP dentro do limite de resolução
    webp_ok, (tw, th), msg_webp = _ler_dimensoes_imagens_webp(doc, bin_bytes)
    res_ok = max(tw, th) <= spec.textura_max_px
    criterios.append(
        ResultadoCriterio(
            "AC-07",
            webp_ok and res_ok,
            f"{msg_webp} Limite={spec.textura_max_px}px.",
        )
    )

    # AC-08: Materiais dentro do limite
    num_mats = len(doc.get("materials", []))
    ac08_ok = 1 <= num_mats <= spec.materiais_max
    criterios.append(
        ResultadoCriterio("AC-08", ac08_ok, f"{num_mats} material(is) (máx. {spec.materiais_max}).")
    )

    # AC-09 & AC-10: Nós `ponto_*`, hierarquia raiz e pose (posição <= 0,5 mm e eixos <= 1°)
    nodes = doc.get("nodes", [])
    scenes = doc.get("scenes", [])
    raiz_unica_ok = len(scenes) == 1 and len(scenes[0].get("nodes", [])) == 1
    raiz_idx = scenes[0]["nodes"][0] if raiz_unica_ok else -1
    raiz_node = nodes[raiz_idx] if raiz_idx >= 0 else {}
    raiz_nome_ok = raiz_node.get("name") == spec.id
    filhos_raiz = set(raiz_node.get("children", []))

    nos_ponto = {
        n["name"]: (idx, n)
        for idx, n in enumerate(nodes)
        if str(n.get("name", "")).startswith("ponto_")
    }
    esperados = {p.nome: p for p in spec.pontos}
    conjunto_exato = set(nos_ponto.keys()) == set(esperados.keys())
    todos_filhos_diretos = all(idx in filhos_raiz for idx, _ in nos_ponto.values())
    todos_empties = all("mesh" not in n for _, n in nos_ponto.values())
    ac09_ok = raiz_unica_ok and raiz_nome_ok and conjunto_exato and todos_filhos_diretos and todos_empties
    criterios.append(
        ResultadoCriterio(
            "AC-09",
            ac09_ok,
            f"Raiz='{raiz_node.get('name')}', pontos={sorted(nos_ponto.keys())} (esperados={sorted(esperados.keys())}).",
        )
    )

    erros_pose: list[str] = []
    for nome_p, p_spec in esperados.items():
        if nome_p not in nos_ponto:
            erros_pose.append(f"{nome_p} ausente")
            continue
        _, n = nos_ponto[nome_p]
        pos_real = np.asarray(n.get("translation", [0.0, 0.0, 0.0]), dtype=np.float64)
        pos_esp = np.asarray(p_spec.posicao_m, dtype=np.float64)
        erro_pos_m = float(np.linalg.norm(pos_real - pos_esp))
        if erro_pos_m > 0.0005:
            erros_pose.append(f"{nome_p}: erro pos={erro_pos_m * 1000:.2f} mm")

        rot = _quat_para_matriz_3x3(n.get("rotation"))
        eixo_y_real = rot[:, 1]
        eixo_z_real = rot[:, 2]
        ang_y = _angulo_graus(eixo_y_real, np.asarray(p_spec.eixo_y, dtype=np.float64))
        ang_z = _angulo_graus(eixo_z_real, np.asarray(p_spec.eixo_z, dtype=np.float64))
        if ang_y > 1.0 or ang_z > 1.0:
            erros_pose.append(f"{nome_p}: desvio Y={ang_y:.2f}°, Z={ang_z:.2f}°")
    criterios.append(
        ResultadoCriterio(
            "AC-10",
            len(erros_pose) == 0,
            "Todos os pontos dentro de <= 0,5 mm e <= 1°." if not erros_pose else "; ".join(erros_pose),
        )
    )

    # AC-11 & AC-12: Caixa envolvente em metros e origem/apoio (min.y >= -1 mm)
    bmin, bmax = _extrair_bounds_gltf(doc)
    ext = bmax - bmin
    cx = spec.caixa_esperada_m
    tol = cx.tolerancia
    erros_caixa = []
    for eixo_nome, medido, esperado in (("X", ext[0], cx.x), ("Y", ext[1], cx.y), ("Z", ext[2], cx.z)):
        desvio = abs(medido - esperado) / max(esperado, 1e-9)
        if desvio > tol:
            erros_caixa.append(
                f"{eixo_nome}={medido * 1000:.2f} mm vs {esperado * 1000:.2f} mm ({desvio * 100:.1f}%)"
            )
    criterios.append(
        ResultadoCriterio(
            "AC-11",
            len(erros_caixa) == 0,
            f"Caixa={ext[0] * 1000:.2f}×{ext[1] * 1000:.2f}×{ext[2] * 1000:.2f} mm (tol ±{tol * 100:.0f}%)."
            if not erros_caixa
            else "; ".join(erros_caixa),
        )
    )

    min_y = float(bmin[1])
    ac12_ok = min_y >= -0.001
    criterios.append(
        ResultadoCriterio("AC-12", ac12_ok, f"min.y = {min_y * 1000:.3f} mm (>= -1,0 mm).")
    )

    # AC-13: Escala (1,1,1) em todos os nós e valores finitos
    escalas_invalidas = []
    for idx, n in enumerate(nodes):
        if "scale" in n:
            sc = n["scale"]
            if any(not math.isfinite(float(v)) or abs(float(v) - 1.0) > 1e-5 for v in sc):
                escalas_invalidas.append(f"node[{idx}] '{n.get('name')}': scale={sc}")
        for campo_v in ("translation", "rotation"):
            if campo_v in n and any(not math.isfinite(float(v)) for v in n[campo_v]):
                escalas_invalidas.append(f"node[{idx}] '{n.get('name')}': {campo_v} não finito")
    criterios.append(
        ResultadoCriterio(
            "AC-13",
            len(escalas_invalidas) == 0,
            "Escala (1,1,1) e transformações finitas em todos os nós."
            if not escalas_invalidas
            else "; ".join(escalas_invalidas),
        )
    )

    # AC-14: Integridade de malha (quando não Meshopt, valida diretamente via trimesh;
    #        quando Meshopt, valida finitude nos accessors + pré-validação no bruto)
    if "EXT_meshopt_compression" not in ext_used:
        cena_check = trimesh.load(io.BytesIO(raw_bytes), file_type="glb", force="scene")
        geoms = list(cena_check.geometry.values())
        erros_geo: list[str] = []
        for gname, g in cena_check.geometry.items():
            if not np.all(np.isfinite(g.vertices)):
                erros_geo.append(f"{gname}: vértices NaN/Inf")
            areas = g.area_faces
            if int(np.sum(areas <= 1e-12)) > 0:
                erros_geo.append(f"{gname}: triângulos degenerados")
            if spec.solido and not g.is_watertight:
                erros_geo.append(f"{gname}: malha não watertight")
        ac14_ok = len(geoms) > 0 and len(erros_geo) == 0
        det14 = (
            f"{len(geoms)} malha(s) válidas, watertight={spec.solido}."
            if ac14_ok
            else "; ".join(erros_geo)
        )
    else:
        # Com Meshopt, verifica bounds finitos em todos os accessors POSITION
        finitos = bool(np.all(np.isfinite(bmin)) and np.all(np.isfinite(bmax)))
        ac14_ok = finitos and tris > 0
        det14 = f"Malha Meshopt com {tris} triângulos e bounds finitos."
    criterios.append(ResultadoCriterio("AC-14", ac14_ok, det14))

    # AC-15: Sem marcas registradas em textos de serigrafia das texturas e nomes de materiais
    # (IDs herdados do catálogo pecas.json são mantidos pela decisão D-15 sem afetar a serigrafia 3D)
    corpus_auditavel: list[str] = list(textos_serigrafia or [])
    corpus_auditavel.extend(str(m.get("name", "")) for m in doc.get("materials", []))
    texto_unificado = " ".join(corpus_auditavel).lower()
    achados = [t for t in TERMOS_PROIBIDOS_AC15 if t in texto_unificado]
    criterios.append(
        ResultadoCriterio(
            "AC-15",
            len(achados) == 0,
            "Nenhuma marca registrada encontrada." if not achados else f"Termos proibidos: {achados}",
        )
    )

    # AC-16: Nós animáveis declarados existem como nós nomeados
    nomes_todos = {str(n.get("name", "")) for n in nodes}
    faltando_anim = [n for n in spec.nos_animaveis if n not in nomes_todos]
    criterios.append(
        ResultadoCriterio(
            "AC-16",
            len(faltando_anim) == 0,
            "Todos os nós animáveis presentes."
            if not faltando_anim
            else f"Faltando: {faltando_anim}",
        )
    )

    # AC-17: Licença CC0 e campos obrigatórios de `pecasJson` (peças auxiliares sem pecasJson validam licença CC0)
    pj = spec.pecas_json
    lic = manifesto.licenca_padrao
    auxiliar = not bool(pj)
    campos_pj_ok = auxiliar or all(
        k in pj and pj[k] not in (None, "")
        for k in ("nome", "pontosDeEncaixe", "atributos", "textoAlternativo", "descricao")
    )
    lic_ok = lic.get("tipo") == "CC0" and bool(lic.get("autor")) and bool(lic.get("origem")) and bool(lic.get("url"))
    criterios.append(
        ResultadoCriterio(
            "AC-17",
            campos_pj_ok and lic_ok,
            f"Licença={lic.get('tipo')}, auxiliar={auxiliar}, pecasJson completo={campos_pj_ok}.",
        )
    )

    return RelatorioAsset(
        id=spec.id,
        arquivo=str(arq),
        triangulos=tris,
        triangulos_max=spec.triangulos_max,
        bytes_glb=tamanho_b,
        bytes_max=spec.tamanho_max_bytes,
        textura_px=(tw, th),
        textura_max_px=spec.textura_max_px,
        materiais=num_mats,
        materiais_max=spec.materiais_max,
        pontos_encontrados=sorted(nos_ponto.keys()),
        caixa_m=(float(ext[0]), float(ext[1]), float(ext[2])),
        min_y_m=min_y,
        sha256=sha256,
        criterios=criterios,
    )


def salvar_relatorios_validacao(
    relatorios: list[RelatorioAsset],
    manifesto: ManifestoVirtuhar3D,
    diretorio_saida: str | Path,
) -> tuple[Path, Path]:
    """Salva `relatorio-assets.json` e `relatorio-assets.md` (Apêndice 14.2)."""
    pasta = Path(diretorio_saida)
    pasta.mkdir(parents=True, exist_ok=True)

    aprovados = sum(1 for r in relatorios if r.aprovado)
    resumo = {
        "schemaVersion": manifesto.schema_version,
        "manifesto": manifesto.caminho_origem,
        "totalAssets": len(relatorios),
        "aprovados": aprovados,
        "reprovados": len(relatorios) - aprovados,
        "todosAprovados": aprovados == len(relatorios),
        "assets": [r.to_dict() for r in relatorios],
    }
    json_path = pasta / "relatorio-assets.json"
    json_path.write_text(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    linhas = [
        "# Relatório de Validação de Assets — VIRTUHAR3D",
        "",
        f"- **Manifesto:** `{manifesto.caminho_origem}`",
        f"- **Assets auditados:** `{len(relatorios)}` | **Aprovados:** `{aprovados}` | **Reprovados:** `{len(relatorios) - aprovados}`",
        "",
        "| ID | Triângulos | Tamanho | Textura WebP | Materiais | Caixa (mm) | Pontos | Status |",
        "| :--- | ---: | ---: | :---: | ---: | :---: | ---: | :---: |",
    ]
    for r in relatorios:
        cx_mm = f"{r.caixa_m[0] * 1000:.1f}×{r.caixa_m[1] * 1000:.1f}×{r.caixa_m[2] * 1000:.1f}"
        status = "APROVADO" if r.aprovado else "REPROVADO"
        linhas.append(
            f"| `{r.id}` | {r.triangulos:,} / {r.triangulos_max:,} | "
            f"{r.bytes_glb / 1024:.1f} KiB | {r.textura_px[0]}×{r.textura_px[1]}px | "
            f"{r.materiais}/{r.materiais_max} | {cx_mm} | {len(r.pontos_encontrados)} | **{status}** |"
        )

    linhas.append("")
    linhas.append("## Detalhamento por Critério de Aceite")
    linhas.append("")
    for r in relatorios:
        linhas.append(f"### `{r.id}` (`sha256: {r.sha256[:16]}...`)")
        linhas.append("")
        linhas.append("| Critério | Resultado | Detalhe |")
        linhas.append("| :---: | :---: | :--- |")
        for c in r.criterios:
            linhas.append(f"| {c.codigo} | {'OK' if c.aprovado else 'FALHA'} | {c.detalhe} |")
        linhas.append("")

    md_path = pasta / "relatorio-assets.md"
    md_path.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return json_path, md_path
