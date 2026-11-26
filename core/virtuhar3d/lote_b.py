"""Lote B do MVP VIRTUHAR3D: CPUs (LGA1151 e AM4), Cooler Box (com ventoinha animável), Seringa e Gota de Pasta Térmica."""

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
    subtrair_csg,
    tubo_curvo_uv,
)
from core.virtuhar3d.texturas import (
    gerar_atlas_cooler,
    gerar_atlas_cpu,
    gerar_atlas_ferramenta,
)


def _construir_cpu_lga1151(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Processador LGA1151 (37,5 × 4,0 × 37,5 mm — altura instalada padronizada D-04):
    - Substrato PCB com 2 entalhes laterais CSG característicos do LGA1151
    - Contatos dourados inferiores (Q3) + IHS metálico superior com triângulo dourado (Q1)
    """
    cx = spec.caixa_esperada_m
    gap = 0.00004
    h_sub = 0.0012
    h_ihs = cx.y - h_sub - gap

    # Base de contatos inferior (Q3: pads dourados LGA) + corpo do substrato com 2 entalhes laterais
    sub = trimesh.creation.box(extents=(cx.x, h_sub, cx.z))
    sub.apply_translation((0.0, h_sub / 2.0, 0.0))
    for sinal_x in (-1.0, 1.0):
        entalhe = trimesh.creation.box(extents=(0.0022, h_sub * 3.0, 0.0026))
        entalhe.apply_translation((sinal_x * (cx.x / 2.0), h_sub / 2.0, -0.0075))
        sub = subtrair_csg(sub, entalhe)
    sub_uv = aplicar_uv_regiao_planar(
        sub, u_min=0.03, u_max=0.47, v_gltf_topo=0.53, v_gltf_base=0.97, eixo_u=0, eixo_v=2
    )

    # IHS metálico superior com bordas escalonadas (Q1: serigrafia genérica + triângulo dourado)
    ihs = caixa_uv(
        (0.0305, h_ihs, 0.0305),
        (0.0, h_sub + gap + h_ihs / 2.0, 0.0),
        0.03,
        0.47,
        0.03,
        0.47,
        eixo_u=0,
        eixo_v=2,
    )

    malha = concatenar_com_uv([sub_uv, ihs])
    atlas, textos = gerar_atlas_cpu("LGA1151", tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cpu_lga1151_principal",
    )


def _construir_cpu_am4(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Processador AM4 (40,0 × 4,5 × 40,0 mm — incompatível com LGA1151, RN-01):
    - Substrato maior (40×40 mm) com canto chanfrado Pino 1 e pinos PGA na textura inferior (Q3)
    - IHS mais largo característico do formato AM4
    """
    cx = spec.caixa_esperada_m
    gap = 0.00004
    h_sub = 0.0014
    h_ihs = cx.y - h_sub - gap

    sub = trimesh.creation.box(extents=(cx.x, h_sub, cx.z))
    sub.apply_translation((0.0, h_sub / 2.0, 0.0))
    # Chanfro no canto Pino 1 (-X, +Z)
    chanfro = trimesh.creation.box(extents=(0.006, h_sub * 3.0, 0.006))
    chanfro.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 4.0, [0, 1, 0]))
    chanfro.apply_translation((-cx.x / 2.0, h_sub / 2.0, cx.z / 2.0))
    sub = subtrair_csg(sub, chanfro)
    sub_uv = aplicar_uv_regiao_planar(
        sub, u_min=0.03, u_max=0.47, v_gltf_topo=0.53, v_gltf_base=0.97, eixo_u=0, eixo_v=2
    )

    ihs = caixa_uv(
        (0.0345, h_ihs, 0.0345),
        (0.0, h_sub + gap + h_ihs / 2.0, 0.0),
        0.03,
        0.47,
        0.03,
        0.47,
        eixo_u=0,
        eixo_v=2,
    )

    malha = concatenar_com_uv([sub_uv, ihs])
    atlas, textos = gerar_atlas_cpu("AM4", tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cpu_am4_principal",
    )


def _construir_cooler_lga1151(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Cooler Box PWM LGA1151 (95 × 65 × 95 mm):
    - Origem (0, 0, 0) no centro da placa de cobre inferior
    - `ponto_soquete` a Y = -0.004 m (D-04: assenta sobre CPU de 4 mm)
    - 2 nós nomeados: `dissipador` (base cobre + 16 aletas + 4 presilhas 75×75 mm + cabo PWM)
      e `ventoinha` (pivô no centro (0, 0.052, 0), giro livre em Y — AC-16)
    """
    cx = spec.caixa_esperada_m
    gap = 0.00005
    partes_diss: list[trimesh.Trimesh] = []

    # 1. Base circular de cobre (Y in [0.0, 0.006]) — Q3 cobre
    partes_diss.append(
        cilindro_uv(
            radius=0.019,
            height=0.006,
            centro=(0.0, 0.003, 0.0),
            u_min=0.04,
            u_max=0.46,
            v_gltf_topo=0.54,
            v_gltf_base=0.96,
            sections=16,
        )
    )

    # 2. Núcleo de alumínio + 16 aletas radiais — Q1 alumínio
    partes_diss.append(
        cilindro_uv(
            radius=0.017,
            height=0.036,
            centro=(0.0, 0.006 + gap + 0.018, 0.0),
            u_min=0.04,
            u_max=0.46,
            v_gltf_topo=0.04,
            v_gltf_base=0.46,
            sections=16,
        )
    )
    for i in range(16):
        ang = i * (2.0 * np.pi / 16.0)
        aleta = trimesh.creation.box(extents=(0.026, 0.036, 0.0022))
        aleta.apply_translation((0.0305, 0.0241, 0.0))
        aleta.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 1, 0]))
        partes_diss.append(
            aplicar_uv_regiao_planar(
                aleta, u_min=0.04, u_max=0.46, v_gltf_topo=0.04, v_gltf_base=0.46, eixo_u=0, eixo_v=1
            )
        )

    # 3. 4 hastes de fixação LGA1151 no quadrado exato de 75 × 75 mm (±0.0375 m) — Q2 plástico
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            partes_diss.append(
                cilindro_uv(
                    radius=0.0042,
                    height=0.046,
                    centro=(sx * 0.0375, 0.023 + gap, sz * 0.0375),
                    u_min=0.54,
                    u_max=0.96,
                    v_gltf_topo=0.04,
                    v_gltf_base=0.46,
                    sections=10,
                )
            )
            # Braço conectando o pino ao anel superior
            braco = trimesh.creation.box(extents=(0.018, 0.004, 0.008))
            ang_b = np.arctan2(sz, sx)
            braco.apply_translation((0.042, 0.043, 0.0))
            braco.apply_transform(trimesh.transformations.rotation_matrix(-ang_b, [0, 1, 0]))
            partes_diss.append(
                aplicar_uv_regiao_planar(
                    braco, u_min=0.54, u_max=0.96, v_gltf_topo=0.04, v_gltf_base=0.46
                )
            )

    # 4. Aro protetor superior da ventoinha (4 segmentos formando moldura 95 × 95 mm até Y = 0.065 m)
    y_aro = cx.y - 0.011
    for dx, dz, ex, ez in (
        (0.0, 0.0445, 0.095, 0.006),
        (0.0, -0.0445, 0.095, 0.006),
        (0.0445, 0.0, 0.006, 0.083),
        (-0.0445, 0.0, 0.006, 0.083),
    ):
        partes_diss.append(
            caixa_uv((ex, 0.022, ez), (dx, y_aro, dz), 0.54, 0.96, 0.04, 0.46)
        )

    # 5. Cabo curto rígido PWM até `ponto_cpu_fan`
    ponto_fan = next((p for p in spec.pontos if p.nome == "ponto_cpu_fan"), None)
    if ponto_fan is not None:
        fx, fy, fz = ponto_fan.posicao_m
        curva = np.array(
            [
                [0.038, 0.044, -0.030],
                [0.046, 0.036, -0.045],
                [fx, 0.022, (fz - 0.045) * 0.5],
                [fx, max(0.006, fy + 0.004), fz],
            ],
            dtype=np.float64,
        )
        partes_diss.append(tubo_curvo_uv(curva, 0.0022, 0.54, 0.96, 0.04, 0.46, secoes=6))
        partes_diss.append(
            caixa_uv(
                (0.010, 0.007, 0.005),
                (fx, max(0.0035, fy + 0.0035), fz),
                0.54,
                0.96,
                0.04,
                0.46,
            )
        )

    malha_dissipador = concatenar_com_uv(partes_diss)

    # 6. Nó animável `ventoinha` centrado no pivô (0, 0.054, 0) — giro limpo em Y (AC-16)
    partes_fan: list[trimesh.Trimesh] = [
        cilindro_uv(
            radius=0.015,
            height=0.014,
            centro=(0.0, 0.0, 0.0),
            u_min=0.54,
            u_max=0.96,
            v_gltf_topo=0.54,
            v_gltf_base=0.96,
            sections=14,
        )
    ]
    for i in range(7):
        ang = i * (2.0 * np.pi / 7.0)
        pa = trimesh.creation.box(extents=(0.026, 0.0020, 0.012))
        pa.apply_transform(trimesh.transformations.rotation_matrix(np.radians(24.0), [1, 0, 0]))
        pa.apply_translation((0.027, 0.0, 0.0))
        pa.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 1, 0]))
        partes_fan.append(
            aplicar_uv_regiao_planar(
                pa, u_min=0.54, u_max=0.96, v_gltf_topo=0.04, v_gltf_base=0.46
            )
        )
    malha_ventoinha = concatenar_com_uv(partes_fan)

    atlas, textos = gerar_atlas_cooler(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("dissipador", malha_dissipador, pivo_m=(0.0, 0.0, 0.0)),
            SubMalhaExport("ventoinha", malha_ventoinha, pivo_m=(0.0, 0.054, 0.0)),
        ],
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cooler_lga1151_principal",
    )


def _construir_pasta_termica(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Seringa de Pasta Térmica (0,022 × 0,100 × 0,016 m):
    - Origem (0, 0, 0) na ponta do bico (`ponto_soquete`)
    - Eixo +Y do bico para o êmbolo
    """
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Bico fino (Y in [0.0, 0.015])
        cilindro_uv(0.0022, 0.015, (0.0, 0.0075, 0.0), 0.54, 0.96, 0.54, 0.96, sections=12),
        # Corpo graduado da seringa (Y in [0.015, 0.072])
        cilindro_uv(0.0070, 0.057, (0.0, 0.015 + gap + 0.0285, 0.0), 0.04, 0.46, 0.04, 0.46, sections=16),
        # Aba de apoio para dedos (Y ~ 0.073)
        caixa_uv((0.022, 0.0025, 0.016), (0.0, 0.0735, 0.0), 0.04, 0.46, 0.54, 0.96),
        # Haste do êmbolo (Y in [0.075, 0.097])
        cilindro_uv(0.0038, 0.022, (0.0, 0.086, 0.0), 0.54, 0.96, 0.04, 0.46, sections=12),
        # Botão superior do êmbolo (até Y = 0.100 m)
        cilindro_uv(0.0068, 0.0030, (0.0, 0.0985, 0.0), 0.54, 0.96, 0.04, 0.46, sections=14),
    ]
    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ferramenta(
        (56, 132, 188), (168, 176, 186), rotulo="THERMAL PASTE", tamanho=spec.textura_max_px
    )
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="pasta_termica_principal",
    )


def _construir_pasta_gota(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Auxiliar `pasta-gota` (D-09):
    - Calota achatada cinza de 4 mm de diâmetro × 1,8 mm de altura, <= 200 triângulos
    - Origem no centro da face inferior (Y = 0), sem pontos de encaixe
    """
    esfera = trimesh.creation.icosphere(subdivisions=1, radius=0.0020)
    verts = esfera.vertices.copy()
    # Achata hemisfério inferior em Y = 0 para formar calota apoiada na CPU
    verts[:, 1] = np.where(verts[:, 1] < 0.0, 0.0, verts[:, 1] * 0.90)
    gota = trimesh.Trimesh(vertices=verts, faces=esfera.faces, process=True)
    gota.fix_normals()
    gota_uv = aplicar_uv_regiao_planar(gota, 0.06, 0.44, 0.54, 0.94, eixo_u=0, eixo_v=2)

    atlas, textos = gerar_atlas_ferramenta(
        (142, 148, 156), (120, 126, 134), rotulo="PASTA", tamanho=spec.textura_max_px
    )
    return ResultadoConstrucaoAsset(
        malha=gota_uv,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="pasta_gota_material",
    )


GERADORES_LOTE_B = {
    "cpu_lga1151": _construir_cpu_lga1151,
    "cpu_am4": _construir_cpu_am4,
    "cooler_lga1151": _construir_cooler_lga1151,
    "pasta_termica": _construir_pasta_termica,
    "pasta_gota": _construir_pasta_gota,
}
