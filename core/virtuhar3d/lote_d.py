"""Lote D do MVP VIRTUHAR3D: Bancada ESD, Monitor Virtual (com nó `tela` D-07), Pulseira ESD e Chave de Fenda."""

import numpy as np
import trimesh

from core.virtuhar3d.exportador_glb import MaterialAtlasSpec, SubMalhaExport
from core.virtuhar3d.manifesto import AssetSpec
from core.virtuhar3d.pecas_mvp import (
    ResultadoConstrucaoAsset,
    aplicar_uv_regiao_planar,
    caixa_uv,
    cilindro_uv,
    concatenar_com_uv,
    tubo_curvo_uv,
)
from core.virtuhar3d.texturas import (
    gerar_atlas_bancada_madeira,
    gerar_atlas_bancada_tapete,
    gerar_atlas_ferramenta,
    gerar_atlas_monitor_corpo,
    gerar_atlas_monitor_tela,
)


def _construir_bancada_esd(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Bancada de Laboratório com Tapete ESD (1,20 × 0,80 × 0,70 m, origem Y = 0 na base dos pés):
    - 2 materiais justificados (§6.2): `bancada_madeira` (tampo + pés metálicos) e `bancada_tapete` (tapete azul ESD + borne)
    - Pontos: `ponto_placa_mae`, `ponto_fonte`, `ponto_monitor`, `ponto_aterramento`
    """
    cx = spec.caixa_esperada_m
    gap = 0.0001
    h_tampo = 0.032
    h_tapete = 0.003
    y_topo_esd = 0.800
    h_pes = y_topo_esd - h_tampo - h_tapete - gap * 2  # ~0.7648 m

    # Sub-malha 0: tampo de madeira + 4 pés metálicos + travessas (`bancada_madeira`)
    partes_mesa: list[trimesh.Trimesh] = [
        caixa_uv(
            (cx.x, h_tampo, cx.z),
            (0.0, h_pes + gap + h_tampo / 2.0, 0.0),
            0.02,
            0.98,
            0.02,
            0.68,
            eixo_u=0,
            eixo_v=2,
        )
    ]
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            partes_mesa.append(
                caixa_uv(
                    (0.045, h_pes, 0.045),
                    (sx * (cx.x / 2.0 - 0.055), h_pes / 2.0, sz * (cx.z / 2.0 - 0.055)),
                    0.04,
                    0.46,
                    0.75,
                    0.97,
                )
            )
    # Travessa traseira estrutural
    partes_mesa.append(
        caixa_uv(
            (cx.x - 0.16, 0.036, 0.024),
            (0.0, 0.24, -cx.z / 2.0 + 0.055),
            0.04,
            0.46,
            0.75,
            0.97,
        )
    )
    # Régua/caixa de tomadas técnica NBR 14136 na borda direita do tampo (2 tomadas + chave liga/desliga)
    y_tampo_topo = h_pes + gap + h_tampo
    h_regua = 0.024
    partes_mesa.append(
        caixa_uv(
            (0.068, h_regua, 0.120),
            (0.520, y_tampo_topo + gap + h_regua / 2.0, -0.020),
            0.04,
            0.46,
            0.75,
            0.97,
        )
    )
    # Dois módulos de tomada NBR 14136 (principal em Z=-0.032 alinhado a ponto_tomada, auxiliar em Z=+0.008)
    for tz in (-0.032, 0.008):
        partes_mesa.append(
            caixa_uv(
                (0.044, 0.002, 0.032),
                (0.520, y_tampo_topo + h_regua + 0.0012, tz),
                0.52,
                0.76,
                0.74,
                0.98,
                eixo_u=0,
                eixo_v=2,
            )
        )
    # Chave luminosa vermelha da régua de tomadas
    partes_mesa.append(
        caixa_uv(
            (0.018, 0.005, 0.014),
            (0.520, y_tampo_topo + h_regua + 0.0026, 0.030),
            0.80,
            0.96,
            0.74,
            0.98,
            eixo_u=0,
            eixo_v=2,
        )
    )
    malha_mesa = concatenar_com_uv(partes_mesa)

    # Sub-malha 1: tapete antiestático azul ESD + borne metálico de aterramento (`bancada_tapete`)
    y_tapete_centro = y_topo_esd - h_tapete / 2.0
    partes_tapete: list[trimesh.Trimesh] = [
        caixa_uv(
            (0.96, h_tapete, 0.54),
            (0.0, y_tapete_centro, 0.03),
            0.02,
            0.98,
            0.02,
            0.98,
            eixo_u=0,
            eixo_v=2,
        )
    ]
    p_terra = next(p for p in spec.pontos if p.nome == "ponto_aterramento").posicao_m
    partes_tapete.append(
        cilindro_uv(
            radius=0.009,
            height=0.004,
            centro=(p_terra[0], y_topo_esd - h_tapete + 0.002, p_terra[2]),
            u_min=0.04,
            u_max=0.20,
            v_gltf_topo=0.04,
            v_gltf_base=0.20,
            sections=12,
        )
    )
    malha_tapete = concatenar_com_uv(partes_tapete)

    tex_madeira, txt1 = gerar_atlas_bancada_madeira(tamanho=spec.textura_max_px)
    tex_tapete, txt2 = gerar_atlas_bancada_tapete(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("mesa_estrutura", malha_mesa, material_idx=0),
            SubMalhaExport("tapete_esd", malha_tapete, material_idx=1),
        ],
        textos_serigrafia=txt1 + txt2,
        materiais_specs=[
            MaterialAtlasSpec("bancada_madeira", tex_madeira, metallic=0.12, roughness=0.68),
            MaterialAtlasSpec("bancada_tapete", tex_tapete, metallic=0.05, roughness=0.78),
        ],
    )


def _construir_monitor_virtual(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Monitor Virtual de Bancada 24" 16:9 (0,56 × 0,42 × 0,18 m, origem no centro da base Y = 0):
    - 2 materiais (`D-07`): `monitor_corpo` e `monitor_tela`
    - Nó especial `tela` com UV 0..1 cobrindo toda a área útil 16:9 (0,531 × 0,299 m) para troca de textura POST/BIOS
    - Ponto traseiro `ponto_hdmi_monitor`
    """
    cx = spec.caixa_esperada_m
    gap = 0.0001
    partes_corpo: list[trimesh.Trimesh] = [
        # Base apoiada em Y = 0 (0,24 × 0,012 × 0,18 m)
        caixa_uv((0.24, 0.012, cx.z), (0.0, 0.006, 0.0), 0.04, 0.96, 0.54, 0.96),
        # Coluna vertical
        caixa_uv((0.052, 0.145, 0.028), (0.0, 0.012 + gap + 0.0725, -0.025), 0.04, 0.96, 0.54, 0.96),
        # Carcaça traseira do painel (Y in [0.095, 0.420] -> altura 0,325 m, largura 0,560 m)
        caixa_uv((cx.x, 0.325, 0.026), (0.0, 0.095 + 0.1625, -0.002), 0.04, 0.96, 0.04, 0.46),
        # 4 molduras frontais ao redor da área útil da tela
        caixa_uv((cx.x, 0.013, 0.006), (0.0, 0.420 - 0.0065, 0.0145), 0.04, 0.96, 0.04, 0.46),
        caixa_uv((cx.x, 0.013, 0.006), (0.0, 0.095 + 0.0065, 0.0145), 0.04, 0.96, 0.04, 0.46),
        caixa_uv((0.0145, 0.299, 0.006), (-cx.x / 2.0 + 0.00725, 0.2575, 0.0145), 0.04, 0.96, 0.04, 0.46),
        caixa_uv((0.0145, 0.299, 0.006), (cx.x / 2.0 - 0.00725, 0.2575, 0.0145), 0.04, 0.96, 0.04, 0.46),
    ]
    malha_corpo = concatenar_com_uv(partes_corpo)

    # Nó especial `tela` (0,531 × 0,299 m — 16:9 exato, UV [0..1] full-bleed para troca de textura)
    malha_tela = caixa_uv(
        (0.531, 0.299, 0.003),
        (0.0, 0.2575, 0.0130),
        0.0,
        1.0,
        0.0,
        1.0,
        eixo_u=0,
        eixo_v=1,
    )

    tex_corpo, txt1 = gerar_atlas_monitor_corpo(tamanho=spec.textura_max_px)
    tex_tela, txt2 = gerar_atlas_monitor_tela(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("monitor_corpo", malha_corpo, material_idx=0),
            SubMalhaExport("tela", malha_tela, material_idx=1),
        ],
        textos_serigrafia=txt1 + txt2,
        materiais_specs=[
            MaterialAtlasSpec("monitor_corpo", tex_corpo, metallic=0.18, roughness=0.45),
            MaterialAtlasSpec("monitor_tela", tex_tela, metallic=0.05, roughness=0.20),
        ],
    )


def _construir_pulseira_esd(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Pulseira Antiestática ESD (~0,30 × 0,03 × 0,08 m):
    - Origem (0, 0, 0) na garra jacaré (`ponto_aterramento`)
    - Cabo espiralado leve + banda azul ajustável com fecho metálico
    """
    partes: list[trimesh.Trimesh] = [
        # Garra jacaré metálica na origem (Y in [0.0, 0.012])
        caixa_uv((0.022, 0.010, 0.008), (0.0, 0.005, 0.0), 0.04, 0.46, 0.54, 0.96),
        caixa_uv((0.014, 0.006, 0.009), (0.014, 0.006, 0.0), 0.54, 0.96, 0.54, 0.96),
    ]

    # Cabo espiralado suave entre X = 0.020 e X = 0.215 (24 segmentos, ~400 tris)
    t = np.linspace(0.0, 1.0, 28)
    x_c = 0.022 + t * 0.195
    y_c = 0.014 + 0.008 * np.sin(t * 10.0 * np.pi)
    z_c = 0.008 * np.cos(t * 10.0 * np.pi)
    pts_cabo = np.column_stack([x_c, y_c, z_c])
    partes.append(tubo_curvo_uv(pts_cabo, 0.0022, 0.54, 0.96, 0.54, 0.96, secoes=6))

    # Banda azul da pulseira em anel octogonal apoiada em Y >= 0 (X ~ 0.255, diâmetro ~0.075 m)
    cx_b, cy_b, cz_b = 0.258, 0.015, 0.0
    n_seg = 12
    raio_b = 0.036
    for i in range(n_seg):
        a0 = i * (2.0 * np.pi / n_seg)
        a1 = (i + 1) * (2.0 * np.pi / n_seg)
        am = 0.5 * (a0 + a1)
        seg_len = 2.0 * raio_b * np.sin(np.pi / n_seg) * 0.96
        seg = trimesh.creation.box(extents=(0.004, 0.024, seg_len))
        seg.apply_translation((raio_b, 0.0, 0.0))
        seg.apply_transform(trimesh.transformations.rotation_matrix(am, [0, 1, 0]))
        seg.apply_translation((cx_b, cy_b, cz_b))
        partes.append(aplicar_uv_regiao_planar(seg, 0.04, 0.46, 0.04, 0.46))

    # Fecho plástico/resistor 1 MΩ sobre a banda
    partes.append(
        caixa_uv((0.014, 0.026, 0.022), (cx_b - raio_b - 0.004, cy_b, cz_b), 0.54, 0.96, 0.04, 0.46)
    )

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ferramenta(
        (29, 78, 216), (30, 41, 59), rotulo="ESD 1M OHM", tamanho=spec.textura_max_px
    )
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="pulseira_esd_principal",
    )


def _construir_chave_fenda(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Chave de Fenda Isolada (comprimento 0,20 m, cabo Ø 0,025 m, ponta 6 mm):
    - Origem (0, 0, 0) na ponta de fenda (`ponto_f_panel_power`)
    - Ponta de 6 mm toca simultaneamente ambos os pinos PWR_SW (espaçados em 2,54 mm)
    """
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Ponta chata de 6 mm × 1,2 mm (Y in [0.0, 0.012]) — Q3 aço
        caixa_uv((0.006, 0.012, 0.0012), (0.0, 0.006, 0.0), 0.04, 0.46, 0.54, 0.96),
        # Haste metálica cilíndrica (Y in [0.012, 0.106]) — Q3 aço
        cilindro_uv(0.0028, 0.094, (0.0, 0.012 + gap + 0.047, 0.0), 0.04, 0.46, 0.54, 0.96, sections=12),
        # Colar de isolamento (Y in [0.106, 0.118]) — Q2 azul
        cilindro_uv(0.0090, 0.012, (0.0, 0.112 + gap, 0.0), 0.54, 0.96, 0.04, 0.46, sections=14),
        # Cabo ergonômico amarelo isolado (Y in [0.118, 0.200], Ø 0,025 m) — Q1 amarelo
        cilindro_uv(0.0125, 0.082, (0.0, 0.159, 0.0), 0.04, 0.46, 0.04, 0.46, sections=14),
    ]
    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ferramenta(
        (234, 179, 8), (37, 99, 235), rotulo="1000V ESD", tamanho=spec.textura_max_px
    )
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="chave_fenda_principal",
    )


GERADORES_LOTE_D = {
    "bancada_esd": _construir_bancada_esd,
    "monitor_virtual": _construir_monitor_virtual,
    "pulseira_esd": _construir_pulseira_esd,
    "chave_fenda": _construir_chave_fenda,
}
