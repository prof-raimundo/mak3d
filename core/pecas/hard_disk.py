from pathlib import Path
import numpy as np
import trimesh

from core.materiais import obter_materiais


def gerar_hard_disk(
    nome_arquivo: str | Path = "hard_disk_hd.glb", formato: str = "3.5"
) -> str:
    """
    Gera um Hard Disk detalhado com materiais PBR em formato 3.5" (Desktop)
    ou 2.5" (Notebook), incluindo PCB, conectores SATA, prato espelhado,
    eixo central, atuador, cabeçote magnético e parafusos de fixação.
    """
    if formato not in ("3.5", "2.5"):
        raise ValueError(f"Formato de HD inválido: '{formato}'. Use '3.5' ou '2.5'.")

    cena = trimesh.Scene()
    mats = obter_materiais()

    # Dimensões reais em cm (3.5" Desktop vs 2.5" Notebook)
    if formato == "3.5":
        largura, profundidade, altura = 10.16, 14.6, 2.61
    else:
        largura, profundidade, altura = 6.98, 10.0, 0.95

    escala_sata = 1.0 if formato == "3.5" else 0.72

    # 1. Chassi principal (base)
    base = trimesh.creation.box(extents=(largura, profundidade, altura * 0.65))
    base.visual.material = mats["metal_escuro"]
    cena.add_geometry(base, node_name="chassi_base")

    # 2. Placa lógica (PCB) na parte inferior
    pcb = trimesh.creation.box(
        extents=(largura * 0.85, profundidade * 0.55, 0.12)
    )
    pcb.apply_translation((0, -profundidade * 0.15, -altura * 0.34))
    pcb.visual.material = mats["pcb_verde"]
    cena.add_geometry(pcb, node_name="placa_pcb")

    # 3. Conectores SATA (energia e dados na traseira)
    sata_energia = trimesh.creation.box(
        extents=(2.2 * escala_sata, 0.8 * escala_sata, max(0.32, altura * 0.18))
    )
    sata_energia.apply_translation(
        (-largura * 0.22, -profundidade * 0.48, -altura * 0.15)
    )
    sata_energia.visual.material = mats["plastico_fosco"]
    cena.add_geometry(sata_energia, node_name="conector_sata_energia")

    sata_dados = trimesh.creation.box(
        extents=(1.4 * escala_sata, 0.8 * escala_sata, max(0.32, altura * 0.18))
    )
    sata_dados.apply_translation(
        (largura * 0.05, -profundidade * 0.48, -altura * 0.15)
    )
    sata_dados.visual.material = mats["plastico_fosco"]
    cena.add_geometry(sata_dados, node_name="conector_sata_dados")

    # 4. Compartimento superior aberto (moldura de alumínio)
    moldura = trimesh.creation.box(
        extents=(largura * 0.94, profundidade * 0.94, altura * 0.25)
    )
    moldura.apply_translation((0, 0, altura * 0.42))
    moldura.visual.material = mats["aluminio"]
    cena.add_geometry(moldura, node_name="moldura_superior")

    # 5. Prato magnético (disco espelhado)
    raio_disco = largura * 0.42
    disco = trimesh.creation.cylinder(radius=raio_disco, height=0.12, sections=96)
    disco.apply_translation((0, profundidade * 0.12, altura * 0.58))
    disco.visual.material = mats["espelho"]
    cena.add_geometry(disco, node_name="prato_magnetico")

    # 6. Eixo central (Spindle)
    eixo = trimesh.creation.cylinder(
        radius=raio_disco * 0.22, height=0.22, sections=48
    )
    eixo.apply_translation((0, profundidade * 0.12, altura * 0.60))
    eixo.visual.material = mats["aluminio"]
    cena.add_geometry(eixo, node_name="eixo_central")

    # 7. Conjunto atuador (pivô + braço + cabeçote dourado)
    pos_pivo = (-largura * 0.26, -profundidade * 0.26, altura * 0.58)
    pivo = trimesh.creation.cylinder(
        radius=largura * 0.11, height=0.26, sections=48
    )
    pivo.apply_translation(pos_pivo)
    pivo.visual.material = mats["aluminio"]
    cena.add_geometry(pivo, node_name="pivo_atuador")

    comprimento_braco = largura * 0.46
    braco = trimesh.creation.box(extents=(0.35, comprimento_braco, 0.08))
    rotacao = trimesh.transformations.rotation_matrix(np.radians(-35), (0, 0, 1))
    braco.apply_transform(rotacao)
    braco.apply_translation(
        (-largura * 0.12, -profundidade * 0.09, altura * 0.66)
    )
    braco.visual.material = mats["aluminio"]
    cena.add_geometry(braco, node_name="braco_leitura")

    ponta = trimesh.creation.box(extents=(0.18, 0.6, 0.06))
    ponta.apply_transform(rotacao)
    ponta.apply_translation(
        (-largura * 0.02, profundidade * 0.02, altura * 0.66)
    )
    ponta.visual.material = mats["ouro"]
    cena.add_geometry(ponta, node_name="cabecote_leitura")

    # 8. Parafusos nos quatro cantos
    offsets_x = (-largura * 0.42, largura * 0.42)
    offsets_y = (-profundidade * 0.42, profundidade * 0.42)
    for i, x in enumerate(offsets_x):
        for j, y in enumerate(offsets_y):
            parafuso = trimesh.creation.cylinder(
                radius=0.22, height=0.08, sections=16
            )
            parafuso.apply_translation((x, y, altura * 0.55))
            parafuso.visual.material = mats["metal_escuro"]
            cena.add_geometry(parafuso, node_name=f"parafuso_{i}_{j}")

    saida = str(nome_arquivo)
    cena.export(saida, file_type="glb")
    return saida
