from pathlib import Path
import trimesh

from core.csg_utils import cortar_caixa, furar_malha
from core.materiais import obter_materiais


def gerar_ssd_nvme(nome_arquivo: str | Path = "ssd_nvme_2280.glb") -> str:
    """Gera um SSD NVMe M.2 2280 com furo de fixação e entalhe M-Key via CSG."""
    cena = trimesh.Scene()
    mats = obter_materiais()

    # Dimensões padrão M.2 2280 (2.2 cm x 8.0 cm x 0.08 cm)
    largura, comprimento, espessura = 2.2, 8.0, 0.08

    # 1. Placa PCB base com furo semicircular M2 e entalhe M-Key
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

    # 2. Contatos dourados M.2 alinhados com o corte M-Key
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

    # 3. Controladora e chips NAND Flash
    controladora = trimesh.creation.box(extents=(0.8, 0.8, 0.1))
    controladora.apply_translation((0, -comprimento * 0.28, espessura))
    controladora.visual.material = mats["metal_escuro"]
    cena.add_geometry(controladora, node_name="controladora")

    for i, pos_y in enumerate((0.2, 2.2)):
        nand = trimesh.creation.box(extents=(1.3, 1.6, 0.1))
        nand.apply_translation((0, pos_y, espessura))
        nand.visual.material = mats["chip_silicio"]
        cena.add_geometry(nand, node_name=f"chip_nand_{i}")

    saida = str(nome_arquivo)
    cena.export(saida, file_type="glb")
    return saida
