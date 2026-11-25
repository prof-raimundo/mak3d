from pathlib import Path
import trimesh
from trimesh.visual.material import PBRMaterial

from core.csg_utils import cortar_caixa, furar_malha
from core.exportador import exportar_modelo
from core.materiais import obter_materiais


def construir_ssd_nvme(
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """Constrói a cena 3D PBR de um SSD NVMe M.2 2280 com cortes booleanos CSG."""
    cena = trimesh.Scene()
    mats = materiais or obter_materiais()

    largura, comprimento, espessura = 2.2, 8.0, 0.08

    pcb = trimesh.creation.box(extents=(largura, comprimento, espessura))
    pcb = furar_malha(
        pcb,
        raio_furo=0.18,
        altura_furo=espessura * 3,
        posicao_xyz=(0, comprimento / 2, 0),
    )
    pcb = cortar_caixa(
        pcb,
        dimensoes_corte=(0.12, 0.45, espessura * 3),
        posicao_xyz=(largura * 0.28, -comprimento / 2 + 0.2, 0),
    )
    pcb.visual.material = mats["pcb_preto"]
    cena.add_geometry(pcb, node_name="pcb_nvme")

    contatos = trimesh.creation.box(
        extents=(largura * 0.92, 0.4, espessura * 1.15)
    )
    contatos.apply_translation((0, -comprimento / 2 + 0.2, 0))
    contatos = cortar_caixa(
        contatos,
        dimensoes_corte=(0.12, 0.5, espessura * 3),
        posicao_xyz=(largura * 0.28, -comprimento / 2 + 0.2, 0),
    )
    contatos.visual.material = mats["ouro"]
    cena.add_geometry(contatos, node_name="pinos_m2")

    controladora = trimesh.creation.box(extents=(0.8, 0.8, 0.1))
    controladora.apply_translation((0, -comprimento * 0.28, espessura))
    controladora.visual.material = mats["metal_escuro"]
    cena.add_geometry(controladora, node_name="controladora")

    for i, pos_y in enumerate((0.2, 2.2)):
        nand = trimesh.creation.box(extents=(1.3, 1.6, 0.1))
        nand.apply_translation((0, pos_y, espessura))
        nand.visual.material = mats["chip_silicio"]
        cena.add_geometry(nand, node_name=f"chip_nand_{i}")

    return cena


def gerar_ssd_nvme(
    nome_arquivo: str | Path = "ssd_nvme_2280.glb",
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de SSD NVMe M.2 2280."""
    cena = construir_ssd_nvme(materiais=materiais)
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
