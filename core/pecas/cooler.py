from pathlib import Path
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

from core.csg_utils import furar_malha
from core.exportador import exportar_modelo
from core.materiais import obter_materiais


def construir_cooler(
    num_pas: int = 9,
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """Constrói a cena 3D PBR de um Cooler 120mm com escavação CSG e pás inclinadas."""
    if num_pas < 3:
        raise ValueError("num_pas deve ser pelo menos 3.")

    cena = trimesh.Scene()
    mats = materiais or obter_materiais()

    lado, profundidade = 12.0, 2.5
    raio_interno = 5.4

    moldura = trimesh.creation.box(extents=(lado, lado, profundidade))
    moldura = furar_malha(moldura, raio_interno, profundidade * 2, (0, 0, 0))

    offset_furo = lado / 2 - 0.75
    for x in (-offset_furo, offset_furo):
        for y in (-offset_furo, offset_furo):
            moldura = furar_malha(moldura, 0.22, profundidade * 2, (x, y, 0))

    moldura.visual.material = mats["plastico_fosco"]
    cena.add_geometry(moldura, node_name="moldura_cooler")

    hub = trimesh.creation.cylinder(
        radius=1.8, height=profundidade * 0.85, sections=48
    )
    hub.visual.material = mats["plastico_fosco"]
    cena.add_geometry(hub, node_name="hub_motor")

    for i in range(num_pas):
        angulo = (2 * np.pi / num_pas) * i
        pa = trimesh.creation.box(extents=(3.4, 1.4, 0.12))
        rot_pitch = trimesh.transformations.rotation_matrix(
            np.radians(32), (1, 0, 0)
        )
        rot_z = trimesh.transformations.rotation_matrix(angulo, (0, 0, 1))
        pa.apply_transform(rot_pitch)
        pa.apply_translation((3.4, 0, 0))
        pa.apply_transform(rot_z)
        pa.visual.material = mats["rgb_ciano"]
        cena.add_geometry(pa, node_name=f"pa_{i}")

    return cena


def gerar_cooler(
    nome_arquivo: str | Path = "cooler_120mm.glb",
    num_pas: int = 9,
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de um Cooler 120mm."""
    cena = construir_cooler(num_pas=num_pas, materiais=materiais)
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
