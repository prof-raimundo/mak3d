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


def _construir_fonte_atx(
    spec: AssetSpec,
    potencia_w: int,
    tipo_tensao: str,
) -> ResultadoConstrucaoAsset:
    """
    Fonte ATX (150 × 86 × 140 mm, origem no centro da face inferior Y = 0):
    - Nós nomeados (`AC-16`, `D-10`):
      1. `chassi`: gabinete metálico + etiquetas técnicas nas laterais + tomada IEC C14 + grade + saídas modulares
      2. `ventoinha`: pivô em `(0, 0.076, 0)` com giro livre em Y
      3. `interruptor`: pivô em `(-0.045, 0.056, -0.071)` na traseira `-Z` com giro em X (I / O)
      4. `seletor_tensao` (somente fontes com chave manual 115V/230V): pivô em `(-0.012, 0.026, -0.071)`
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
    # Etiqueta técnica genérica nas duas laterais (+X e -X) para legibilidade na bancada e no gabinete (Q2)
    for sx in (1.0, -1.0):
        partes_chassi.append(
            caixa_uv(
                (0.0008, 0.058, 0.112),
                (sx * (cx.x / 2.0 + 0.0005), 0.043, 0.0),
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

    # Portas modulares na face frontal +Z alinhadas aos `ponto_saida_*`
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

    submalhas: list[SubMalhaExport] = [
        SubMalhaExport("chassi", malha_chassi, pivo_m=(0.0, 0.0, 0.0)),
        SubMalhaExport("ventoinha", malha_ventoinha, pivo_m=(0.0, 0.076, 0.0)),
        SubMalhaExport("interruptor", malha_interruptor, pivo_m=(-0.045, 0.056, -0.071)),
    ]

    if tipo_tensao == "manual":
        # Chave seletora vermelha 115V/230V na traseira (-Z)
        malha_seletor = caixa_uv(
            (0.022, 0.011, 0.005),
            (0.0, 0.0, 0.0),
            0.54,
            0.96,
            0.54,
            0.96,
            eixo_u=0,
            eixo_v=1,
        )
        submalhas.append(SubMalhaExport("seletor_tensao", malha_seletor, pivo_m=(-0.012, 0.026, -0.071)))

    atlas, textos = gerar_atlas_fonte(potencia_w, tamanho=spec.textura_max_px, tipo_tensao=tipo_tensao)
    return ResultadoConstrucaoAsset(
        malha=submalhas,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome=f"{spec.id.replace('-', '_')}_principal",
    )


def _construir_fonte_250w_chave(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    return _construir_fonte_atx(spec, potencia_w=250, tipo_tensao="manual")


def _construir_fonte_500w(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    return _construir_fonte_atx(spec, potencia_w=500, tipo_tensao="manual")


def _construir_fonte_750w_bivolt(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    return _construir_fonte_atx(spec, potencia_w=750, tipo_tensao="automatica")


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
    Cabo de Vídeo HDMI (~0,55 m) com roteamento traseiro limpo por trás do monitor:
    - Plugue placa-mãe sai horizontalmente pelo painel I/O traseiro (-X) em `ponto_hdmi_placa = [0, 0, 0]`
    - Percorre o corredor livre à esquerda e atrás do monitor (Z_mundo <= -0,320 m), sobe por trás da tela
      e entra horizontalmente (+Z) na porta traseira `ponto_hdmi_monitor` sem cruzar a tela ou base.
    """
    p_dest = next(p for p in spec.pontos if p.nome == "ponto_hdmi_monitor").posicao_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Plugue HDMI lado placa-mãe orientado ao longo do eixo -X (base em Y = 0 para AC-12)
        caixa_uv((0.008, 0.005, 0.014), (-0.004, 0.005, 0.0), 0.04, 0.46, 0.54, 0.96),
        caixa_uv((0.022, 0.010, 0.018), (-0.008 - gap - 0.011, 0.005, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Plugue HDMI lado monitor orientado ao longo do eixo -Z (entrando pela traseira do monitor)
        caixa_uv(
            (0.014, 0.005, 0.008),
            (p_dest[0], p_dest[1], p_dest[2] - 0.004),
            0.04,
            0.46,
            0.54,
            0.96,
        ),
        caixa_uv(
            (0.018, 0.010, 0.022),
            (p_dest[0], p_dest[1], p_dest[2] - 0.008 - gap - 0.011),
            0.54,
            0.96,
            0.04,
            0.46,
        ),
    ]

    # Curva composta em 3 segmentos Bezier mantendo o cabo estritamente por trás da tela do monitor
    z_corredor = min(p_dest[2] - 0.085, -0.315)
    seg_a = _curva_bezier_cubica(
        np.array([-0.030, 0.005, 0.0]),
        np.array([-0.075, 0.005, -0.010]),
        np.array([-0.085, 0.005, -0.220]),
        np.array([-0.040, 0.006, z_corredor]),
        passos=12,
    )
    seg_b = _curva_bezier_cubica(
        np.array([-0.040, 0.006, z_corredor]),
        np.array([0.060, 0.008, z_corredor - 0.015]),
        np.array([p_dest[0] - 0.050, 0.040, z_corredor - 0.015]),
        np.array([p_dest[0], p_dest[1] - 0.055, z_corredor]),
        passos=12,
    )
    seg_c = _curva_bezier_cubica(
        np.array([p_dest[0], p_dest[1] - 0.055, z_corredor]),
        np.array([p_dest[0], p_dest[1] - 0.005, z_corredor + 0.010]),
        np.array([p_dest[0], p_dest[1], p_dest[2] - 0.055]),
        np.array([p_dest[0], p_dest[1], p_dest[2] - 0.030]),
        passos=10,
    )
    curva = np.vstack([seg_a, seg_b[1:], seg_c[1:]])
    partes.append(tubo_curvo_uv(curva, 0.0038, 0.04, 0.46, 0.04, 0.46, secoes=8))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((18, 22, 28), (226, 180, 48), "HDMI 2.0", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_video_hdmi_principal",
    )


def _construir_cabo_forca_ac(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Cabo de Força AC (NBR 14136 3 pinos <-> IEC C13 fêmea):
    - Origem `ponto_tomada = [0, 0, 0]` na base do plugue NBR 14136 apoiado na tomada da bancada (Y = 0, AC-12)
    - Extremidade `ponto_energia_ac` na entrada traseira IEC C14 (-Z) da fonte ATX 500W
    """
    p_psu = next(p for p in spec.pontos if p.nome == "ponto_energia_ac").posicao_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Plugue NBR 14136 3 pinos encaixado verticalmente na tomada da bancada (origem Y = 0)
        caixa_uv((0.036, 0.026, 0.022), (0.0, 0.013, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Alívio de tensão superior do plugue NBR 14136
        caixa_uv((0.014, 0.012, 0.014), (0.0, 0.026 + gap + 0.006, 0.0), 0.04, 0.46, 0.04, 0.46),
        # Conector fêmea IEC C13 saindo para trás (-Z) da fonte ATX
        caixa_uv((0.024, 0.017, 0.028), (p_psu[0], p_psu[1], p_psu[2] - 0.014), 0.54, 0.96, 0.04, 0.46),
        # Alívio de tensão (strain relief) do C13
        caixa_uv(
            (0.014, 0.012, 0.012),
            (p_psu[0], p_psu[1], p_psu[2] - 0.028 - gap - 0.006),
            0.04,
            0.46,
            0.04,
            0.46,
        ),
    ]
    # 3 pinos metálicos NBR 14136 na base do plugue (Y >= 0 para AC-12)
    for dx_p, dz_p in ((-0.009, 0.0), (0.0, -0.004), (0.009, 0.0)):
        partes.append(
            cilindro_uv(
                radius=0.0020,
                height=0.004,
                centro=(dx_p, 0.002, dz_p),
                u_min=0.04,
                u_max=0.46,
                v_gltf_topo=0.54,
                v_gltf_base=0.96,
                sections=8,
            )
        )

    # Curva grossa de cabo AC saindo do plugue na tomada, contornando por trás da fonte até o conector C13
    p0 = np.array([0.0, 0.038, 0.0])
    p1 = np.array([0.0, 0.068, -0.075])
    p2 = np.array([p_psu[0] + 0.020, p_psu[1] - 0.004, p_psu[2] - 0.105])
    p3 = np.array([p_psu[0], p_psu[1], p_psu[2] - 0.040])
    curva = _curva_bezier_cubica(p0, p1, p2, p3, passos=18)
    partes.append(tubo_curvo_uv(curva, 0.0046, 0.04, 0.46, 0.04, 0.46, secoes=8))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((16, 18, 22), (239, 68, 68), "AC 10A", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_forca_ac_principal",
    )


def _construir_cabo_forca_nema(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Cabo de Força AC — Padrão NEMA 5-15 (2 lâminas chatas paralelas + pino terra redondo <-> IEC C13):
    - Origem `ponto_tomada_nema_115 = [0, 0, 0]` na base do plugue NEMA apoiado na tomada (Y = 0, AC-12)
    - Extremidade `ponto_energia_ac` na entrada traseira IEC C14 (-Z) da fonte ATX
    """
    p_psu = next(p for p in spec.pontos if p.nome == "ponto_energia_ac").posicao_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Plugue NEMA 5-15 com corpo cilíndrico/chanfrado (distinto do NBR 14136)
        caixa_uv((0.032, 0.028, 0.028), (0.0, 0.014, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Alívio de tensão superior NEMA
        caixa_uv((0.014, 0.012, 0.014), (0.0, 0.028 + gap + 0.006, 0.0), 0.04, 0.46, 0.04, 0.46),
        # 2 lâminas chatas paralelas NEMA + 1 pino terra redondo (Y >= 0 para AC-12)
        caixa_uv((0.0018, 0.004, 0.007), (-0.0065, 0.002, -0.003), 0.04, 0.46, 0.54, 0.96),
        caixa_uv((0.0018, 0.004, 0.007), (0.0065, 0.002, -0.003), 0.04, 0.46, 0.54, 0.96),
        cilindro_uv(0.0020, 0.004, (0.0, 0.002, 0.006), 0.04, 0.46, 0.54, 0.96, sections=8),
        # Conector fêmea IEC C13 saindo para trás (-Z) da fonte ATX
        caixa_uv((0.024, 0.017, 0.028), (p_psu[0], p_psu[1], p_psu[2] - 0.014), 0.54, 0.96, 0.04, 0.46),
        caixa_uv(
            (0.014, 0.012, 0.012),
            (p_psu[0], p_psu[1], p_psu[2] - 0.028 - gap - 0.006),
            0.04,
            0.46,
            0.04,
            0.46,
        ),
    ]

    p0 = np.array([0.0, 0.040, 0.0])
    p1 = np.array([0.0, 0.068, -0.095])
    p2 = np.array([p_psu[0] + 0.020, p_psu[1] - 0.004, p_psu[2] - 0.110])
    p3 = np.array([p_psu[0], p_psu[1], p_psu[2] - 0.040])
    curva = _curva_bezier_cubica(p0, p1, p2, p3, passos=18)
    partes.append(tubo_curvo_uv(curva, 0.0046, 0.04, 0.46, 0.04, 0.46, secoes=8))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((20, 26, 36), (14, 165, 233), "NEMA 15A", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_forca_nema_principal",
    )


GERADORES_LOTE_C = {
    "fonte_250w_chave": _construir_fonte_250w_chave,
    "fonte_500w": _construir_fonte_500w,
    "fonte_750w_bivolt": _construir_fonte_750w_bivolt,
    "cabo_atx_24p": _construir_cabo_atx_24p,
    "cabo_eps_8p": _construir_cabo_eps_8p,
    "cabo_video_hdmi": _construir_cabo_video_hdmi,
    "cabo_forca_ac": _construir_cabo_forca_ac,
    "cabo_forca_nema": _construir_cabo_forca_nema,
}
