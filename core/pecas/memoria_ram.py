from pathlib import Path
import trimesh
from trimesh.visual.material import PBRMaterial

from core.csg_utils import cortar_caixa
from core.exportador import exportar_modelo
from core.materiais import obter_materiais


def construir_memoria_ram(
    rgb: bool = True,
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """Constrói a cena 3D PBR de um módulo de Memória RAM DDR4/DDR5."""
    cena = trimesh.Scene()
    mats = materiais or obter_materiais()

    largura, altura, espessura = 13.33, 3.12, 0.12

    pcb = trimesh.creation.box(extents=(largura, altura, espessura))
    pcb = cortar_caixa(
        pcb, (0.25, 0.45, espessura * 3), (0.45, -altura / 2 + 0.15, 0)
    )
    for lado in (-1, 1):
        pcb = cortar_caixa(
            pcb, (0.3, 0.35, espessura * 3), (lado * (largura / 2), 0.2, 0)
        )
    pcb.visual.material = mats["pcb_preto"]
    cena.add_geometry(pcb, node_name="pcb_ram")

    pinos = trimesh.creation.box(
        extents=(largura * 0.94, 0.25, espessura * 1.15)
    )
    pinos.apply_translation((0, -altura / 2 + 0.12, 0))
    pinos = cortar_caixa(
        pinos, (0.25, 0.45, espessura * 3), (0.45, -altura / 2 + 0.15, 0)
    )
    pinos.visual.material = mats["ouro"]
    cena.add_geometry(pinos, node_name="pinos_ram")

    for lado in (-1, 1):
        dissipador = trimesh.creation.box(
            extents=(largura * 0.98, altura * 0.78, 0.18)
        )
        dissipador.apply_translation((0, 0.25, lado * 0.15))
        dissipador.visual.material = mats["metal_escuro"]
        cena.add_geometry(dissipador, node_name=f"dissipador_{lado}")

    if rgb:
        barra = trimesh.creation.box(extents=(largura * 0.96, 0.35, 0.42))
        barra.apply_translation((0, altura / 2 + 0.12, 0))
        barra.visual.material = mats["rgb_ciano"]
        cena.add_geometry(barra, node_name="barra_rgb")

    return cena


def gerar_memoria_ram(
    nome_arquivo: str | Path = "memoria_ram.glb",
    rgb: bool = True,
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de Memória RAM DDR4/DDR5."""
    cena = construir_memoria_ram(rgb=rgb, materiais=materiais)
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
