"""Gerador paramétrico de Placa-Mãe ATX e Micro-ATX com MountPoints reais."""

from pathlib import Path
import trimesh
from trimesh.visual.material import PBRMaterial

from core.csg_utils import furar_malha
from core.exportador import exportar_modelo
from core.materiais import obter_materiais
from core.mount_points import MountPoint

DIMENSOES_PLACA_MAE: dict[str, tuple[float, float]] = {
    "ATX": (24.4, 30.5),
    "mATX": (24.4, 24.4),
}


def obter_mount_points_placa_mae(formato: str = "ATX") -> dict[str, MountPoint]:
    """
    Retorna os pontos de ancoragem locais (cm) da Placa-Mãe (plano XY, face frontal +Z):
    - `cpu_socket`: bloco CPU / Water Cooler
    - `slot_dimm_0..3`: 4 slots de Memória RAM DDR4/DDR5
    - `slot_m2_0`: slot primário SSD NVMe M.2 2280
    - `slot_pcie_0`: slot primário PCIe x16 para GPU
    """
    if formato not in DIMENSOES_PLACA_MAE:
        raise ValueError(
            f"Formato de placa-mãe inválido: '{formato}'. Use 'ATX' ou 'mATX'."
        )
    largura, altura = DIMENSOES_PLACA_MAE[formato]
    esp_pcb = 0.18
    z_frente = esp_pcb / 2.0

    # Posições relativas proporcionais ao topo da placa (mantêm compatibilidade ATX/mATX)
    topo_y = altura / 2.0
    cpu_y = topo_y - 7.8
    pcie_y = topo_y - 17.6
    m2_y = topo_y - 14.6

    # RAM local: length X (13.33), height Y (3.12, pins -Y), thick Z (0.12)
    # Rotação euler sxyz (90, 0, 90) mapeia: +X -> +Y, +Y -> +Z, +Z -> +X
    # GPU local: length X, height Y (PCIe -Y), thick Z (backplate -Z, fans +Z)
    # Rotação euler sxyz (90, 0, 0) mapeia: +X -> +X, -Y -> -Z (no slot), -Z -> +Y (backplate p/ cima)
    pontos: dict[str, MountPoint] = {
        "cpu_socket": MountPoint(
            nome="cpu_socket",
            categoria="cpu",
            posicao=(-1.6, cpu_y, z_frente + 0.35),
            rotacao_deg=(0.0, 0.0, 0.0),
            vetor_explosao=(0.0, 0.0, 8.0),
        ),
        "slot_m2_0": MountPoint(
            nome="slot_m2_0",
            categoria="m2",
            posicao=(-0.5, m2_y, z_frente + 0.35),
            rotacao_deg=(0.0, 0.0, -90.0),
            vetor_explosao=(0.0, 0.0, 7.0),
        ),
        "slot_pcie_0": MountPoint(
            nome="slot_pcie_0",
            categoria="pcie",
            posicao=(1.8, pcie_y, z_frente + 6.5),
            rotacao_deg=(90.0, 0.0, 0.0),
            vetor_explosao=(0.0, -2.5, 14.0),
        ),
    }

    # 4 slots DIMM à direita do soquete CPU
    for idx in range(4):
        pos_x = 5.4 + idx * 0.92
        pontos[f"slot_dimm_{idx}"] = MountPoint(
            nome=f"slot_dimm_{idx}",
            categoria="dimm",
            posicao=(pos_x, cpu_y, z_frente + 1.85),
            rotacao_deg=(90.0, 0.0, 90.0),
            vetor_explosao=(0.6 * (idx + 1), 0.0, 10.5),
        )

    return pontos


def construir_placa_mae(
    formato: str = "ATX",
    materiais: dict[str, PBRMaterial] | None = None,
) -> trimesh.Scene:
    """Constrói uma Placa-Mãe ATX ou mATX detalhada com furos CSG, VRM, slots DIMM/PCIe/M.2."""
    if formato not in DIMENSOES_PLACA_MAE:
        raise ValueError(
            f"Formato de placa-mãe inválido: '{formato}'. Use 'ATX' ou 'mATX'."
        )

    cena = trimesh.Scene()
    mats = materiais or obter_materiais()
    largura, altura = DIMENSOES_PLACA_MAE[formato]
    esp = 0.18
    topo_y = altura / 2.0

    # 1. PCB principal com 4 furos de fixação nos cantos (CSG)
    pcb = trimesh.creation.box(extents=(largura, altura, esp))
    for sx in (-largura / 2 + 0.9, largura / 2 - 0.9):
        for sy in (-altura / 2 + 0.9, altura / 2 - 0.9):
            pcb = furar_malha(pcb, 0.22, esp * 3, (sx, sy, 0.0))
    pcb.visual.material = mats["pcb_preto"]
    cena.add_geometry(pcb, node_name="pcb_placa_mae")

    # 2. Painel traseiro I/O + cobertura metálica
    io_block = trimesh.creation.box(extents=(3.2, 13.8, 3.8))
    io_block.apply_translation((-largura / 2 + 1.7, topo_y - 7.5, esp / 2 + 1.9))
    io_block.visual.material = mats["metal_escuro"]
    cena.add_geometry(io_block, node_name="bloco_io_traseiro")

    # 3. Dissipadores VRM (lateral e superior ao soquete CPU)
    vrm_esq = trimesh.creation.box(extents=(1.8, 8.8, 2.2))
    vrm_esq.apply_translation((-6.8, topo_y - 7.8, esp / 2 + 1.1))
    vrm_esq.visual.material = mats["aluminio"]
    cena.add_geometry(vrm_esq, node_name="dissipador_vrm_esq")

    vrm_topo = trimesh.creation.box(extents=(8.2, 1.8, 2.0))
    vrm_topo.apply_translation((-1.6, topo_y - 2.1, esp / 2 + 1.0))
    vrm_topo.visual.material = mats["aluminio"]
    cena.add_geometry(vrm_topo, node_name="dissipador_vrm_topo")

    # 4. Soquete CPU (moldura metálica + base de pinos)
    cpu_y = topo_y - 7.8
    soquete_base = trimesh.creation.box(extents=(4.6, 4.6, 0.35))
    soquete_base.apply_translation((-1.6, cpu_y, esp / 2 + 0.18))
    soquete_base.visual.material = mats["ouro"]
    cena.add_geometry(soquete_base, node_name="soquete_cpu_pinos")

    moldura_cpu = trimesh.creation.box(extents=(5.4, 5.4, 0.45))
    moldura_cpu = furar_malha(moldura_cpu, 1.8, 1.2, (0.0, 0.0, 0.0))
    moldura_cpu.apply_translation((-1.6, cpu_y, esp / 2 + 0.25))
    moldura_cpu.visual.material = mats["aluminio"]
    cena.add_geometry(moldura_cpu, node_name="soquete_cpu_retencao")

    # 5. 4 Slots DIMM DDR4/DDR5
    for idx in range(4):
        pos_x = 5.4 + idx * 0.92
        slot_dimm = trimesh.creation.box(extents=(0.45, 13.6, 0.72))
        slot_dimm.apply_translation((pos_x, cpu_y, esp / 2 + 0.36))
        slot_dimm.visual.material = mats["plastico_fosco"]
        cena.add_geometry(slot_dimm, node_name=f"slot_dimm_{idx}")

    # 6. Conector de alimentação ATX 24 pinos
    atx_24 = trimesh.creation.box(extents=(1.1, 5.2, 1.2))
    atx_24.apply_translation((largura / 2 - 1.0, cpu_y - 1.0, esp / 2 + 0.6))
    atx_24.visual.material = mats["plastico_fosco"]
    cena.add_geometry(atx_24, node_name="conector_atx_24p")

    # 7. Slot M.2 NVMe (conector + espaçador)
    m2_y = topo_y - 14.6
    m2_conn = trimesh.creation.box(extents=(0.6, 2.3, 0.48))
    m2_conn.apply_translation((3.6, m2_y, esp / 2 + 0.24))
    m2_conn.visual.material = mats["plastico_fosco"]
    cena.add_geometry(m2_conn, node_name="conector_m2_0")

    # 8. Slots PCIe x16 (primário reforçado + secundário)
    pcie_offsets = [topo_y - 17.6, topo_y - 22.8] if formato == "ATX" else [topo_y - 17.6, topo_y - 21.8]
    for idx, py in enumerate(pcie_offsets):
        slot_pcie = trimesh.creation.box(extents=(9.4, 0.85, 0.85))
        slot_pcie.apply_translation((-3.8, py, esp / 2 + 0.42))
        slot_pcie.visual.material = mats["aluminio"] if idx == 0 else mats["plastico_fosco"]
        cena.add_geometry(slot_pcie, node_name=f"slot_pcie_{idx}")

    # 9. Dissipador do Chipset (canto inferior direito)
    chipset = trimesh.creation.box(extents=(5.6, 5.2, 0.95))
    chipset.apply_translation((largura / 2 - 4.4, -altura / 2 + 4.4, esp / 2 + 0.48))
    chipset.visual.material = mats["metal_escuro"]
    cena.add_geometry(chipset, node_name="dissipador_chipset")

    faixa_rgb = trimesh.creation.box(extents=(5.2, 0.35, 0.16))
    faixa_rgb.apply_translation((largura / 2 - 4.4, -altura / 2 + 4.4, esp / 2 + 1.0))
    faixa_rgb.visual.material = mats["rgb_ciano"]
    cena.add_geometry(faixa_rgb, node_name="led_chipset")

    return cena


def gerar_placa_mae(
    nome_arquivo: str | Path = "placa_mae_atx.glb",
    formato: str = "ATX",
    materiais: dict[str, PBRMaterial] | None = None,
    formato_arquivo: str = "glb",
) -> str:
    """Gera e exporta o modelo 3D de Placa-Mãe ATX ou mATX."""
    cena = construir_placa_mae(formato=formato, materiais=materiais)
    destino = exportar_modelo(cena, nome_arquivo, formato=formato_arquivo)
    return str(destino)
