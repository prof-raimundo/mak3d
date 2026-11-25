from core.csg_utils import cortar_caixa, furar_malha
import trimesh
from trimesh.visual.material import PBRMaterial


def gerar_ssd_nvme(nome_arquivo="ssd_nvme_2280.glb"):
    cena = trimesh.Scene()

    # Dimensões padrão M.2 2280 (2.2 cm x 8.0 cm x 0.08 cm)
    largura, comprimento, espessura = 2.2, 8.0, 0.08

    mat_pcb = PBRMaterial(
        baseColorFactor=(0.05, 0.05, 0.07, 1.0),
        metallicFactor=0.1,
        roughnessFactor=0.4,
    )
    mat_ouro = PBRMaterial(
        baseColorFactor=(0.88, 0.68, 0.20, 1.0),
        metallicFactor=0.95,
        roughnessFactor=0.2,
    )
    mat_chip = PBRMaterial(
        baseColorFactor=(0.12, 0.12, 0.14, 1.0),
        metallicFactor=0.2,
        roughnessFactor=0.5,
    )

    # 1. Placa PCB base
    pcb = trimesh.creation.box(extents=(largura, comprimento, espessura))

    # 2. Furo semicircular real na traseira (parafuso M2)
    pcb = furar_malha(
        pcb,
        raio_furo=0.18,
        altura_furo=espessura * 3,
        posicao_xyz=(0, comprimento / 2, 0),
    )

    # 3. Entalhe real do conector M-Key na frente
    pcb = cortar_caixa(
        pcb,
        dimensoes_corte=(0.12, 0.45, espessura * 3),
        posicao_xyz=(largura * 0.28, -comprimento / 2 + 0.2, 0),
    )
    pcb.visual.material = mat_pcb
    cena.add_geometry(pcb, node_name="pcb_nvme")

    # 4. Contatos dourados M.2 (com o mesmo corte booleano para alinhamento perfeito)
    contatos = trimesh.creation.box(
        extents=(largura * 0.92, 0.4, espessura * 1.15)
    )
    contatos.apply_translation((0, -comprimento / 2 + 0.2, 0))
    contatos = cortar_caixa(
        contatos,
        dimensoes_corte=(0.12, 0.5, espessura * 3),
        posicao_xyz=(largura * 0.28, -comprimento / 2 + 0.2, 0),
    )
    contatos.visual.material = mat_ouro
    cena.add_geometry(contatos, node_name="pinos_m2")

    # 5. Controladora e Chips NAND Flash
    controladora = trimesh.creation.box(extents=(0.8, 0.8, 0.1))
    controladora.apply_translation((0, -comprimento * 0.28, espessura))
    controladora.visual.material = mat_chip
    cena.add_geometry(controladora, node_name="controladora")

    for i, pos_y in enumerate((0.2, 2.2)):
        nand = trimesh.creation.box(extents=(1.3, 1.6, 0.1))
        nand.apply_translation((0, pos_y, espessura))
        nand.visual.material = mat_chip
        cena.add_geometry(nand, node_name=f"chip_nand_{i}")

    cena.export(nome_arquivo, file_type="glb")
    print(f"SSD NVMe com cortes booleanos reais salvo em: {nome_arquivo}")
