from pathlib import Path
import numpy as np
from PIL import Image
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

from core.exportador import exportar_modelo
from core.materiais import obter_materiais


def _criar_etiqueta_texturizada(
    imagem_etiqueta: str | Path, largura: float, altura: float
) -> trimesh.Trimesh:
    """Cria placa retangular fina com textura UV para etiqueta personalizada."""
    img = Image.open(imagem_etiqueta).convert("RGBA")
    esp = 0.03
    meia_l, meia_a = largura / 2.0, altura / 2.0
    verts = np.array(
        [
            [-meia_l, -meia_a, esp / 2],
            [meia_l, -meia_a, esp / 2],
            [meia_l, meia_a, esp / 2],
            [-meia_l, meia_a, esp / 2],
            [-meia_l, -meia_a, -esp / 2],
            [meia_l, -meia_a, -esp / 2],
            [meia_l, meia_a, -esp / 2],
            [-meia_l, meia_a, -esp / 2],
        ],
        dtype=np.float32,
    )
    faces = np.array(
        [
            [0, 1, 2],
            [0, 2, 3],
            [4, 6, 5],
            [4, 7, 6],
            [0, 4, 5],
            [0, 5, 1],
            [1, 5, 6],
            [1, 6, 2],
            [2, 6, 7],
            [2, 7, 3],
            [3, 7, 4],
            [3, 4, 0],
        ],
        dtype=np.int64,
    )
    uv = np.array(
        [
            [0.0, 0.0],
            [1.0, 0.0],
            [1.0, 1.0],
            [0.0, 1.0],
            [0.0, 0.0],
            [1.0, 0.0],
            [1.0, 1.0],
            [0.0, 1.0],
        ],
        dtype=np.float32,
    )
    placa = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    placa.fix_normals()
    placa.visual = TextureVisuals(
        uv=uv,
        material=PBRMaterial(
            baseColorTexture=img,
            metallicFactor=0.05,
            roughnessFactor=0.45,
        ),
    )
    return placa


def construir_hard_disk(
    formato: str = "3.5",
    materiais: dict[str, PBRMaterial] | None = None,
    imagem_etiqueta: str | Path | None = None,
) -> trimesh.Scene:
    """Constrói a cena 3D PBR de um Hard Disk 3.5" (Desktop) ou 2.5" (Notebook)."""
    if formato not in ("3.5", "2.5"):
        raise ValueError(f"Formato de HD inválido: '{formato}'. Use '3.5' ou '2.5'.")

    cena = trimesh.Scene()
    mats = materiais or obter_materiais()

    if formato == "3.5":
        largura, profundidade, altura = 10.16, 14.6, 2.61
    else:
        largura, profundidade, altura = 6.98, 10.0, 0.95

    escala_sata = 1.0 if formato == "3.5" else 0.72

    base = trimesh.creation.box(extents=(largura, profundidade, altura * 0.65))
    base.visual.material = mats["metal_escuro"]
    cena.add_geometry(base, node_name="chassi_base")

    pcb = trimesh.creation.box(
        extents=(largura * 0.85, profundidade * 0.55, 0.12)
    )
    pcb.apply_translation((0, -profundidade * 0.15, -altura * 0.34))
    pcb.visual.material = mats["pcb_verde"]
    cena.add_geometry(pcb, node_name="placa_pcb")

    sata_energia = trimesh.creation.box(
        extents=(2.2 * escala_sata, 0.8 * escala_sata, max(0.32, altura * 0.18))
    )
    sata_energia.apply_translation(
        (-largura * 0.22, -profundidade * 0.48, -altura * 0.15)
    )
    sata_energia.visual.material = mats["plastico_fosco"]
    cena.add_geometry(sata_energia, node_name="conector_sata_energia")

    sata_dados = trimesh.creation.box(
        extents=(1.4 * escala_sata, 0.8 * escala_sata, max(0.32, altura * 0.18))
    )
    sata_dados.apply_translation(
        (largura * 0.05, -profundidade * 0.48, -altura * 0.15)
    )
    sata_dados.visual.material = mats["plastico_fosco"]
    cena.add_geometry(sata_dados, node_name="conector_sata_dados")

    moldura = trimesh.creation.box(
        extents=(largura * 0.94, profundidade * 0.94, altura * 0.25)
    )
    moldura.apply_translation((0, 0, altura * 0.42))
    moldura.visual.material = mats["aluminio"]
    cena.add_geometry(moldura, node_name="moldura_superior")

    raio_disco = largura * 0.42
    disco = trimesh.creation.cylinder(radius=raio_disco, height=0.12, sections=96)
    disco.apply_translation((0, profundidade * 0.12, altura * 0.58))
    disco.visual.material = mats["espelho"]
    cena.add_geometry(disco, node_name="prato_magnetico")

    eixo = trimesh.creation.cylinder(
        radius=raio_disco * 0.22, height=0.22, sections=48
    )
    eixo.apply_translation((0, profundidade * 0.12, altura * 0.60))
    eixo.visual.material = mats["aluminio"]
    cena.add_geometry(eixo, node_name="eixo_central")

    pos_pivo = (-largura * 0.26, -profundidade * 0.26, altura * 0.58)
    pivo = trimesh.creation.cylinder(
        radius=largura * 0.11, height=0.26, sections=48
    )
    pivo.apply_translation(pos_pivo)
    pivo.visual.material = mats["aluminio"]
    cena.add_geometry(pivo, node_name="pivo_atuador")

    comprimento_braco = largura * 0.46
    braco = trimesh.creation.box(extents=(0.35, comprimento_braco, 0.08))
    rotacao = trimesh.transformations.rotation_matrix(np.radians(-35), (0, 0, 1))
    braco.apply_transform(rotacao)
    braco.apply_translation(
        (-largura * 0.12, -profundidade * 0.09, altura * 0.66)
    )
    braco.visual.material = mats["aluminio"]
    cena.add_geometry(braco, node_name="braco_leitura")

    ponta = trimesh.creation.box(extents=(0.18, 0.6, 0.06))
    ponta.apply_transform(rotacao)
    ponta.apply_translation(
        (-largura * 0.02, profundidade * 0.02, altura * 0.66)
    )
    ponta.visual.material = mats["ouro"]
    cena.add_geometry(ponta, node_name="cabecote_leitura")

    offsets_x = (-largura * 0.42, largura * 0.42)
    offsets_y = (-profundidade * 0.42, profundidade * 0.42)
    for i, x in enumerate(offsets_x):
        for j, y in enumerate(offsets_y):
            parafuso = trimesh.creation.cylinder(
                radius=0.22, height=0.08, sections=16
            )
            parafuso.apply_translation((x, y, altura * 0.55))
            parafuso.visual.material = mats["metal_escuro"]
            cena.add_geometry(parafuso, node_name=f"parafuso_{i}_{j}")

    if imagem_etiqueta:
        etiqueta = _criar_etiqueta_texturizada(
            imagem_etiqueta, largura * 0.68, profundidade * 0.28
        )
        etiqueta.apply_translation((0, -profundidade * 0.28, altura * 0.57))
        cena.add_geometry(etiqueta, node_name="etiqueta_hd")

    return cena


def gerar_hard_disk(
    nome_arquivo: str | Path = "hard_disk_hd.glb",
    formato: str = "3.5",
    materiais: dict[str, PBRMaterial] | None = None,
    imagem_etiqueta: str | Path | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de Hard Disk no formato desejado."""
    cena = construir_hard_disk(
        formato=formato, materiais=materiais, imagem_etiqueta=imagem_etiqueta
    )
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
