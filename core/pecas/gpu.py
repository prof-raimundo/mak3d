from pathlib import Path
import trimesh
from trimesh.visual.material import PBRMaterial

from core.csg_utils import cortar_caixa, furar_malha, imagem_para_malha_3d
from core.exportador import exportar_modelo
from core.materiais import obter_materiais


def construir_gpu(
    num_fans: int = 3,
    imagem_backplate: str | Path | None = None,
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """
    Constrói a cena 3D PBR de uma Placa de Vídeo (GPU Dual ou Triple Fan) com
    shroud escavado via CSG, dissipador, heatpipes, PCB, conector PCIe x16 e backplate.
    """
    if num_fans not in (2, 3):
        raise ValueError("num_fans deve ser 2 (Dual Fan) ou 3 (Triple Fan).")

    cena = trimesh.Scene()
    mats = materiais or obter_materiais()

    comprimento = 28.0 if num_fans == 3 else 21.0
    altura_gpu, espessura = 12.5, 4.5

    shroud = trimesh.creation.box(
        extents=(comprimento, altura_gpu, espessura * 0.45)
    )
    raio_fan = 4.2
    espacamento = (comprimento - 4.0) / num_fans
    inicio_x = -((num_fans - 1) * espacamento) / 2

    for i in range(num_fans):
        pos_x = inicio_x + i * espacamento
        shroud = furar_malha(shroud, raio_fan, espessura * 2, (pos_x, 0, 0))
        rotor = trimesh.creation.cylinder(
            radius=raio_fan * 0.92, height=0.4, sections=48
        )
        rotor.apply_translation((pos_x, 0, -0.2))
        rotor.visual.material = mats["plastico_fosco"]
        cena.add_geometry(rotor, node_name=f"fan_{i}")

    shroud.visual.material = mats["metal_escuro"]
    cena.add_geometry(shroud, node_name="carcaca_gpu")

    dissipador = trimesh.creation.box(
        extents=(comprimento * 0.94, altura_gpu * 0.88, espessura * 0.45)
    )
    dissipador.apply_translation((0, 0, -espessura * 0.42))
    dissipador.visual.material = mats["aluminio"]
    cena.add_geometry(dissipador, node_name="bloco_dissipador")

    for offset_y in (-2.5, 2.5):
        tubo = trimesh.creation.cylinder(
            radius=0.32, height=comprimento * 0.96, sections=24
        )
        rot_y = trimesh.transformations.rotation_matrix(1.5708, (0, 1, 0))
        tubo.apply_transform(rot_y)
        tubo.apply_translation((0, offset_y, -espessura * 0.42))
        tubo.visual.material = mats["cobre"]
        cena.add_geometry(tubo, node_name=f"heatpipe_{offset_y}")

    pcb = trimesh.creation.box(
        extents=(comprimento * 0.96, altura_gpu * 0.92, 0.16)
    )
    pcb.apply_translation((0, 0, -espessura * 0.7))
    pcb.visual.material = mats["pcb_preto"]
    cena.add_geometry(pcb, node_name="pcb_gpu")

    pcie = trimesh.creation.box(extents=(8.9, 0.8, 0.18))
    pcie.apply_translation(
        (-comprimento * 0.25, -altura_gpu * 0.48, -espessura * 0.7)
    )
    pcie = cortar_caixa(
        pcie,
        (0.2, 0.9, 0.5),
        (-comprimento * 0.25 - 3.1, -altura_gpu * 0.48, -espessura * 0.7),
    )
    pcie.visual.material = mats["ouro"]
    cena.add_geometry(pcie, node_name="conector_pcie")

    if imagem_backplate:
        backplate = imagem_para_malha_3d(
            imagem_backplate,
            largura_cm=comprimento * 0.96,
            espessura_cm=0.2,
            remover_fundo=False,
        )
    else:
        backplate = trimesh.creation.box(
            extents=(comprimento * 0.96, altura_gpu * 0.92, 0.2)
        )
    backplate.apply_translation((0, 0, -espessura * 0.85))
    backplate.visual.material = mats["aluminio"]
    cena.add_geometry(backplate, node_name="backplate_gpu")

    return cena


def gerar_gpu(
    nome_arquivo: str | Path = "placa_de_video.glb",
    num_fans: int = 3,
    imagem_backplate: str | Path | None = None,
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de Placa de Vídeo (GPU)."""
    cena = construir_gpu(
        num_fans=num_fans, imagem_backplate=imagem_backplate, materiais=materiais
    )
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
