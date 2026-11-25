"""Gerador paramétrico de Fonte de Alimentação ATX (PSU) modular."""

from pathlib import Path
import trimesh
from trimesh.visual.material import PBRMaterial

from core.csg_utils import furar_malha
from core.exportador import exportar_modelo
from core.materiais import obter_materiais


def construir_fonte_psu(
    comprimento_cm: float = 15.0,
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """
    Constrói uma Fonte ATX (PSU) com chassi escavado via CSG para ventoinha de 120mm,
    tomada AC traseira, chave liga/desliga e painel frontal modular.

    Orientação local:
    - X: comprimento (traseira AC em -X, conectores modulares em +X)
    - Y: altura padrão ATX (8.6 cm)
    - Z: largura padrão ATX (15.0 cm)
    """
    if comprimento_cm < 12.0 or comprimento_cm > 22.0:
        raise ValueError("comprimento_cm da fonte ATX deve estar entre 12 e 22 cm.")

    cena = trimesh.Scene()
    mats = materiais or obter_materiais()
    comp, alt, larg = float(comprimento_cm), 8.6, 15.0

    # 1. Carcaça principal com abertura circular superior (CSG) para a ventoinha
    chassi = trimesh.creation.box(extents=(comp, alt, larg))
    corte_fan = trimesh.creation.cylinder(radius=5.2, height=1.2, sections=48)
    corte_fan.apply_transform(
        trimesh.transformations.rotation_matrix(1.5707963, (1, 0, 0))
    )
    corte_fan.apply_translation((0.0, alt / 2.0 - 0.1, 0.0))
    chassi = chassi.difference(corte_fan, engine="manifold")
    chassi.visual.material = mats["metal_escuro"]
    cena.add_geometry(chassi, node_name="chassi_psu")

    # 2. Rotor da ventoinha interna
    rotor = trimesh.creation.cylinder(radius=4.9, height=0.5, sections=48)
    rotor.apply_transform(
        trimesh.transformations.rotation_matrix(1.5707963, (1, 0, 0))
    )
    rotor.apply_translation((0.0, alt / 2.0 - 0.55, 0.0))
    rotor.visual.material = mats["plastico_fosco"]
    cena.add_geometry(rotor, node_name="ventoinha_psu")

    # 3. Painel traseiro (-X): tomada C14 e chave liga/desliga
    tomada = trimesh.creation.box(extents=(0.45, 2.2, 3.0))
    tomada.apply_translation((-comp / 2.0 - 0.1, -1.2, -3.2))
    tomada.visual.material = mats["plastico_fosco"]
    cena.add_geometry(tomada, node_name="tomada_ac")

    chave = trimesh.creation.box(extents=(0.4, 1.5, 1.1))
    chave.apply_translation((-comp / 2.0 - 0.1, -1.2, 0.5))
    chave.visual.material = mats["rgb_ciano"]
    cena.add_geometry(chave, node_name="chave_energia")

    # 4. Banco de conectores modulares (+X)
    for row, py in enumerate((-2.0, 1.5)):
        for col, pz in enumerate((-4.2, -1.4, 1.4, 4.2)):
            conn = trimesh.creation.box(extents=(0.45, 1.4, 2.0))
            conn.apply_translation((comp / 2.0 + 0.1, py, pz))
            conn.visual.material = mats["plastico_fosco"]
            cena.add_geometry(conn, node_name=f"modular_{row}_{col}")

    # 5. Faixa decorativa lateral (+Z)
    placa_lateral = trimesh.creation.box(extents=(comp * 0.72, 2.6, 0.12))
    placa_lateral.apply_translation((0.0, 0.0, larg / 2.0 + 0.05))
    placa_lateral.visual.material = mats["aluminio"]
    cena.add_geometry(placa_lateral, node_name="badge_lateral_psu")

    return cena


def gerar_fonte_psu(
    nome_arquivo: str | Path = "fonte_atx_psu.glb",
    comprimento_cm: float = 15.0,
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de Fonte de Alimentação ATX."""
    cena = construir_fonte_psu(comprimento_cm=comprimento_cm, materiais=materiais)
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
