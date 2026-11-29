"""Geradores geométricos normativos (metros, Y-up, +Z frente) do pacote MVP VIRTUHAR3D.

Contém helpers compartilhados de UV/CSG, os geradores da Fatia Vertical (`ram_ddr4`, `ram_ddr3`),
o Lote A (`placa_mae_completa`) e o despachante unificado para Lotes B, C e D.
"""

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from PIL import Image
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

from core.virtuhar3d.exportador_glb import MaterialAtlasSpec, SubMalhaExport
from core.virtuhar3d.manifesto import AssetSpec
from core.virtuhar3d.texturas import gerar_atlas_placa_mae, gerar_atlas_ram


@dataclass
class ResultadoConstrucaoAsset:
    malha: trimesh.Trimesh | list[SubMalhaExport]
    textura_atlas: Image.Image | None = None
    textos_serigrafia: list[str] = field(default_factory=list)
    material_nome: str = "virtuhar3d_principal"
    materiais_specs: list[MaterialAtlasSpec] | None = None


def aplicar_uv_regiao_planar(
    malha: trimesh.Trimesh,
    u_min: float,
    u_max: float,
    v_gltf_topo: float,
    v_gltf_base: float,
    eixo_u: int = 2,
    eixo_v: int = 1,
) -> trimesh.Trimesh:
    """
    Aplica UVs planares na faixa `[u_min..u_max] × [v_gltf_topo..v_gltf_base]` (coordenadas glTF
    onde V=0 é o topo da imagem PIL e V=1 é a base). Converte `v_trimesh = 1.0 - v_gltf`
    para compensar o flip padrão do exportador glTF do `trimesh`.
    """
    m = malha.copy()
    verts = m.vertices
    c_u = verts[:, eixo_u]
    c_v = verts[:, eixo_v]

    span_u = float(c_u.max() - c_u.min())
    span_v = float(c_v.max() - c_v.min())
    t_u = (c_u - c_u.min()) / span_u if span_u > 1e-9 else np.full_like(c_u, 0.5)
    t_v = (c_v - c_v.min()) / span_v if span_v > 1e-9 else np.full_like(c_v, 0.5)

    u = u_min + t_u * (u_max - u_min)
    v_gltf = v_gltf_base + t_v * (v_gltf_topo - v_gltf_base)
    v_trimesh = 1.0 - v_gltf

    uv = np.column_stack([u, v_trimesh]).astype(np.float32)
    m.visual = TextureVisuals(
        uv=uv,
        material=PBRMaterial(
            name="virtuhar3d_atlas",
            metallicFactor=0.22,
            roughnessFactor=0.46,
        ),
    )
    return m


def caixa_uv(
    extents: tuple[float, float, float],
    centro: tuple[float, float, float],
    u_min: float,
    u_max: float,
    v_gltf_topo: float,
    v_gltf_base: float,
    eixo_u: int = 0,
    eixo_v: int = 2,
) -> trimesh.Trimesh:
    caixa = trimesh.creation.box(extents=extents)
    caixa.apply_translation(centro)
    return aplicar_uv_regiao_planar(
        caixa,
        u_min=u_min,
        u_max=u_max,
        v_gltf_topo=v_gltf_topo,
        v_gltf_base=v_gltf_base,
        eixo_u=eixo_u,
        eixo_v=eixo_v,
    )


def cilindro_uv(
    radius: float,
    height: float,
    centro: tuple[float, float, float],
    u_min: float,
    u_max: float,
    v_gltf_topo: float,
    v_gltf_base: float,
    sections: int = 16,
    eixo: str = "y",
) -> trimesh.Trimesh:
    """Cria cilindro watertight alinhado ao eixo desejado ('x', 'y' ou 'z') com UV planar."""
    cil = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    if eixo == "y":
        cil.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0]))
    elif eixo == "x":
        cil.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [0, 1, 0]))
    cil.apply_translation(centro)
    return aplicar_uv_regiao_planar(
        cil,
        u_min=u_min,
        u_max=u_max,
        v_gltf_topo=v_gltf_topo,
        v_gltf_base=v_gltf_base,
        eixo_u=0,
        eixo_v=1,
    )


def tubo_curvo_uv(
    pontos_3d: np.ndarray,
    raio: float,
    u_min: float,
    u_max: float,
    v_gltf_topo: float,
    v_gltf_base: float,
    secoes: int = 8,
) -> trimesh.Trimesh:
    """Constrói tubo rígido fechado (`watertight`) ao longo de uma polilinha 3D suave."""
    pts = np.asarray(pontos_3d, dtype=np.float64)
    n = len(pts)
    aneis: list[np.ndarray] = []
    angulos = np.linspace(0.0, 2.0 * np.pi, secoes, endpoint=False)

    # Frame paralelo estável ao longo da curva
    tang_ini = pts[1] - pts[0]
    tang_ini = tang_ini / max(float(np.linalg.norm(tang_ini)), 1e-9)
    ref = np.array([0.0, 1.0, 0.0]) if abs(tang_ini[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    normal = np.cross(tang_ini, ref)
    normal = normal / np.linalg.norm(normal)

    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t = t / max(float(np.linalg.norm(t)), 1e-9)
        normal = normal - np.dot(normal, t) * t
        norm_len = float(np.linalg.norm(normal))
        if norm_len < 1e-9:
            ref_alt = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
            normal = np.cross(t, ref_alt)
            norm_len = float(np.linalg.norm(normal))
        normal = normal / norm_len
        binormal = np.cross(t, normal)

        anel = np.array(
            [pts[i] + raio * (np.cos(a) * normal + np.sin(a) * binormal) for a in angulos],
            dtype=np.float64,
        )
        aneis.append(anel)

    verts = np.vstack(aneis + [pts[0:1], pts[-1:]])
    idx_cap_ini = n * secoes
    idx_cap_fim = n * secoes + 1
    faces: list[list[int]] = []

    for i in range(n - 1):
        b0 = i * secoes
        b1 = (i + 1) * secoes
        for s in range(secoes):
            sn = (s + 1) % secoes
            faces.append([b0 + s, b0 + sn, b1 + sn])
            faces.append([b0 + s, b1 + sn, b1 + s])

    for s in range(secoes):
        sn = (s + 1) % secoes
        faces.append([idx_cap_ini, sn, s])
        b_last = (n - 1) * secoes
        faces.append([idx_cap_fim, b_last + s, b_last + sn])

    tubo = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces, dtype=np.int64), process=True)
    tubo.fix_normals()
    return aplicar_uv_regiao_planar(
        tubo,
        u_min=u_min,
        u_max=u_max,
        v_gltf_topo=v_gltf_topo,
        v_gltf_base=v_gltf_base,
        eixo_u=0,
        eixo_v=2,
    )


def concatenar_com_uv(partes: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    """Concatena malhas watertight preservando UVs e usando 1 único material."""
    uv_todos = np.vstack([np.asarray(p.visual.uv, dtype=np.float32) for p in partes])
    combinada = trimesh.util.concatenate(partes)
    combinada.visual = TextureVisuals(
        uv=uv_todos,
        material=PBRMaterial(
            name="virtuhar3d_atlas",
            metallicFactor=0.22,
            roughnessFactor=0.46,
        ),
    )
    combinada.fix_normals()
    return combinada


def subtrair_csg(base: trimesh.Trimesh, corte: trimesh.Trimesh) -> trimesh.Trimesh:
    res = trimesh.boolean.difference([base, corte], engine="manifold")
    if isinstance(res, trimesh.Scene):
        res = trimesh.util.concatenate(list(res.geometry.values()))
    res.fix_normals()
    return res


def _construir_placa_mae_completa(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Lote A — Placa-mãe ATX LGA1151 completa (seção 6.4 e 11.3):
    - Preserva 100% as poses golden da Fatia Vertical (`ponto_soquete`, `ponto_ram1/2`, `ponto_hdmi_placa`, etc.)
    - Inclui pontos reservados V1 (`ponto_sata1`, `ponto_sata2`, `ponto_m2`)
    - Detalhamento completo dentro de <= 15.000 triângulos:
      soquete LGA1151 com placa de carga, alavanca e 4 furos de fixação do cooler (75×75 mm),
      2 slots DIMM DDR4 com travas e ponte MO-309, 1 PCIe x16 + 2 PCIe x1, 2 SATA, 1 M.2,
      dissipadores VRM aletados, dissipador chipset PCH, bateria CR2032, capacitores,
      conectores ATX 24P, EPS 8P, CPU_FAN, F_PANEL 2×5 (9 pinos passo 2,54 mm) e painel I/O traseiro (~44 mm).
    """
    esp_pcb = 0.0016
    cx = spec.caixa_esperada_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = []

    # Quadrantes do atlas 1024x1024:
    # Q1 PCB: u [0.02..0.48], v [0.02..0.48]
    # Q2 Metal alumínio: u [0.52..0.98], v [0.14..0.48] (azul-aço VRM: v [0.02..0.11])
    # Q3 Plástico escuro: u [0.02..0.48], v [0.64..0.98] (cinza destaque: v [0.52..0.60])
    # Q4 Contatos dourados: u [0.52..0.98], v [0.52..0.98]

    # 1. PCB ATX base (Y in [0.0, 0.0016])
    partes.append(
        caixa_uv(
            (cx.x, esp_pcb, cx.z),
            (0.0, esp_pcb / 2.0, 0.0),
            0.02,
            0.48,
            0.02,
            0.48,
            eixo_u=0,
            eixo_v=2,
        )
    )

    pontos_map = {p.nome: p.posicao_m for p in spec.pontos}

    # 2. Soquete LGA1151 completo (base + placa de carga + alavanca + 4 buchas cooler 75×75 mm)
    sx, sy, sz = pontos_map["ponto_soquete"]
    h_base_soq = sy - esp_pcb
    partes.append(
        caixa_uv(
            (0.044, h_base_soq - gap, 0.044),
            (sx, esp_pcb + gap + (h_base_soq - gap) / 2.0, sz),
            0.54,
            0.96,
            0.54,
            0.96,
        )
    )
    borda_h = 0.0032
    borda_y = sy + gap + borda_h / 2.0
    for dx, dz, ex, ez in (
        (-0.0235, 0.0, 0.0032, 0.050),
        (0.0235, 0.0, 0.0032, 0.050),
        (0.0, -0.0235, 0.044, 0.0032),
        (0.0, 0.0235, 0.044, 0.0032),
    ):
        partes.append(
            caixa_uv((ex, borda_h, ez), (sx + dx, borda_y, sz + dz), 0.54, 0.96, 0.16, 0.46)
        )
    # Alavanca de retenção lateral do soquete LGA1151
    partes.append(
        caixa_uv(
            (0.0024, 0.0024, 0.056),
            (sx + 0.028, sy + 0.0030, sz + 0.004),
            0.54,
            0.96,
            0.16,
            0.46,
        )
    )
    partes.append(
        caixa_uv(
            (0.009, 0.0024, 0.003),
            (sx + 0.023, sy + 0.0030, sz + 0.032),
            0.54,
            0.96,
            0.16,
            0.46,
        )
    )
    # 4 anéis de fixação do cooler em quadrado exato de 75 × 75 mm (seção 6.4)
    for ox in (-0.0375, 0.0375):
        for oz in (-0.0375, 0.0375):
            partes.append(
                cilindro_uv(
                    radius=0.0032,
                    height=0.0014,
                    centro=(sx + ox, esp_pcb + gap + 0.0007, sz + oz),
                    u_min=0.54,
                    u_max=0.96,
                    v_gltf_topo=0.54,
                    v_gltf_base=0.96,
                    sections=10,
                )
            )

    # 3. Dissipadores VRM aletados (topo e esquerda do soquete) + 6 capacitores sólidos VRM
    # VRM Superior (atrás do soquete, Z ~ -0.088)
    partes.append(
        caixa_uv(
            (0.076, 0.006, 0.016),
            (-0.032, esp_pcb + gap + 0.003, -0.082),
            0.54,
            0.96,
            0.03,
            0.10,
        )
    )
    for fi in range(6):
        fx_fin = -0.064 + fi * 0.0128
        partes.append(
            caixa_uv(
                (0.004, 0.016, 0.015),
                (fx_fin, esp_pcb + 0.006 + gap * 2 + 0.008, -0.082),
                0.54,
                0.96,
                0.16,
                0.46,
            )
        )
    # VRM Lateral esquerdo (entre I/O e soquete, X ~ -0.095)
    partes.append(
        caixa_uv(
            (0.016, 0.006, 0.068),
            (-0.095, esp_pcb + gap + 0.003, -0.025),
            0.54,
            0.96,
            0.03,
            0.10,
        )
    )
    for fi in range(5):
        fz_fin = -0.051 + fi * 0.013
        partes.append(
            caixa_uv(
                (0.015, 0.018, 0.004),
                (-0.095, esp_pcb + 0.006 + gap * 2 + 0.009, fz_fin),
                0.54,
                0.96,
                0.16,
                0.46,
            )
        )
    # 6 capacitores sólidos VRM
    for ci in range(6):
        partes.append(
            cilindro_uv(
                radius=0.0032,
                height=0.0085,
                centro=(-0.076, esp_pcb + gap + 0.00425, -0.056 + ci * 0.012),
                u_min=0.54,
                u_max=0.96,
                v_gltf_topo=0.16,
                v_gltf_base=0.46,
                sections=10,
            )
        )

    # 4. 2 Slots DIMM DDR4 (`ponto_ram1`, `ponto_ram2`) com travas e chave física MO-309
    for idx_slot, nome_slot in enumerate(("ponto_ram1", "ponto_ram2")):
        rx, ry, rz = pontos_map[nome_slot]
        h_leito = ry - esp_pcb
        v_slot_top = 0.53 if idx_slot == 0 else 0.66
        v_slot_bot = 0.59 if idx_slot == 0 else 0.96
        partes.append(
            caixa_uv(
                (0.0086, h_leito - gap, 0.143),
                (rx, esp_pcb + gap + (h_leito - gap) / 2.0, rz),
                0.04,
                0.46,
                v_slot_top,
                v_slot_bot,
            )
        )
        h_parede = 0.0068
        y_parede = ry + gap + h_parede / 2.0
        for sinal_x in (-1.0, 1.0):
            partes.append(
                caixa_uv(
                    (0.0026, h_parede, 0.136),
                    (rx + sinal_x * 0.0026, y_parede, rz),
                    0.04,
                    0.46,
                    v_slot_top,
                    v_slot_bot,
                )
            )
        h_trava = 0.01395
        y_trava = ry + gap + h_trava / 2.0
        for sinal_z in (-1.0, 1.0):
            partes.append(
                caixa_uv(
                    (0.0086, h_trava, 0.0042),
                    (rx, y_trava, rz + sinal_z * 0.0695),
                    0.54,
                    0.96,
                    0.16,
                    0.46,
                )
            )
        # Ponte física de chaveamento DDR4 (JEDEC MO-309: z_local = +0.002075 m)
        partes.append(
            caixa_uv(
                (0.0022, 0.0032, 0.0012),
                (rx, ry + gap + 0.0016, rz + 0.002075),
                0.04,
                0.46,
                0.66,
                0.96,
            )
        )

    # 5. Slots PCIe (1× PCIe x16 + 2× PCIe x1) + Slot M.2 + 2 Portas SATA + Dissipador Chipset + CR2032
    px, py, pz = pontos_map["ponto_pcie1"]
    partes.append(
        caixa_uv((0.089, 0.0095, 0.0085), (px, esp_pcb + gap + 0.00475, pz), 0.04, 0.46, 0.66, 0.96)
    )
    # Trava do slot PCIe x16
    partes.append(
        caixa_uv(
            (0.010, 0.010, 0.009),
            (px + 0.050, esp_pcb + gap + 0.005, pz),
            0.54,
            0.96,
            0.16,
            0.46,
        )
    )
    # 2 slots PCIe x1 adicionais (seção 6.4)
    for z_x1 in (pz + 0.022, pz + 0.042):
        partes.append(
            caixa_uv(
                (0.025, 0.0085, 0.008),
                (px - 0.032, esp_pcb + gap + 0.00425, z_x1),
                0.04,
                0.46,
                0.66,
                0.96,
            )
        )

    # Slot M.2 (ponto_m2) + espaçador metálico
    if "ponto_m2" in pontos_map:
        mx, my, mz = pontos_map["ponto_m2"]
        partes.append(
            caixa_uv(
                (0.007, 0.006, 0.024),
                (mx, esp_pcb + gap + 0.003, mz),
                0.04,
                0.46,
                0.66,
                0.96,
            )
        )
        partes.append(
            cilindro_uv(
                radius=0.0025,
                height=0.005,
                centro=(mx - 0.080, esp_pcb + gap + 0.0025, mz),
                u_min=0.54,
                u_max=0.96,
                v_gltf_topo=0.16,
                v_gltf_base=0.46,
                sections=10,
            )
        )

    # Dissipador do chipset PCH + bateria CMOS CR2032
    partes.append(
        caixa_uv((0.044, 0.011, 0.044), (0.068, esp_pcb + gap + 0.0055, 0.078), 0.54, 0.96, 0.03, 0.10)
    )
    partes.append(
        cilindro_uv(
            radius=0.0105,
            height=0.0042,
            centro=(0.012, esp_pcb + gap + 0.0021, 0.090),
            u_min=0.54,
            u_max=0.96,
            v_gltf_topo=0.16,
            v_gltf_base=0.46,
            sections=16,
        )
    )

    # 2 portas SATA (ponto_sata1, ponto_sata2)
    for nome_sata in ("ponto_sata1", "ponto_sata2"):
        if nome_sata in pontos_map:
            stx, sty, stz = pontos_map[nome_sata]
            partes.append(
                caixa_uv(
                    (0.014, 0.008, 0.016),
                    (stx - 0.007, esp_pcb + gap + 0.004, stz),
                    0.04,
                    0.46,
                    0.66,
                    0.96,
                )
            )

    # 6. Conectores de energia, ventoinha e F_PANEL (9 pinos passo 2,54 mm)
    ax, ay, az = pontos_map["ponto_24pinos"]
    partes.append(
        caixa_uv((0.011, 0.013, 0.052), (ax, esp_pcb + gap + 0.0065, az), 0.04, 0.46, 0.66, 0.96)
    )
    ex_p, ey_p, ez_p = pontos_map["ponto_eps"]
    partes.append(
        caixa_uv((0.018, 0.013, 0.011), (ex_p, esp_pcb + gap + 0.0065, ez_p), 0.04, 0.46, 0.66, 0.96)
    )
    fx, fy, fz = pontos_map["ponto_cpu_fan"]
    partes.append(
        caixa_uv((0.011, 0.0085, 0.0055), (fx, esp_pcb + gap + 0.00425, fz), 0.04, 0.46, 0.53, 0.59)
    )
    # F_PANEL 2×5 (9 pinos dourados em passo real de 2,54 mm)
    fpx, fpy, fpz = pontos_map["ponto_f_panel_power"]
    partes.append(
        caixa_uv((0.014, 0.0022, 0.0065), (fpx, esp_pcb + gap + 0.0011, fpz), 0.04, 0.46, 0.66, 0.96)
    )
    for col in range(5):
        for row in range(2):
            if col == 4 and row == 1:
                continue  # chave vazia padrão 9-pinos F_PANEL
            pin_x = fpx - 0.00508 + col * 0.00254
            pin_z = fpz - 0.00127 + row * 0.00254
            partes.append(
                caixa_uv(
                    (0.0007, 0.0055, 0.0007),
                    (pin_x, esp_pcb + 0.0022 + gap * 2 + 0.00275, pin_z),
                    0.54,
                    0.96,
                    0.54,
                    0.96,
                )
            )

    # 7. Painel traseiro de E/S completo (torres metálicas até ~44 mm -> caixaEsperadaM.y = 0.044 m)
    hx, hy, hz = pontos_map["ponto_hdmi_placa"]
    # Torre HDMI + DisplayPort (em ponto_hdmi_placa)
    partes.append(
        caixa_uv(
            (0.018, 0.024, 0.022),
            (hx + 0.009, esp_pcb + gap + 0.012, hz),
            0.54,
            0.96,
            0.16,
            0.46,
        )
    )
    # Torre USB + RJ-45 (altura máxima total = 0.044 m)
    h_io_max = cx.y - (esp_pcb + gap)
    partes.append(
        caixa_uv(
            (0.020, h_io_max, 0.036),
            (-cx.x / 2.0 + 0.010, esp_pcb + gap + h_io_max / 2.0, -0.022),
            0.54,
            0.96,
            0.16,
            0.46,
        )
    )
    # Torre de áudio 3 conectores
    partes.append(
        caixa_uv(
            (0.018, 0.036, 0.022),
            (-cx.x / 2.0 + 0.009, esp_pcb + gap + 0.018, 0.018),
            0.54,
            0.96,
            0.16,
            0.46,
        )
    )

    # 8. Bloco EZ Debug LEDs (CPU, DRAM, VGA, BOOT) na borda frontal-direita acima do ATX 24P (AC-16)
    partes.append(
        caixa_uv(
            (0.010, 0.0032, 0.030),
            (0.136, esp_pcb + gap + 0.0016, -0.056),
            0.04,
            0.46,
            0.66,
            0.96,
        )
    )

    malha_principal = concatenar_com_uv(partes)

    # 4 sub-malhas individuais de LEDs SMD para acendimento emissivo seletivo no VIRTUHAR3D
    y_led = esp_pcb + 0.0032 + gap * 2 + 0.0011
    led_submalhas: list[SubMalhaExport] = [
        SubMalhaExport("placa_principal", malha_principal, pivo_m=(0.0, 0.0, 0.0))
    ]
    for nome_led, z_led in (
        ("led_cpu", -0.065),
        ("led_dram", -0.059),
        ("led_vga", -0.053),
        ("led_boot", -0.047),
    ):
        malha_led = caixa_uv(
            (0.0045, 0.0022, 0.0045),
            (0.0, 0.0, 0.0),
            0.54,
            0.96,
            0.16,
            0.46,
        )
        led_submalhas.append(SubMalhaExport(nome_led, malha_led, pivo_m=(0.136, y_led, z_led)))

    atlas, textos = gerar_atlas_placa_mae(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=led_submalhas,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="placa_mae_pcb",
    )


def _construir_pcb_dimm_com_entalhe(
    esp_pcb: float,
    altura_pcb: float,
    comprimento: float,
    entalhe_desde_pino1_m: float,
    largura_entalhe_m: float,
    altura_entalhe_m: float,
) -> trimesh.Trimesh:
    pcb = trimesh.creation.box(extents=(esp_pcb, altura_pcb, comprimento))
    pcb.apply_translation((0.0, altura_pcb / 2.0, 0.0))

    z_entalhe = (comprimento / 2.0) - entalhe_desde_pino1_m
    corte_chave = trimesh.creation.box(
        extents=(esp_pcb * 3.0, altura_entalhe_m + 0.001, largura_entalhe_m)
    )
    corte_chave.apply_translation((0.0, (altura_entalhe_m - 0.001) / 2.0, z_entalhe))
    pcb = subtrair_csg(pcb, corte_chave)

    for sinal_z in (-1.0, 1.0):
        corte_trava = trimesh.creation.box(extents=(esp_pcb * 3.0, 0.0030, 0.0036))
        corte_trava.apply_translation((0.0, 0.0155, sinal_z * (comprimento / 2.0)))
        pcb = subtrair_csg(pcb, corte_trava)

    return aplicar_uv_regiao_planar(
        pcb,
        u_min=0.02,
        u_max=0.98,
        v_gltf_topo=0.255,
        v_gltf_base=0.745,
        eixo_u=2,
        eixo_v=1,
    )


def _construir_ram_ddr4(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    cx = spec.caixa_esperada_m
    esp_pcb = 0.0014
    entalhe_m = float(spec.parametros.get("entalheDesdeBordaPino1Mm", 64.60)) / 1000.0
    larg_ent = float(spec.parametros.get("larguraEntalheMm", 1.50)) / 1000.0
    alt_ent = float(spec.parametros.get("alturaEntalheMm", 4.00)) / 1000.0

    partes: list[trimesh.Trimesh] = [
        _construir_pcb_dimm_com_entalhe(
            esp_pcb=esp_pcb,
            altura_pcb=0.0290,
            comprimento=cx.z,
            entalhe_desde_pino1_m=entalhe_m,
            largura_entalhe_m=larg_ent,
            altura_entalhe_m=alt_ent,
        )
    ]

    y_diss_ini = 0.0075
    y_diss_topo = cx.y
    h_placa = (y_diss_topo - 0.0020) - y_diss_ini
    esp_placa = 0.00295
    offset_x = (esp_pcb / 2.0) + 0.00010 + (esp_placa / 2.0)

    for sinal_x in (-1.0, 1.0):
        partes.append(
            caixa_uv(
                (esp_placa, h_placa, 0.1300),
                (sinal_x * offset_x, y_diss_ini + h_placa / 2.0, 0.0),
                0.02,
                0.98,
                0.02,
                0.23,
                eixo_u=2,
                eixo_v=1,
            )
        )

    partes.append(
        caixa_uv(
            (cx.x, 0.00195, 0.1300),
            (0.0, y_diss_topo - 0.00195 / 2.0, 0.0),
            0.02,
            0.98,
            0.01,
            0.05,
            eixo_u=2,
            eixo_v=0,
        )
    )

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ram(tipo="DDR4", tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="ram_ddr4_principal",
    )


def _construir_ram_ddr3(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    cx = spec.caixa_esperada_m
    esp_pcb = 0.0014
    entalhe_m = float(spec.parametros.get("entalheDesdeBordaPino1Mm", 54.68)) / 1000.0
    larg_ent = float(spec.parametros.get("larguraEntalheMm", 1.50)) / 1000.0
    alt_ent = float(spec.parametros.get("alturaEntalheMm", 4.00)) / 1000.0

    partes: list[trimesh.Trimesh] = [
        _construir_pcb_dimm_com_entalhe(
            esp_pcb=esp_pcb,
            altura_pcb=cx.y,
            comprimento=cx.z,
            entalhe_desde_pino1_m=entalhe_m,
            largura_entalhe_m=larg_ent,
            altura_entalhe_m=alt_ent,
        )
    ]

    esp_chip = 0.00125
    offset_x = (esp_pcb / 2.0) + 0.00005 + (esp_chip / 2.0)
    for sinal_x in (-1.0, 1.0):
        for cz_chip in (-0.045, -0.015, 0.015, 0.045):
            partes.append(
                caixa_uv(
                    (esp_chip, 0.0140, 0.0200),
                    (sinal_x * offset_x, 0.0185, cz_chip),
                    0.04,
                    0.96,
                    0.02,
                    0.23,
                    eixo_u=2,
                    eixo_v=1,
                )
            )

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ram(tipo="DDR3", tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="ram_ddr3_principal",
    )


def construir_asset_manifesto(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """Constrói qualquer asset normativo (MVP Lotes A–D e V1 M02) a partir do manifesto YAML."""
    from core.virtuhar3d.lote_b import GERADORES_LOTE_B
    from core.virtuhar3d.lote_c import GERADORES_LOTE_C
    from core.virtuhar3d.lote_d import GERADORES_LOTE_D
    from core.virtuhar3d.lote_v1 import GERADORES_LOTE_V1

    registro: dict[str, Callable[[AssetSpec], ResultadoConstrucaoAsset]] = {
        "placa_mae_minima": _construir_placa_mae_completa,
        "placa_mae_completa": _construir_placa_mae_completa,
        "ram_ddr4": _construir_ram_ddr4,
        "ram_ddr3": _construir_ram_ddr3,
        **GERADORES_LOTE_B,
        **GERADORES_LOTE_C,
        **GERADORES_LOTE_D,
        **GERADORES_LOTE_V1,
    }
    fn = registro.get(spec.gerador)
    if fn is None:
        disponiveis = ", ".join(sorted(registro))
        raise KeyError(
            f"Gerador '{spec.gerador}' não registrado para asset '{spec.id}'. "
            f"Disponíveis: {disponiveis}"
        )
    return fn(spec)
