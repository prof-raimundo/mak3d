import os
import numpy as np
from PIL import Image
from shapely.geometry import Polygon
from skimage import measure
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial


# ==========================================
# 1. MATERIAIS PBR E MOTOR BOOLEANO (CSG)
# ==========================================
def obter_materiais():
    return {
        "pcb_preto": PBRMaterial(
            baseColorFactor=(0.05, 0.05, 0.07, 1.0),
            metallicFactor=0.1,
            roughnessFactor=0.4,
        ),
        "ouro": PBRMaterial(
            baseColorFactor=(0.88, 0.68, 0.20, 1.0),
            metallicFactor=0.95,
            roughnessFactor=0.2,
        ),
        "aluminio": PBRMaterial(
            baseColorFactor=(0.75, 0.78, 0.80, 1.0),
            metallicFactor=0.90,
            roughnessFactor=0.28,
        ),
        "metal_escuro": PBRMaterial(
            baseColorFactor=(0.14, 0.15, 0.17, 1.0),
            metallicFactor=0.85,
            roughnessFactor=0.42,
        ),
        "cobre": PBRMaterial(
            baseColorFactor=(0.85, 0.45, 0.28, 1.0),
            metallicFactor=0.95,
            roughnessFactor=0.22,
        ),
        "plastico": PBRMaterial(
            baseColorFactor=(0.08, 0.08, 0.09, 1.0),
            metallicFactor=0.0,
            roughnessFactor=0.65,
        ),
        "rgb": PBRMaterial(
            baseColorFactor=(0.1, 0.9, 1.0, 1.0),
            emissiveFactor=(0.1, 0.85, 1.0),
            roughnessFactor=0.2,
        ),
    }


def furar_malha(malha, raio, altura, pos):
    corte = trimesh.creation.cylinder(radius=raio, height=altura, sections=32)
    corte.apply_translation(pos)
    return malha.difference(corte, engine="manifold")


def cortar_caixa(malha, dims, pos):
    corte = trimesh.creation.box(extents=dims)
    corte.apply_translation(pos)
    return malha.difference(corte, engine="manifold")


# ==========================================
# 2. CONVERSOR DE IMAGEM (.JPG / .PNG) -> 3D
# ==========================================
def imagem_para_silhueta_3d(
    caminho_img, largura_cm=10.0, espessura_cm=0.3, limiar=128
):
    img = Image.open(caminho_img).convert("L")
    arr = np.array(img)
    contornos = measure.find_contours(arr < limiar, 0.5)
    if not contornos:
        raise ValueError("Nenhum contorno encontrado na imagem.")
    maior = max(contornos, key=len)
    h, w = arr.shape
    esc = largura_cm / w
    pts = np.column_stack(
        ((maior[:, 1] - w / 2) * esc, -(maior[:, 0] - h / 2) * esc)
    )
    poli = Polygon(pts).simplify(0.02, preserve_topology=True)
    return trimesh.creation.extrude_polygon(poli, height=espessura_cm)


def imagem_para_relevo_3d(
    caminho_img, largura_cm=10.0, profundidade=0.18, resolucao=120
):
    img_cor = Image.open(caminho_img).convert("RGBA")
    w_o, h_o = img_cor.size
    alt_cm = largura_cm * (h_o / w_o)
    res_y = max(10, int(resolucao * (h_o / w_o)))

    alturas = (
        np.array(
            img_cor.convert("L").resize((resolucao, res_y)), dtype=np.float32
        )
        / 255.0
    ) * profundidade
    gx, gy = np.meshgrid(
        np.linspace(-largura_cm / 2, largura_cm / 2, resolucao),
        np.linspace(alt_cm / 2, -alt_cm / 2, res_y),
    )
    verts = np.column_stack((gx.ravel(), gy.ravel(), alturas.ravel()))

    gu, gv = np.meshgrid(
        np.linspace(0.0, 1.0, resolucao), np.linspace(1.0, 0.0, res_y)
    )
    uv = np.column_stack((gu.ravel(), gv.ravel()))

    faces = []
    for r in range(res_y - 1):
        for c in range(resolucao - 1):
            i0 = r * resolucao + c
            faces.extend((
                (i0, i0 + resolucao, i0 + 1),
                (i0 + 1, i0 + resolucao, i0 + resolucao + 1),
            ))

    malha = trimesh.Trimesh(vertices=verts, faces=np.array(faces))
    malha.visual = TextureVisuals(
        uv=uv,
        material=PBRMaterial(
            baseColorTexture=img_cor, metallicFactor=0.2, roughnessFactor=0.5
        ),
    )
    return malha


# ==========================================
# 3. GERADORES DE PEÇAS DE HARDWARE
# ==========================================
def gerar_ssd_nvme(saida="saida_glb/ssd_nvme_2280.glb"):
    cena, m = trimesh.Scene(), obter_materiais()
    l, c, e = 2.2, 8.0, 0.08
    pcb = trimesh.creation.box(extents=(l, c, e))
    pcb = furar_malha(pcb, 0.18, e * 3, (0, c / 2, 0))
    pcb = cortar_caixa(pcb, (0.12, 0.45, e * 3), (l * 0.28, -c / 2 + 0.2, 0))
    pcb.visual.material = m["pcb_preto"]
    cena.add_geometry(pcb)

    pinos = trimesh.creation.box(extents=(l * 0.92, 0.4, e * 1.15))
    pinos.apply_translation((0, -c / 2 + 0.2, 0))
    pinos = cortar_caixa(
        pinos, (0.12, 0.5, e * 3), (l * 0.28, -c / 2 + 0.2, 0)
    )
    pinos.visual.material = m["ouro"]
    cena.add_geometry(pinos)

    for i, py in enumerate((-2.2, 0.2, 2.2)):
        chip = trimesh.creation.box(
            extents=(1.3 if i > 0 else 0.8, 1.6 if i > 0 else 0.8, 0.1)
        )
        chip.apply_translation((0, py, e))
        chip.visual.material = m["plastico"]
        cena.add_geometry(chip)

    cena.export(saida, file_type="glb")
    print(f"Gerado: {saida}")


def gerar_memoria_ram(saida="saida_glb/memoria_ram_rgb.glb"):
    cena, m = trimesh.Scene(), obter_materiais()
    l, a, e = 13.33, 3.12, 0.12
    pcb = trimesh.creation.box(extents=(l, a, e))
    pcb = cortar_caixa(pcb, (0.25, 0.45, e * 3), (0.45, -a / 2 + 0.15, 0))
    pcb.visual.material = m["pcb_preto"]
    cena.add_geometry(pcb)

    pinos = trimesh.creation.box(extents=(l * 0.94, 0.25, e * 1.15))
    pinos.apply_translation((0, -a / 2 + 0.12, 0))
    pinos = cortar_caixa(
        pinos, (0.25, 0.45, e * 3), (0.45, -a / 2 + 0.15, 0)
    )
    pinos.visual.material = m["ouro"]
    cena.add_geometry(pinos)

    for lado in (-1, 1):
        diss = trimesh.creation.box(extents=(l * 0.98, a * 0.78, 0.18))
        diss.apply_translation((0, 0.25, lado * 0.15))
        diss.visual.material = m["metal_escuro"]
        cena.add_geometry(diss)

    barra = trimesh.creation.box(extents=(l * 0.96, 0.35, 0.42))
    barra.apply_translation((0, a / 2 + 0.12, 0))
    barra.visual.material = m["rgb"]
    cena.add_geometry(barra)

    cena.export(saida, file_type="glb")
    print(f"Gerado: {saida}")


def gerar_gpu(saida="saida_glb/gpu_triple_fan.glb", num_fans=3):
    cena, m = trimesh.Scene(), obter_materiais()
    comp, alt, esp = 28.0, 12.5, 4.5
    shroud = trimesh.creation.box(extents=(comp, alt, esp * 0.45))
    espac = (comp - 4.0) / num_fans
    ini_x = -((num_fans - 1) * espac) / 2

    for i in range(num_fans):
        px = ini_x + i * espac
        shroud = furar_malha(shroud, 4.2, esp * 2, (px, 0, 0))
        rot = trimesh.creation.cylinder(radius=3.86, height=0.4, sections=48)
        rot.apply_translation((px, 0, -0.2))
        rot.visual.material = m["plastico"]
        cena.add_geometry(rot)

    shroud.visual.material = m["metal_escuro"]
    cena.add_geometry(shroud)

    diss = trimesh.creation.box(
        extents=(comp * 0.94, alt * 0.88, esp * 0.45)
    )
    diss.apply_translation((0, 0, -esp * 0.42))
    diss.visual.material = m["aluminio"]
    cena.add_geometry(diss)

    for oy in (-2.5, 2.5):
        tubo = trimesh.creation.cylinder(
            radius=0.32, height=comp * 0.96, sections=24
        )
        tubo.apply_transform(
            trimesh.transformations.rotation_matrix(1.5708, (0, 1, 0))
        )
        tubo.apply_translation((0, oy, -esp * 0.42))
        tubo.visual.material = m["cobre"]
        cena.add_geometry(tubo)

    pcb = trimesh.creation.box(extents=(comp * 0.96, alt * 0.92, 0.16))
    pcb.apply_translation((0, 0, -esp * 0.7))
    pcb.visual.material = m["pcb_preto"]
    cena.add_geometry(pcb)

    cena.export(saida, file_type="glb")
    print(f"Gerado: {saida}")


if __name__ == "__main__":
    os.makedirs("saida_glb", exist_ok=True)
    gerar_ssd_nvme()
    gerar_memoria_ram()
    gerar_gpu()
