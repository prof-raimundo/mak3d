"""Plugin de exemplo: Suporte Vertical Anti-Sag RGB para Placa de Vídeo (GPU)."""

import trimesh
from trimesh.visual.material import PBRMaterial

from core.csg_utils import furar_malha
from core.materiais import obter_materiais


def construir_suporte_gpu_rgb(
    altura_cm: float = 11.0,
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """Constrói um suporte telescópico anti-sag para GPU com anel emissivo RGB."""
    if altura_cm < 4.0 or altura_cm > 25.0:
        raise ValueError("altura_cm deve estar entre 4.0 e 25.0 cm.")

    cena = trimesh.Scene()
    mats = materiais or obter_materiais()
    alt = float(altura_cm)

    # Base circular magnética com rebaixo CSG
    base = trimesh.creation.cylinder(radius=2.2, height=0.8, sections=48)
    base = furar_malha(base, 0.45, 2.0, (0.0, 0.0, 0.0))
    base.apply_translation((0.0, 0.0, 0.4))
    base.visual.material = mats["metal_escuro"]
    cena.add_geometry(base, node_name="base_suporte")

    # Coluna principal de alumínio
    coluna = trimesh.creation.cylinder(radius=0.85, height=alt * 0.65, sections=36)
    coluna.apply_translation((0.0, 0.0, 0.8 + (alt * 0.65) / 2.0))
    coluna.visual.material = mats["aluminio"]
    cena.add_geometry(coluna, node_name="coluna_inferior")

    # Haste telescópica superior
    haste = trimesh.creation.cylinder(radius=0.62, height=alt * 0.45, sections=36)
    haste.apply_translation((0.0, 0.0, alt - (alt * 0.45) / 2.0))
    haste.visual.material = mats["metal_escuro"]
    cena.add_geometry(haste, node_name="haste_telescopica")

    # Anel RGB central
    anel = trimesh.creation.cylinder(radius=0.98, height=0.45, sections=36)
    anel.apply_translation((0.0, 0.0, alt * 0.62))
    anel.visual.material = mats["rgb_ciano"]
    cena.add_geometry(anel, node_name="anel_rgb_suporte")

    # Almofada emborrachada superior de apoio
    apoio = trimesh.creation.cylinder(radius=1.35, height=0.35, sections=36)
    apoio.apply_translation((0.0, 0.0, alt + 0.175))
    apoio.visual.material = mats["plastico_fosco"]
    cena.add_geometry(apoio, node_name="almofada_apoio")

    return cena


def registrar(registro) -> None:
    """Hook padrão chamado automaticamente pelo `core.plugins.RegistroPlugins`."""
    registro.registrar_peca(
        id="suporte_gpu_rgb",
        nome="Suporte Anti-Sag GPU RGB (Plugin)",
        descricao="Suporte telescópico metálico com anel RGB para sustentação de placas de vídeo.",
        parametros_padrao={"altura_cm": 11.0},
    )(construir_suporte_gpu_rgb)
