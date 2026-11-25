"""Gerador paramétrico de Water Cooler AIO 240mm (bloco CPU, radiador e tubulação)."""

from pathlib import Path
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

from core.exportador import exportar_modelo
from core.materiais import obter_materiais


def construir_water_cooler(
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """
    Constrói um conjunto Water Cooler AIO 240mm centralizado no bloco da CPU
    (posição `(0, 0, 0)` no contato com o processador, radiador elevado em `+Y`).
    """
    cena = trimesh.Scene()
    mats = materiais or obter_materiais()

    # 1. Coldplate de cobre + corpo da bomba CPU
    coldplate = trimesh.creation.box(extents=(5.2, 5.2, 0.35))
    coldplate.apply_translation((0.0, 0.0, 0.18))
    coldplate.visual.material = mats["cobre"]
    cena.add_geometry(coldplate, node_name="coldplate_cpu")

    bomba = trimesh.creation.cylinder(radius=3.1, height=3.8, sections=48)
    bomba.apply_translation((0.0, 0.0, 2.2))
    bomba.visual.material = mats["metal_escuro"]
    cena.add_geometry(bomba, node_name="bloco_bomba_cpu")

    anel_rgb = trimesh.creation.cylinder(radius=2.55, height=0.22, sections=48)
    anel_rgb.apply_translation((0.0, 0.0, 4.18))
    anel_rgb.visual.material = mats["rgb_ciano"]
    cena.add_geometry(anel_rgb, node_name="anel_rgb_bomba")

    # 2. Radiador 240mm montado no topo (+Y = +12.5 cm acima da CPU)
    rad_y = 12.6
    rad_z = 2.6
    radiador = trimesh.creation.box(extents=(26.5, 2.7, 12.0))
    radiador.apply_translation((2.0, rad_y, rad_z))
    radiador.visual.material = mats["aluminio"]
    cena.add_geometry(radiador, node_name="radiador_240mm")

    # 2 ventoinhas de 120mm acopladas sob o radiador
    for idx, fx in enumerate((-4.2, 8.2)):
        aro = trimesh.creation.cylinder(radius=5.2, height=1.8, sections=48)
        aro.apply_transform(
            trimesh.transformations.rotation_matrix(np.radians(90), (1, 0, 0))
        )
        aro.apply_translation((fx, rad_y - 2.1, rad_z))
        aro.visual.material = mats["plastico_fosco"]
        cena.add_geometry(aro, node_name=f"fan_radiador_{idx}")

    # 3. Duas mangueiras de refrigeração conectando bomba ao radiador
    for idx, offset in enumerate((-0.9, 0.9)):
        p_ini = np.array([2.4, offset * 0.8, 2.4])
        p_fim = np.array([12.2, rad_y - 1.2, rad_z + offset])
        vetor = p_fim - p_ini
        comprimento = float(np.linalg.norm(vetor))
        centro = (p_ini + p_fim) / 2.0

        tubo = trimesh.creation.cylinder(radius=0.52, height=comprimento, sections=20)
        alinhamento = trimesh.geometry.align_vectors([0.0, 0.0, 1.0], vetor / comprimento)
        tubo.apply_transform(alinhamento)
        tubo.apply_translation(centro)
        tubo.visual.material = mats["plastico_fosco"]
        cena.add_geometry(tubo, node_name=f"mangueira_aio_{idx}")

    return cena


def gerar_water_cooler(
    nome_arquivo: str | Path = "water_cooler_240mm.glb",
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de Water Cooler AIO 240mm."""
    cena = construir_water_cooler(materiais=materiais)
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
