"""Motor de Visão Computacional v2 (Imagem 2D -> Sólido 3D Watertight — Níveis 1 e 2)."""

from collections.abc import Callable
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union
from skimage import measure
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

from motor_depth_v2 import (
    estimar_mapa_profundidade,
    gerar_preview_profundidade,
    normalizar_mapa_profundidade,
)

_REMBG_SESSION = None


def _obter_sessao_rembg():
    """Carrega a sessão ONNX do rembg (u2net) sob demanda em singleton."""
    global _REMBG_SESSION
    if _REMBG_SESSION is None:
        from rembg import new_session

        _REMBG_SESSION = new_session("u2net")
    return _REMBG_SESSION


def preparar_imagem(
    caminho_img: str | Path | Image.Image, remover_fundo: bool = True
) -> Image.Image:
    """
    Abre uma imagem em modo RGBA e, opcionalmente, remove o fundo utilizando
    segmentação neural offline (`rembg` / `u2net`).
    """
    if isinstance(caminho_img, Image.Image):
        img = caminho_img.convert("RGBA")
    else:
        img = Image.open(caminho_img).convert("RGBA")

    if remover_fundo:
        from rembg import remove

        img = remove(img, session=_obter_sessao_rembg()).convert("RGBA")
    return img


def _construir_faces_grade_fechada(res_x: int, res_y: int) -> np.ndarray:
    """
    Constrói de forma vetorizada (NumPy) os índices de triângulos de um sólido
    fechado composto por face frontal (+Z), face traseira (-Z) e 4 paredes
    perimetrais, com orientação estritamente consistente e normais externas.
    """
    n_pts = res_x * res_y

    r = np.arange(res_y - 1, dtype=np.int64)[:, None]
    c = np.arange(res_x - 1, dtype=np.int64)[None, :]
    i0 = (r * res_x + c).ravel()
    i1 = i0 + 1
    i2 = i0 + res_x
    i3 = i2 + 1

    frente_1 = np.column_stack((i0, i2, i1))
    frente_2 = np.column_stack((i1, i2, i3))

    b0, b1, b2, b3 = i0 + n_pts, i1 + n_pts, i2 + n_pts, i3 + n_pts
    verso_1 = np.column_stack((b0, b1, b2))
    verso_2 = np.column_stack((b1, b3, b2))

    cols = np.arange(res_x - 1, dtype=np.int64)
    t0, t1 = cols, cols + 1
    topo_1 = np.column_stack((t0, t1, t0 + n_pts))
    topo_2 = np.column_stack((t1, t1 + n_pts, t0 + n_pts))

    bot0 = (res_y - 1) * res_x + cols
    bot1 = bot0 + 1
    base_1 = np.column_stack((bot0, bot0 + n_pts, bot1))
    base_2 = np.column_stack((bot1, bot0 + n_pts, bot1 + n_pts))

    rows = np.arange(res_y - 1, dtype=np.int64)
    l0 = rows * res_x
    l1 = l0 + res_x
    esq_1 = np.column_stack((l0, l0 + n_pts, l1))
    esq_2 = np.column_stack((l1, l0 + n_pts, l1 + n_pts))

    r0 = rows * res_x + (res_x - 1)
    r1 = r0 + res_x
    dir_1 = np.column_stack((r0, r1, r0 + n_pts))
    dir_2 = np.column_stack((r1, r1 + n_pts, r0 + n_pts))

    return np.vstack((
        frente_1,
        frente_2,
        verso_1,
        verso_2,
        topo_1,
        topo_2,
        base_1,
        base_2,
        esq_1,
        esq_2,
        dir_1,
        dir_2,
    ))


def _extrair_poligonos_mascara(
    mascara_binaria: np.ndarray, largura_cm: float, simplificacao: float = 0.02
) -> list[Polygon]:
    """
    Vetoriza uma máscara booleana (True = sólido) em polígonos Shapely válidos,
    preservando múltiplos contornos e furos internos (paridade par/ímpar).
    """
    h_orig, w_orig = mascara_binaria.shape
    padded = np.pad(
        mascara_binaria.astype(np.float32), pad_width=1, constant_values=0.0
    )
    contornos = measure.find_contours(padded, 0.5)
    if not contornos:
        raise ValueError("Nenhum contorno válido encontrado na imagem.")

    escala = largura_cm / float(w_orig)
    poligonos_brutos: list[Polygon] = []

    for contorno in contornos:
        if len(contorno) < 4:
            continue
        xs = (contorno[:, 1] - 1.0 - w_orig / 2.0) * escala
        ys = -(contorno[:, 0] - 1.0 - h_orig / 2.0) * escala
        poli = Polygon(np.column_stack((xs, ys)))
        if not poli.is_valid:
            poli = poli.buffer(0)
        if simplificacao > 0:
            poli = poli.simplify(simplificacao, preserve_topology=True)
            if not poli.is_valid:
                poli = poli.buffer(0)

        if poli.is_empty:
            continue
        if isinstance(poli, MultiPolygon):
            for sub in poli.geoms:
                if sub.area > 1e-4:
                    poligonos_brutos.append(sub)
        elif isinstance(poli, Polygon) and poli.area > 1e-4:
            poligonos_brutos.append(poli)

    if not poligonos_brutos:
        raise ValueError("Nenhum polígono com área válida foi extraído da imagem.")

    poligonos_brutos.sort(key=lambda p: p.area, reverse=True)
    geometria_composta = poligonos_brutos[0]
    for poli in poligonos_brutos[1:]:
        geometria_composta = geometria_composta.symmetric_difference(poli)

    if not geometria_composta.is_valid:
        geometria_composta = geometria_composta.buffer(0)
    geometria_composta = unary_union(geometria_composta)

    finais: list[Polygon] = []
    if isinstance(geometria_composta, Polygon) and geometria_composta.area > 1e-4:
        finais.append(geometria_composta)
    elif isinstance(geometria_composta, MultiPolygon):
        finais.extend(p for p in geometria_composta.geoms if p.area > 1e-4)

    if not finais:
        raise ValueError("A reconstrução topológica resultou em geometria vazia.")
    return finais


def imagem_para_silhueta_solida(
    caminho_img: str | Path | Image.Image,
    largura_cm: float = 10.0,
    espessura_cm: float = 0.3,
    remover_fundo: bool = True,
    limiar: int = 128,
    simplificacao: float = 0.02,
) -> trimesh.Trimesh:
    """
    Converte a silhueta de uma imagem em sólido 3D CAD fechado (*watertight*).
    Utiliza o canal alfa quando há transparência (ex.: PNG transparente ou pós-rembg),
    com fallback automático para luminância em imagens opacas.
    """
    if largura_cm <= 0 or espessura_cm <= 0:
        raise ValueError("largura_cm e espessura_cm devem ser positivos.")

    img_rgba = preparar_imagem(caminho_img, remover_fundo=remover_fundo)
    arr_rgba = np.array(img_rgba, dtype=np.uint8)
    alfa = arr_rgba[:, :, 3]

    if int(alfa.min()) < 250:
        mascara = alfa >= limiar
    else:
        cinza = np.array(img_rgba.convert("L"), dtype=np.uint8)
        mascara = cinza < limiar

    poligonos = _extrair_poligonos_mascara(
        mascara, largura_cm=largura_cm, simplificacao=simplificacao
    )

    malhas: list[trimesh.Trimesh] = []
    for poli in poligonos:
        extrudado = trimesh.creation.extrude_polygon(poli, height=espessura_cm)
        extrudado.apply_translation((0.0, 0.0, -espessura_cm / 2.0))
        extrudado.fix_normals()
        malhas.append(extrudado)

    malha_final = (
        malhas[0] if len(malhas) == 1 else trimesh.util.concatenate(malhas)
    )
    malha_final.fix_normals()
    malha_final.visual.material = PBRMaterial(
        baseColorFactor=(0.22, 0.24, 0.28, 1.0),
        metallicFactor=0.75,
        roughnessFactor=0.32,
    )
    return malha_final


def _calcular_mapa_relevo(
    img_cor: Image.Image,
    img_resized: Image.Image,
    alfa_resized: np.ndarray,
    usar_depth_ai: bool,
    backend_depth: str,
    gama_profundidade: float,
    inverter_relevo: bool,
    suavizacao_sigma: float,
    estimador_profundidade: Callable[[Image.Image], np.ndarray] | None = None,
) -> np.ndarray:
    """Calcula e suaviza o mapa de relevo `[0.0, 1.0]` (Depth AI ou Luminância)."""
    res_x, res_y = img_resized.size

    if usar_depth_ai:
        if estimador_profundidade is not None:
            mapa_full = np.asarray(estimador_profundidade(img_cor), dtype=np.float32)
            mapa_grade = np.asarray(
                Image.fromarray(mapa_full, mode="F").resize(
                    (res_x, res_y), Image.Resampling.BILINEAR
                ),
                dtype=np.float32,
            )
            mapa_z = normalizar_mapa_profundidade(
                mapa_grade,
                mascara_alfa=alfa_resized,
                gama=gama_profundidade,
                inverter=inverter_relevo,
            )
        else:
            alfa_full = (
                np.asarray(img_cor.getchannel("A"), dtype=np.float32) / 255.0
            )
            mapa_full = estimar_mapa_profundidade(
                img_cor,
                backend=backend_depth,
                mascara_alfa=alfa_full,
                gama=gama_profundidade,
                inverter=inverter_relevo,
            )
            mapa_z = np.asarray(
                Image.fromarray(mapa_full, mode="F").resize(
                    (res_x, res_y), Image.Resampling.BILINEAR
                ),
                dtype=np.float32,
            )
            mapa_z = np.clip(mapa_z, 0.0, 1.0) * alfa_resized
    else:
        lum = np.asarray(img_resized.convert("L"), dtype=np.float32) / 255.0
        mapa_z = normalizar_mapa_profundidade(
            lum,
            mascara_alfa=alfa_resized,
            percentis=(0.0, 100.0),
            gama=gama_profundidade,
            inverter=inverter_relevo,
        )

    if suavizacao_sigma > 0:
        mapa_z = gaussian_filter(mapa_z, sigma=float(suavizacao_sigma))
        mapa_z = np.clip(mapa_z, 0.0, 1.0)

    return mapa_z.astype(np.float32, copy=False)


def imagem_para_solido_relevo_com_preview(
    caminho_img: str | Path | Image.Image,
    largura_cm: float = 12.0,
    profundidade_relevo: float = 0.45,
    espessura_base: float = 0.25,
    resolucao: int = 150,
    suavizacao_sigma: float = 1.2,
    simetrico_3d: bool = False,
    remover_fundo: bool = True,
    usar_depth_ai: bool = False,
    backend_depth: str = "auto",
    gama_profundidade: float = 1.0,
    inverter_relevo: bool = False,
    estimador_profundidade: Callable[[Image.Image], np.ndarray] | None = None,
) -> tuple[trimesh.Trimesh, Image.Image]:
    """
    Gera um sólido 3D fechado (*watertight*) dupla-face com textura PBR mapeada
    via UV e retorna também a imagem RGB de preview do mapa de profundidade.
    """
    if largura_cm <= 0 or espessura_base <= 0:
        raise ValueError("largura_cm e espessura_base devem ser positivos.")
    if resolucao < 8:
        raise ValueError("resolucao deve ser pelo menos 8.")

    img_cor = preparar_imagem(caminho_img, remover_fundo=remover_fundo)
    w_o, h_o = img_cor.size
    alt_cm = largura_cm * (h_o / float(w_o))
    res_x = int(resolucao)
    res_y = max(8, int(round(res_x * (h_o / float(w_o)))))

    img_resized = img_cor.resize((res_x, res_y), Image.Resampling.LANCZOS)
    arr_rgba = np.asarray(img_resized, dtype=np.float32)
    alfa = arr_rgba[:, :, 3] / 255.0

    mapa_z = _calcular_mapa_relevo(
        img_cor=img_cor,
        img_resized=img_resized,
        alfa_resized=alfa,
        usar_depth_ai=usar_depth_ai,
        backend_depth=backend_depth,
        gama_profundidade=gama_profundidade,
        inverter_relevo=inverter_relevo,
        suavizacao_sigma=suavizacao_sigma,
        estimador_profundidade=estimador_profundidade,
    )

    preview_depth = gerar_preview_profundidade(mapa_z, mascara_alfa=alfa)

    meia_base = float(espessura_base) / 2.0
    z_frente = meia_base + (mapa_z * float(profundidade_relevo) * alfa)
    z_verso = -z_frente if simetrico_3d else np.full_like(z_frente, -meia_base)

    xs = np.linspace(-largura_cm / 2.0, largura_cm / 2.0, res_x, dtype=np.float32)
    ys = np.linspace(alt_cm / 2.0, -alt_cm / 2.0, res_y, dtype=np.float32)
    gx, gy = np.meshgrid(xs, ys)

    vertices = np.vstack((
        np.column_stack((gx.ravel(), gy.ravel(), z_frente.ravel())),
        np.column_stack((gx.ravel(), gy.ravel(), z_verso.ravel())),
    ))

    gu, gv = np.meshgrid(
        np.linspace(0.0, 1.0, res_x, dtype=np.float32),
        np.linspace(1.0, 0.0, res_y, dtype=np.float32),
    )
    uv_grid = np.column_stack((gu.ravel(), gv.ravel()))
    uv = np.vstack((uv_grid, uv_grid))

    faces = _construir_faces_grade_fechada(res_x, res_y)

    # process=False preserva correspondência exata 1:1 entre vértices e coordenadas UV
    malha = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    malha.fix_normals()
    malha.visual = TextureVisuals(
        uv=uv,
        material=PBRMaterial(
            baseColorTexture=img_resized,
            metallicFactor=0.25,
            roughnessFactor=0.45,
            alphaMode="MASK",
            alphaCutoff=0.5,
        ),
    )
    return malha, preview_depth


def imagem_para_solido_relevo(
    caminho_img: str | Path | Image.Image,
    largura_cm: float = 12.0,
    profundidade_relevo: float = 0.45,
    espessura_base: float = 0.25,
    resolucao: int = 150,
    suavizacao_sigma: float = 1.2,
    simetrico_3d: bool = False,
    remover_fundo: bool = True,
    usar_depth_ai: bool = False,
    backend_depth: str = "auto",
    gama_profundidade: float = 1.0,
    inverter_relevo: bool = False,
    estimador_profundidade: Callable[[Image.Image], np.ndarray] | None = None,
) -> trimesh.Trimesh:
    """
    Gera um sólido 3D fechado (*watertight*) dupla-face usando Depth Anything V2
    (`usar_depth_ai=True`) ou luminância (`usar_depth_ai=False`).
    """
    malha, _ = imagem_para_solido_relevo_com_preview(
        caminho_img=caminho_img,
        largura_cm=largura_cm,
        profundidade_relevo=profundidade_relevo,
        espessura_base=espessura_base,
        resolucao=resolucao,
        suavizacao_sigma=suavizacao_sigma,
        simetrico_3d=simetrico_3d,
        remover_fundo=remover_fundo,
        usar_depth_ai=usar_depth_ai,
        backend_depth=backend_depth,
        gama_profundidade=gama_profundidade,
        inverter_relevo=inverter_relevo,
        estimador_profundidade=estimador_profundidade,
    )
    return malha
