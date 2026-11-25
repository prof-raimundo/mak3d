import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial


def criar_material(cor_rgba, metalico=0.0, rugosidade=0.5):
    return PBRMaterial(
        baseColorFactor=cor_rgba,
        metallicFactor=metalico,
        roughnessFactor=rugosidade,
    )


def criar_hard_disk_detalhado(nome_arquivo="hard_disk_hd.glb", formato="3.5"):
    cena = trimesh.Scene()

    # Dimensões reais em cm (3.5" Desktop vs 2.5" Notebook)
    if formato == "3.5":
        largura, profundidade, altura = 10.16, 14.6, 2.61
    else:
        largura, profundidade, altura = 6.98, 10.0, 0.95

    # Definição de Materiais PBR
    mat_chassi = criar_material(
        (0.12, 0.13, 0.15, 1.0), metalico=0.85, rugosidade=0.45
    )
    mat_aluminio = criar_material(
        (0.75, 0.78, 0.80, 1.0), metalico=0.90, rugosidade=0.30
    )
    mat_espelho = criar_material(
        (0.92, 0.95, 0.98, 1.0), metalico=1.00, rugosidade=0.05
    )  # Prato
    mat_pcb = criar_material(
        (0.05, 0.35, 0.18, 1.0), metalico=0.10, rugosidade=0.40
    )  # Placa verde
    mat_plastico = criar_material(
        (0.08, 0.08, 0.08, 1.0), metalico=0.00, rugosidade=0.60
    )  # Conectores
    mat_ouro = criar_material(
        (0.85, 0.65, 0.20, 1.0), metalico=0.95, rugosidade=0.20
    )  # Pinos

    # 1. Chassi Principal (Base)
    base = trimesh.creation.box(extents=(largura, profundidade, altura * 0.65))
    base.visual.material = mat_chassi
    cena.add_geometry(base, node_name="chassi_base")

    # 2. Placa Lógica (PCB) na parte inferior
    pcb = trimesh.creation.box(
        extents=(largura * 0.85, profundidade * 0.55, 0.12)
    )
    pcb.apply_translation((0, -profundidade * 0.15, -altura * 0.34))
    pcb.visual.material = mat_pcb
    cena.add_geometry(pcb, node_name="placa_pcb")

    # 3. Conectores SATA (Dados e Energia na traseira)
    sata_energia = trimesh.creation.box(extents=(2.2, 0.8, 0.45))
    sata_energia.apply_translation(
        (-largura * 0.22, -profundidade * 0.48, -altura * 0.15)
    )
    sata_energia.visual.material = mat_plastico
    cena.add_geometry(sata_energia, node_name="conector_sata_energia")

    sata_dados = trimesh.creation.box(extents=(1.4, 0.8, 0.45))
    sata_dados.apply_translation(
        (largura * 0.05, -profundidade * 0.48, -altura * 0.15)
    )
    sata_dados.visual.material = mat_plastico
    cena.add_geometry(sata_dados, node_name="conector_sata_dados")

    # 4. Compartimento Superior Aberto (Moldura de Alumínio)
    moldura = trimesh.creation.box(
        extents=(largura * 0.94, profundidade * 0.94, altura * 0.25)
    )
    moldura.apply_translation((0, 0, altura * 0.42))
    moldura.visual.material = mat_aluminio
    cena.add_geometry(moldura, node_name="moldura_superior")

    # 5. Prato Magnético (Disco espelhado)
    raio_disco = largura * 0.42
    disco = trimesh.creation.cylinder(radius=raio_disco, height=0.12, sections=96)
    disco.apply_translation((0, profundidade * 0.12, altura * 0.58))
    disco.visual.material = mat_espelho
    cena.add_geometry(disco, node_name="prato_magnetico")

    # 6. Eixo Central (Spindle) e Anel de Fixação
    eixo = trimesh.creation.cylinder(
        radius=raio_disco * 0.22, height=0.22, sections=48
    )
    eixo.apply_translation((0, profundidade * 0.12, altura * 0.60))
    eixo.visual.material = mat_aluminio
    cena.add_geometry(eixo, node_name="eixo_central")

    # 7. Conjunto Atuador (Bobina + Pivô + Braço + Cabeçote)
    pos_pivo = (-largura * 0.26, -profundidade * 0.26, altura * 0.58)
    pivo = trimesh.creation.cylinder(
        radius=largura * 0.11, height=0.26, sections=48
    )
    pivo.apply_translation(pos_pivo)
    pivo.visual.material = mat_aluminio
    cena.add_geometry(pivo, node_name="pivo_atuador")

    # Braço de leitura afilado
    comprimento_braco = largura * 0.46
    braco = trimesh.creation.box(extents=(0.35, comprimento_braco, 0.08))
    rotacao = trimesh.transformations.rotation_matrix(np.radians(-35), (0, 0, 1))
    braco.apply_transform(rotacao)
    braco.apply_translation(
        (-largura * 0.12, -profundidade * 0.09, altura * 0.66)
    )
    braco.visual.material = mat_aluminio
    cena.add_geometry(braco, node_name="braco_leitura")

    # Ponta dourada (cabeçote magnético)
    ponta = trimesh.creation.box(extents=(0.18, 0.6, 0.06))
    ponta.apply_transform(rotacao)
    ponta.apply_translation(
        (-largura * 0.02, profundidade * 0.02, altura * 0.66)
    )
    ponta.visual.material = mat_ouro
    cena.add_geometry(ponta, node_name="cabecote_leitura")

    # 8. Parafusos nos cantos
    offsets_x = (-largura * 0.42, largura * 0.42)
    offsets_y = (-profundidade * 0.42, profundidade * 0.42)
    for i, x in enumerate(offsets_x):
        for j, y in enumerate(offsets_y):
            parafuso = trimesh.creation.cylinder(
                radius=0.22, height=0.08, sections=16
            )
            parafuso.apply_translation((x, y, altura * 0.55))
            parafuso.visual.material = mat_chassi
            cena.add_geometry(parafuso, node_name=f"parafuso_{i}_{j}")

    cena.export(nome_arquivo, file_type="glb")
    print(f"Modelo '{formato}' exportado com PBR para: {nome_arquivo}")


if __name__ == "__main__":
    criar_hard_disk_detalhado("hd_35_desktop.glb", formato="3.5")
    criar_hard_disk_detalhado("hd_25_notebook.glb", formato="2.5")
