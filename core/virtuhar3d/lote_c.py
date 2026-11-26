"""Lote C do MVP VIRTUHAR3D: Fonte ATX 500W (com ventoinha e interruptor animáveis) e Cabos rígidos (ATX 24P, EPS 8P, HDMI)."""

import numpy as np
import trimesh

from core.virtuhar3d.exportador_glb import SubMalhaExport
from core.virtuhar3d.manifesto import AssetSpec
from core.virtuhar3d.pecas_mvp import (
    ResultadoConstrucaoAsset,
    aplicar_uv_regiao_planar,
    caixa_uv,
    cilindro_uv,
    concatenar_com_uv,
    tubo_curvo_uv,
)
from core.virtuhar3d.texturas import gerar_atlas_cabo, gerar_atlas_fonte


def _construir_fonte_500w(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Fonte ATX 500W (150 × 86 × 140 mm, origem no centro da face inferior Y = 0):
    - 3 nós nomeados (`AC-16`, `D-10`):
      1. `chassi`: gabinete metálico + etiqueta genérica 500W + tomada IEC + grade superior + 4 saídas modulares
      2. `ventoinha`: pivô em `(0, 0.076, 0)` com giro livre em Y
      3. `interruptor`: pivô em `(-0.045, 0.056, -0.071)` na traseira `-Z` com giro em X (I / O)
    """
    cx = spec.caixa_esperada_m
    gap = 0.00006
    partes_chassi: list[trimesh.Trimesh] = []

    # Corpo principal (deixa 6 mm no topo para a moldura/grade da ventoinha)
    h_corpo = cx.y - 0.006
    partes_chassi.append(
        caixa_uv(
            (cx.x, h_corpo, cx.z),
            (0.0, h_corpo / 2.0, 0.0),
            0.03,
            0.47,
            0.03,
            0.47,
            eixo_u=0,
            eixo_v=2,
        )
    )
    # Etiqueta técnica genérica 500W na lateral +X (Q2)
    partes_chassi.append(
        caixa_uv(
            (0.0008, 0.058, 0.112),
            (cx.x / 2.0 + 0.0005, 0.043, 0.0),
            0.52,
            0.98,
            0.02,
            0.48,
            eixo_u=2,
            eixo_v=1,
        )
    )
    # Aro superior da grade da ventoinha (atinge Y = 0.086 m)
    y_topo = h_corpo + gap + 0.0029
    for dx, dz, ex, ez in (
        (0.0, 0.058, cx.x, 0.024),
        (0.0, -0.058, cx.x, 0.024),
        (0.062, 0.0, 0.026, 0.092),
        (-0.062, 0.0, 0.026, 0.092),
    ):
        partes_chassi.append(
            caixa_uv((ex, 0.0058, ez), (dx, y_topo, dz), 0.03, 0.47, 0.03, 0.47)
        )
    # 3 barras finas da grade protetora sobre a ventoinha
    for gz in (-0.028, 0.0, 0.028):
        partes_chassi.append(
            caixa_uv((0.096, 0.0018, 0.0025), (0.0, cx.y - 0.0009, gz), 0.03, 0.47, 0.03, 0.47)
        )

    # Tomada traseira AC C14 (face -Z)
    partes_chassi.append(
        caixa_uv((0.028, 0.020, 0.004), (0.032, 0.044, -cx.z / 2.0 - 0.002), 0.03, 0.47, 0.53, 0.97)
    )

    # 4 portas modulares na face frontal +Z alinhadas aos `ponto_saida_*`
    pontos_map = {p.nome: p.posicao_m for p in spec.pontos}
    dims_portas = {
        "ponto_saida_24pinos": (0.038, 0.014),
        "ponto_saida_eps": (0.018, 0.014),
        "ponto_saida_pcie": (0.018, 0.014),
        "ponto_saida_sata": (0.022, 0.010),
    }
    for nome_p, (pw, ph) in dims_portas.items():
        if nome_p in pontos_map:
            px, py, pz = pontos_map[nome_p]
            partes_chassi.append(
                caixa_uv((pw, ph, 0.004), (px, py, pz - 0.002), 0.03, 0.47, 0.53, 0.97)
            )

    malha_chassi = concatenar_com_uv(partes_chassi)

    # Nó animável `ventoinha` (pivô em (0, 0.076, 0), giro Y)
    partes_fan: list[trimesh.Trimesh] = [
        cilindro_uv(0.016, 0.010, (0.0, 0.0, 0.0), 0.04, 0.46, 0.54, 0.96, sections=14)
    ]
    for i in range(7):
        ang = i * (2.0 * np.pi / 7.0)
        pa = trimesh.creation.box(extents=(0.032, 0.0020, 0.014))
        pa.apply_transform(trimesh.transformations.rotation_matrix(np.radians(22.0), [1, 0, 0]))
        pa.apply_translation((0.031, 0.0, 0.0))
        pa.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 1, 0]))
        partes_fan.append(
            aplicar_uv_regiao_planar(pa, 0.04, 0.46, 0.54, 0.96)
        )
    malha_ventoinha = concatenar_com_uv(partes_fan)

    # Nó animável `interruptor` (pivô em (-0.045, 0.056, -0.071), giro X — D-10)
    malha_interruptor = caixa_uv(
        (0.014, 0.020, 0.006),
        (0.0, 0.0, 0.0),
        0.54,
        0.96,
        0.54,
        0.96,
        eixo_u=0,
        eixo_v=1,
    )

    atlas, textos = gerar_atlas_fonte(500, tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("chassi", malha_chassi, pivo_m=(0.0, 0.0, 0.0)),
            SubMalhaExport("ventoinha", malha_ventoinha, pivo_m=(0.0, 0.076, 0.0)),
            SubMalhaExport("interruptor", malha_interruptor, pivo_m=(-0.045, 0.056, -0.071)),
        ],
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="fonte_500w_principal",
    )


def _curva_bezier_cubica(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray, passos: int = 12) -> np.ndarray:
    ts = np.linspace(0.0, 1.0, passos)
    pts = []
    for t in ts:
        u = 1.0 - t
        pt = (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3
        pts.append(pt)
    return np.asarray(pts, dtype=np.float64)


def _construir_cabo_atx_24p(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Cabo de Energia ATX 24 Pinos (D-03 rígido, ~0,30 m):
    - Conector largo 2×12 (11 × 14 × 52 mm) com trava lateral em `ponto_24pinos = [0, 0, 0]`
    - Curva suave de chicote grosso até `ponto_saida_24pinos`
    """
    p_dest = next(p for p in spec.pontos if p.nome == "ponto_saida_24pinos").posicao_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Conector largo 2×12 na placa-mãe (origem Y = 0 na face de encaixe)
        caixa_uv((0.011, 0.014, 0.052), (0.0, 0.007, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Trava lateral (+Z)
        caixa_uv((0.003, 0.011, 0.006), (0.0065, 0.008, 0.0), 0.04, 0.46, 0.54, 0.96),
        # Conector na extremidade da fonte
        caixa_uv((0.011, 0.014, 0.046), (p_dest[0], p_dest[1] + 0.007, p_dest[2]), 0.54, 0.96, 0.04, 0.46),
    ]
    # 3 feixes paralelos formando o chicote largo ATX 24P
    for dz in (-0.014, 0.0, 0.014):
        p0 = np.array([0.0, 0.014 + gap, dz])
        p1 = np.array([0.03, 0.080, dz])
        p2 = np.array([p_dest[0] - 0.03, p_dest[1] + 0.080, p_dest[2] + dz * 0.8])
        p3 = np.array([p_dest[0], p_dest[1] + 0.014 + gap, p_dest[2] + dz * 0.8])
        curva = _curva_bezier_cubica(p0, p1, p2, p3, passos=14)
        partes.append(tubo_curvo_uv(curva, 0.0042, 0.04, 0.46, 0.04, 0.46, secoes=8))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((22, 26, 32), (220, 172, 42), "ATX 24P", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_atx_24p_principal",
    )


def _construir_cabo_eps_8p(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Cabo de Energia CPU EPS 8 Pinos (4+4 dividido, ~0,38 m):
    - Conector quadrado 4+4 (18 × 14 × 11 mm) distinto do ATX 24P (RN-09)
    """
    p_dest = next(p for p in spec.pontos if p.nome == "ponto_saida_eps").posicao_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Conector 4+4 na placa-mãe (dois blocos de 4 pinos lado a lado)
        caixa_uv((0.0085, 0.014, 0.011), (-0.0045, 0.007, 0.0), 0.54, 0.96, 0.04, 0.46),
        caixa_uv((0.0085, 0.014, 0.011), (0.0045, 0.007, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Trava lateral (+Z)
        caixa_uv((0.012, 0.010, 0.0025), (0.0, 0.008, 0.0068), 0.04, 0.46, 0.54, 0.96),
        # Conector na extremidade da fonte
        caixa_uv((0.018, 0.014, 0.011), (p_dest[0], p_dest[1] + 0.007, p_dest[2]), 0.54, 0.96, 0.04, 0.46),
    ]
    p0 = np.array([0.0, 0.014 + gap, 0.0])
    p1 = np.array([0.04, 0.095, -0.02])
    p2 = np.array([p_dest[0] - 0.04, p_dest[1] + 0.095, p_dest[2] + 0.02])
    p3 = np.array([p_dest[0], p_dest[1] + 0.014 + gap, p_dest[2]])
    curva = _curva_bezier_cubica(p0, p1, p2, p3, passos=16)
    partes.append(tubo_curvo_uv(curva, 0.0045, 0.04, 0.46, 0.04, 0.46, secoes=8))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((26, 30, 38), (234, 179, 8), "EPS 8P", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_eps_8p_principal",
    )


def _construir_cabo_video_hdmi(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Cabo de Vídeo HDMI (~0,40 m):
    - Conectores trapezoidais/achatados com ponteira metálica dourada (RN-09)
    - Extremidades `ponto_hdmi_placa = [0, 0, 0]` e `ponto_hdmi_monitor`
    """
    p_dest = next(p for p in spec.pontos if p.nome == "ponto_hdmi_monitor").posicao_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Plugue metálico HDMI dourado + corpo plástico ergonômico na origem
        caixa_uv((0.014, 0.005, 0.008), (0.0, 0.0025, 0.0), 0.04, 0.46, 0.54, 0.96),
        caixa_uv((0.018, 0.010, 0.022), (0.0, 0.005 + gap + 0.005, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Plugue HDMI na extremidade do monitor
        caixa_uv((0.014, 0.005, 0.008), (p_dest[0], p_dest[1] + 0.0025, p_dest[2]), 0.04, 0.46, 0.54, 0.96),
        caixa_uv((0.018, 0.010, 0.022), (p_dest[0], p_dest[1] + 0.0101, p_dest[2]), 0.54, 0.96, 0.04, 0.46),
    ]
    p0 = np.array([0.0, 0.0155, 0.0])
    p1 = np.array([-0.03, 0.080, -0.05])
    p2 = np.array([p_dest[0] + 0.03, p_dest[1] + 0.085, p_dest[2] + 0.05])
    p3 = np.array([p_dest[0], p_dest[1] + 0.0155, p_dest[2]])
    curva = _curva_bezier_cubica(p0, p1, p2, p3, passos=16)
    partes.append(tubo_curvo_uv(curva, 0.0038, 0.04, 0.46, 0.04, 0.46, secoes=8))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((18, 22, 28), (226, 180, 48), "HDMI 2.0", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_video_hdmi_principal",
    )


GERADORES_LOTE_C = {
    "fonte_500w": _construir_fonte_500w,
    "cabo_atx_24p": _construir_cabo_atx_24p,
    "cabo_eps_8p": _construir_cabo_eps_8p,
    "cabo_video_hdmi": _construir_cabo_video_hdmi,
}
