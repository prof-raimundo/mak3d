import numpy as np
from PIL import Image
from shapely.geometry import Polygon
from skimage import measure
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial


def furar_malha(malha_base, raio_furo, altura_furo, posicao_xyz):
    cilindro_corte = trimesh.creation.cylinder(
        radius=raio_furo, height=altura_furo, sections=32
    )
    cilindro_corte.apply_translation(posicao_xyz)
    return malha_base.difference(cilindro_corte, engine="manifold")


def cortar_caixa(malha_base, dimensoes_corte, posicao_xyz):
    caixa_corte = trimesh.creation.box(extents=dimensoes_corte)
    caixa_corte.apply_translation(posicao_xyz)
    return malha_base.difference(caixa_corte, engine="manifold")


def imagem_para_malha_3d(
    caminho_imagem, largura_cm=10.0, espessura_cm=0.3, limiar=128
):
    """Extruda a silhueta principal de uma imagem (.png/.jpg) em um sólido 3D."""
    img = Image.open(caminho_imagem).convert("L")
    arr = np.array(img)
    contornos = measure.find_contours(arr < limiar, 0.5)
    if not contornos:
        raise ValueError("Nenhum contorno detectado na imagem.")
    maior_contorno = max(contornos, key=len)
    h_px, w_px = arr.shape
    escala = largura_cm / w_px
    pontos_2d = np.column_stack((
        (maior_contorno[:, 1] - w_px / 2) * escala,
        -(maior_contorno[:, 0] - h_px / 2) * escala,
    ))
    poligono = Polygon(pontos_2d).simplify(0.02, preserve_topology=True)
    return trimesh.creation.extrude_polygon(poligono, height=espessura_cm)


def imagem_para_placa_relevo(
    caminho_imagem,
    largura_cm=10.0,
    profundidade_relevo=0.15,
    resolucao=120,
):
    """Cria uma placa 3D texturizada com a foto (.jpg/.png) e relevo físico baseado na imagem."""
    img_cor = Image.open(caminho_imagem).convert("RGBA")
    w_orig, h_orig = img_cor.size
    altura_cm = largura_cm * (h_orig / w_orig)

    # Redimensiona para malha de vértices limpa
    res_y = max(10, int(resolucao * (h_orig / w_orig)))
    img_gray = img_cor.convert("L").resize((resolucao, res_y))
    alturas = (np.array(img_gray, dtype=np.float32) / 255.0) * profundidade_relevo

    xs = np.linspace(-largura_cm / 2, largura_cm / 2, resolucao)
    ys = np.linspace(altura_cm / 2, -altura_cm / 2, res_y)
    grid_x, grid_y = np.meshgrid(xs, ys)

    vertices = np.column_stack(
        (grid_x.ravel(), grid_y.ravel(), alturas.ravel())
    )

    # Coordenadas UV para mapear a foto original exatamente sobre os vértices
    us = np.linspace(0.0, 1.0, resolucao)
    vs = np.linspace(1.0, 0.0, res_y)
    grid_u, grid_v = np.meshgrid(us, vs)
    uv = np.column_stack((grid_u.ravel(), grid_v.ravel()))

    faces = []
    for r in range(res_y - 1):
        for c in range(resolucao - 1):
            i0 = r * resolucao + c
            i1 = i0 + 1
            i2 = (r + 1) * resolucao + c
            i3 = i2 + 1
            faces.append((i0, i2, i1))
            faces.append((i1, i2, i3))

    malha = trimesh.Trimesh(vertices=vertices, faces=np.array(faces))
    material = PBRMaterial(
        baseColorTexture=img_cor, metallicFactor=0.2, roughnessFactor=0.5
    )
    malha.visual = TextureVisuals(uv=uv, material=material)
    return malha
