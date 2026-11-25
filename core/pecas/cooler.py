from core.csg_utils import furar_malha
from core.materiais import obter_materiais
import numpy as np
import trimesh


def gerar_cooler(nome_arquivo="cooler_120mm.glb", num_pas=9):
    cena = trimesh.Scene()
    mats = obter_materiais()

    lado, profundidade = 12.0, 2.5
    raio_interno = 5.4

    # 1. Moldura externa escavada no centro + 4 furos nos cantos
    moldura = trimesh.creation.box(extents=(lado, lado, profundidade))
    moldura = furar_malha(moldura, raio_interno, profundidade * 2, (0, 0, 0))

    offset_furo = lado / 2 - 0.75
    for x in (-offset_furo, offset_furo):
        for y in (-offset_furo, offset_furo):
            moldura = furar_malha(moldura, 0.22, profundidade * 2, (x, y, 0))

    moldura.visual.material = mats["plastico_fosco"]
    cena.add_geometry(moldura, node_name="moldura_cooler")

    # 2. Cubo central (Hub)
    hub = trimesh.creation.cylinder(
        radius=1.8, height=profundidade * 0.85, sections=48
    )
    hub.visual.material = mats["plastico_fosco"]
    cena.add_geometry(hub, node_name="hub_motor")

    # 3. Pás inclinadas radialmente
    for i in range(num_pas):
        angulo = (2 * np.pi / num_pas) * i
        pa = trimesh.creation.box(extents=(3.4, 1.4, 0.12))
        # Inclina a pá (pitch aerodinâmico) e rotaciona em torno do hub
        rot_pitch = trimesh.transformations.rotation_matrix(
            np.radians(32), (1, 0, 0)
        )
        rot_z = trimesh.transformations.rotation_matrix(angulo, (0, 0, 1))
        pa.apply_transform(rot_pitch)
        pa.apply_translation((3.4, 0, 0))
        pa.apply_transform(rot_z)
        pa.visual.material = mats["rgb_ciano"]
        cena.add_geometry(pa, node_name=f"pa_{i}")

    cena.export(nome_arquivo, file_type="glb")
    print(f"Cooler 120mm salvo em: {nome_arquivo}")
