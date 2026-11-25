"""Gerador paramétrico de Gabinete PC (Mid-Tower ATX e Compacto mATX) com MountPoints."""

from pathlib import Path
import trimesh
from trimesh.visual.material import PBRMaterial

from core.csg_utils import cortar_caixa, furar_malha
from core.exportador import exportar_modelo
from core.materiais import obter_materiais
from core.mount_points import MountPoint

ESPECIFICACOES_GABINETE: dict[str, dict[str, float | int]] = {
    "Mid-Tower ATX": {
        "profundidade_x": 46.0,
        "altura_y": 47.0,
        "largura_z": 22.0,
        "max_fans_frontais": 3,
        "suporta_atx": 1,
    },
    "Compacto mATX": {
        "profundidade_x": 38.0,
        "altura_y": 40.0,
        "largura_z": 21.0,
        "max_fans_frontais": 2,
        "suporta_atx": 0,
    },
}


def obter_mount_points_gabinete(
    formato: str = "Mid-Tower ATX",
) -> dict[str, MountPoint]:
    """
    Retorna os pontos de ancoragem internos do gabinete (cm):
    - `placa_mae`: bandeja lateral (-Z)
    - `bay_psu`: compartimento inferior traseiro da fonte ATX
    - `bay_hdd_0`: baia inferior frontal para HD 3.5"/2.5"
    - `fan_rear`: exaustor traseiro 120mm
    - `fan_front_0..N`: ventoinhas frontais 120mm
    """
    if formato not in ESPECIFICACOES_GABINETE:
        raise ValueError(
            f"Formato de gabinete inválido: '{formato}'. "
            f"Opções: {list(ESPECIFICACOES_GABINETE)}"
        )

    spec = ESPECIFICACOES_GABINETE[formato]
    prof_x = float(spec["profundidade_x"])
    alt_y = float(spec["altura_y"])
    larg_z = float(spec["largura_z"])
    max_fans = int(spec["max_fans_frontais"])

    # Placa-mãe fica ancorada junto à traseira (-X) e topo (+Y), encostada na bandeja (-Z)
    mb_x = -prof_x / 2.0 + 13.5
    mb_y = alt_y / 2.0 - 17.5 if formato == "Mid-Tower ATX" else alt_y / 2.0 - 14.5
    mb_z = -larg_z / 2.0 + 2.6

    pontos: dict[str, MountPoint] = {
        "placa_mae": MountPoint(
            nome="placa_mae",
            categoria="motherboard",
            posicao=(mb_x, mb_y, mb_z),
            rotacao_deg=(0.0, 0.0, 0.0),
            vetor_explosao=(0.0, 0.0, 4.0),
        ),
        "bay_psu": MountPoint(
            nome="bay_psu",
            categoria="psu",
            posicao=(-prof_x / 2.0 + 8.6, -alt_y / 2.0 + 5.2, -0.5),
            rotacao_deg=(0.0, 0.0, 0.0),
            vetor_explosao=(-12.0, -4.0, 0.0),
        ),
        "bay_hdd_0": MountPoint(
            nome="bay_hdd_0",
            categoria="hdd",
            posicao=(prof_x / 2.0 - 9.5, -alt_y / 2.0 + 4.8, -1.0),
            rotacao_deg=(-90.0, 0.0, 0.0),
            vetor_explosao=(10.0, -4.0, 4.0),
        ),
        "fan_rear": MountPoint(
            nome="fan_rear",
            categoria="fan",
            posicao=(-prof_x / 2.0 + 2.0, alt_y / 2.0 - 9.5, 0.2),
            rotacao_deg=(0.0, 90.0, 0.0),
            vetor_explosao=(-10.0, 0.0, 0.0),
        ),
    }

    # Ventoinhas frontais empilhadas em Y na parede frontal (+X)
    espac_y = 12.6
    y_topo_fan = alt_y / 2.0 - 8.2
    for idx in range(max_fans):
        pontos[f"fan_front_{idx}"] = MountPoint(
            nome=f"fan_front_{idx}",
            categoria="fan",
            posicao=(prof_x / 2.0 - 2.3, y_topo_fan - idx * espac_y, 0.0),
            rotacao_deg=(0.0, 90.0, 0.0),
            vetor_explosao=(12.0, 0.0, 0.0),
        )

    return pontos


def construir_gabinete(
    formato: str = "Mid-Tower ATX",
    incluir_vidro_lateral: bool = True,
    fator_explosao_vidro: float = 0.0,
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """
    Constrói um Gabinete PC paramétrico com painéis estruturais, shroud de fonte,
    cortes CSG de ventilação e painel lateral em vidro temperado translúcido.
    """
    if formato not in ESPECIFICACOES_GABINETE:
        raise ValueError(
            f"Formato de gabinete inválido: '{formato}'. "
            f"Opções: {list(ESPECIFICACOES_GABINETE)}"
        )

    cena = trimesh.Scene()
    mats = materiais or obter_materiais()
    spec = ESPECIFICACOES_GABINETE[formato]
    prof_x = float(spec["profundidade_x"])
    alt_y = float(spec["altura_y"])
    larg_z = float(spec["largura_z"])
    t = 0.6  # espessura das chapas estruturais

    # 1. Base inferior + 4 pés emborrachados
    base = trimesh.creation.box(extents=(prof_x, t, larg_z))
    base.apply_translation((0.0, -alt_y / 2.0 + t / 2.0, 0.0))
    base.visual.material = mats["metal_escuro"]
    cena.add_geometry(base, node_name="painel_base")

    for ix, px in enumerate((-prof_x / 2.0 + 3.5, prof_x / 2.0 - 3.5)):
        for iz, pz in enumerate((-larg_z / 2.0 + 2.8, larg_z / 2.0 - 2.8)):
            pe = trimesh.creation.cylinder(radius=1.6, height=1.8, sections=24)
            pe.apply_transform(
                trimesh.transformations.rotation_matrix(1.5707963, (1, 0, 0))
            )
            pe.apply_translation((px, -alt_y / 2.0 - 0.9, pz))
            pe.visual.material = mats["plastico_fosco"]
            cena.add_geometry(pe, node_name=f"pe_{ix}_{iz}")

    # 2. Painel superior com abertura CSG de exaustão
    topo = trimesh.creation.box(extents=(prof_x, t, larg_z))
    topo = cortar_caixa(topo, (prof_x * 0.56, t * 3.0, 12.2), (0.0, 0.0, 1.0))
    topo.apply_translation((0.0, alt_y / 2.0 - t / 2.0, 0.0))
    topo.visual.material = mats["metal_escuro"]
    cena.add_geometry(topo, node_name="painel_topo")

    # 3. Painel lateral direito / bandeja da placa-mãe (-Z)
    bandeja = trimesh.creation.box(extents=(prof_x, alt_y - 2 * t, t))
    bandeja.apply_translation((0.0, 0.0, -larg_z / 2.0 + t / 2.0))
    bandeja.visual.material = mats["metal_escuro"]
    cena.add_geometry(bandeja, node_name="painel_bandeja_mb")

    # 4. Painel traseiro (-X) com abertura circular do cooler exaustor + recorte PSU
    traseira = trimesh.creation.box(extents=(t, alt_y - 2 * t, larg_z - 2 * t))
    corte_fan = trimesh.creation.cylinder(radius=5.4, height=t * 3.0, sections=36)
    corte_fan.apply_transform(
        trimesh.transformations.rotation_matrix(1.5707963, (0, 1, 0))
    )
    corte_fan.apply_translation((0.0, alt_y / 2.0 - 9.5, 0.2))
    traseira = traseira.difference(corte_fan, engine="manifold")
    traseira = cortar_caixa(
        traseira, (t * 3.0, 8.2, 14.4), (0.0, -alt_y / 2.0 + 5.2, -0.5)
    )
    traseira.apply_translation((-prof_x / 2.0 + t / 2.0, 0.0, 0.0))
    traseira.visual.material = mats["metal_escuro"]
    cena.add_geometry(traseira, node_name="painel_traseiro")

    # 5. Painel frontal (+X) com recorte mesh de fluxo de ar
    frontal = trimesh.creation.box(extents=(t * 1.4, alt_y - 2 * t, larg_z))
    frontal = cortar_caixa(
        frontal, (t * 4.0, alt_y * 0.76, 13.0), (0.0, 1.0, 0.0)
    )
    frontal.apply_translation((prof_x / 2.0 - t * 0.7, 0.0, 0.0))
    frontal.visual.material = mats["plastico_fosco"]
    cena.add_geometry(frontal, node_name="painel_frontal")

    # 6. Shroud divisório do compartimento inferior (PSU + HDD)
    shroud_y = -alt_y / 2.0 + 10.2
    shroud_tampo = trimesh.creation.box(extents=(prof_x - 6.0, t, larg_z - 2.0))
    shroud_tampo.apply_translation((-2.0, shroud_y, 0.0))
    shroud_tampo.visual.material = mats["metal_escuro"]
    cena.add_geometry(shroud_tampo, node_name="shroud_psu_topo")

    # 7. Painel lateral em vidro temperado translúcido (+Z)
    if incluir_vidro_lateral:
        desloc_z = float(fator_explosao_vidro) * 18.0
        vidro = trimesh.creation.box(extents=(prof_x - 2.0, alt_y - 2.4, 0.35))
        vidro.apply_translation((0.0, 0.0, larg_z / 2.0 - 0.25 + desloc_z))
        vidro.visual.material = mats["vidro_temperado"]
        cena.add_geometry(vidro, node_name="painel_vidro_temperado")

    return cena


def gerar_gabinete(
    nome_arquivo: str | Path = "gabinete_mid_tower.glb",
    formato: str = "Mid-Tower ATX",
    incluir_vidro_lateral: bool = True,
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de Gabinete PC."""
    cena = construir_gabinete(
        formato=formato,
        incluir_vidro_lateral=incluir_vidro_lateral,
        materiais=materiais,
    )
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
