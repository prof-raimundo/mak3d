"""Lote V1 (M02 — Montagem completa no gabinete) do VIRTUHAR3D.

Gera todos os 9 assets normativos da V1 em escala real 1:1 (metros, Y-up, +Z frente),
com texturas WebP procedurais sem marcas registradas (AC-15), nós animáveis (AC-16)
e pontos de encaixe `ponto_*` alinhados milimetricamente à placa-mãe ATX LGA1151.
"""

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
from core.virtuhar3d.texturas import (
    gerar_atlas_cabo,
    gerar_atlas_cooler,
    gerar_atlas_gabinete,
    gerar_atlas_gpu,
    gerar_atlas_metal_hardware,
    gerar_atlas_ssd,
)


def _curva_bezier_cubica(
    p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray, passos: int = 12
) -> np.ndarray:
    ts = np.linspace(0.0, 1.0, passos)
    pts = []
    for t in ts:
        u = 1.0 - t
        pt = (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3
        pts.append(pt)
    return np.asarray(pts, dtype=np.float64)


def _construir_gabinete_atx(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Gabinete Mid-Tower ATX aberto (0,450 × 0,210 × 0,420 m, origem Y = 0 na base do chassi):
    - Bandeja interna ATX com 9 marcações de espaçadores (`ponto_espacadores`, `ponto_placa_mae`)
    - Parede traseira com janela de espelho I/O (`ponto_espelho_traseiro`)
    - Baia interna de fonte (`ponto_fonte`) e suporte 2,5" de SSD (`ponto_armazenamento`)
    - Nó animável `botao_power` na face frontal `+X` (AC-16)
    """
    cx = spec.caixa_esperada_m
    gap = 0.0001
    esp = 0.006
    h_parede = cx.y - esp - gap

    partes_chassi: list[trimesh.Trimesh] = [
        # Bandeja base (Y in [0, 0.006]) — Q2 bandeja interna ATX
        caixa_uv(
            (cx.x, esp, cx.z),
            (0.0, esp / 2.0, 0.0),
            0.52,
            0.98,
            0.02,
            0.48,
            eixo_u=0,
            eixo_v=2,
        ),
        # Parede traseira (-X) em dois blocos deixando vão para o espelho I/O
        caixa_uv(
            (esp, h_parede, 0.120),
            (-cx.x / 2.0 + esp / 2.0, esp + gap + h_parede / 2.0, -cx.z / 2.0 + 0.060),
            0.04,
            0.46,
            0.04,
            0.46,
        ),
        caixa_uv(
            (esp, h_parede, 0.140),
            (-cx.x / 2.0 + esp / 2.0, esp + gap + h_parede / 2.0, cx.z / 2.0 - 0.070),
            0.04,
            0.46,
            0.04,
            0.46,
        ),
        # Travessa superior da parede traseira acima do vão I/O (Y in [0.064, 0.210])
        caixa_uv(
            (esp, cx.y - 0.064, 0.159),
            (-cx.x / 2.0 + esp / 2.0, 0.064 + (cx.y - 0.064) / 2.0, -0.010),
            0.04,
            0.46,
            0.04,
            0.46,
        ),
        # Parede frontal (+X) — Q3 painel frontal escovado
        caixa_uv(
            (0.010, h_parede, cx.z),
            (cx.x / 2.0 - 0.005, esp + gap + h_parede / 2.0, 0.0),
            0.04,
            0.46,
            0.54,
            0.96,
        ),
        # Parede lateral traseira superior (-Z)
        caixa_uv(
            (cx.x - 0.018, h_parede, esp),
            (-0.002, esp + gap + h_parede / 2.0, -cx.z / 2.0 + esp / 2.0),
            0.04,
            0.46,
            0.04,
            0.46,
        ),
        # Parede lateral inferior (+Z) com altura reduzida para visibilidade na bancada
        caixa_uv(
            (cx.x - 0.018, 0.036, esp),
            (-0.002, esp + gap + 0.018, cx.z / 2.0 - esp / 2.0),
            0.04,
            0.46,
            0.04,
            0.46,
        ),
        # Suporte / baia 2,5" para SSD SATA (alinhada a ponto_armazenamento)
        caixa_uv(
            (0.078, 0.009, 0.108),
            (0.165, esp + gap + 0.0045, 0.105),
            0.54,
            0.96,
            0.04,
            0.46,
        ),
    ]

    malha_chassi = concatenar_com_uv(partes_chassi)

    # Nó animável `botao_power` na face frontal (+X) — Q4 ciano
    malha_botao = cilindro_uv(
        radius=0.009,
        height=0.006,
        centro=(0.0, 0.0, 0.0),
        u_min=0.54,
        u_max=0.96,
        v_gltf_topo=0.54,
        v_gltf_base=0.96,
        sections=16,
        eixo="x",
    )

    atlas, textos = gerar_atlas_gabinete(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("chassi", malha_chassi, pivo_m=(0.0, 0.0, 0.0)),
            SubMalhaExport("botao_power", malha_botao, pivo_m=(cx.x / 2.0 + 0.002, 0.165, 0.145)),
        ],
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="gabinete_atx_principal",
    )


def _construir_espelho_traseiro(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Espelho Traseiro ATX padrão Intel 2.2 (0,004 × 0,0445 × 0,15875 m):
    - Origem no centro da base inferior (Y = 0), `ponto_espelho_traseiro = [0, 0, 0]`
    """
    cx = spec.caixa_esperada_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Chapa externa metálica prateada
        caixa_uv((0.0022, cx.y, cx.z), (0.0, cx.y / 2.0, 0.0), 0.04, 0.46, 0.04, 0.46),
        # Moldura de encaixe interno
        caixa_uv(
            (0.0018, cx.y - 0.004, cx.z - 0.006),
            (0.0020 + gap, cx.y / 2.0, 0.0),
            0.54,
            0.96,
            0.04,
            0.46,
        ),
        # Representação dos recortes de portas traseiras (USB, HDMI, LAN, Áudio)
        caixa_uv((0.0006, 0.016, 0.022), (-0.0014, 0.022, -0.048), 0.04, 0.46, 0.54, 0.96),
        caixa_uv((0.0006, 0.028, 0.036), (-0.0014, 0.022, -0.005), 0.04, 0.46, 0.54, 0.96),
        caixa_uv((0.0006, 0.024, 0.022), (-0.0014, 0.020, 0.040), 0.04, 0.46, 0.54, 0.96),
    ]
    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_metal_hardware(
        (192, 200, 210), (156, 166, 178), rotulo="IO SHIELD", tamanho=spec.textura_max_px
    )
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="espelho_traseiro_principal",
    )


def _construir_espacadores_atx(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Kit de 9 Espaçadores Metálicos Hexagonais ATX (altura 6,5 mm, latão):
    - Distribuição padrão ATX compatível com `placa-mae-lga1151` (305 × 244 mm)
    """
    h = spec.caixa_esperada_m.y  # 0.0065 m
    partes: list[trimesh.Trimesh] = []
    for x in (-0.140, 0.0, 0.140):
        for z in (-0.108, 0.0, 0.108):
            partes.append(
                cilindro_uv(
                    radius=0.0032,
                    height=h,
                    centro=(x, h / 2.0, z),
                    u_min=0.04,
                    u_max=0.46,
                    v_gltf_topo=0.04,
                    v_gltf_base=0.46,
                    sections=6,
                )
            )
    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_metal_hardware(
        (216, 172, 46), (178, 134, 24), rotulo="M3 BRASS", tamanho=spec.textura_max_px
    )
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="espacadores_atx_principal",
    )


def _construir_cooler_torre_170mm(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Cooler Torre Alto 170 mm (distrator RN-04 para gabinete com limite de 160 mm):
    - Base de cobre + 4 heatpipes + 14 aletas em torre vertical atingindo exatos 170 mm
    - `ponto_soquete` em Y = -0.004 m (D-04) + `ponto_cpu_fan`
    - 2 nós nomeados: `dissipador` e `ventoinha` lateral animável (AC-16)
    """
    cx = spec.caixa_esperada_m
    gap = 0.00005
    partes_diss: list[trimesh.Trimesh] = [
        # Base de cobre (Y in [0, 0.012]) — Q3 cobre
        caixa_uv((0.044, 0.012, 0.044), (0.0, 0.006, 0.0), 0.04, 0.46, 0.54, 0.96),
    ]
    # 4 heatpipes verticais de cobre atravessando a torre até Y = 0.170 m
    for dz in (-0.030, -0.010, 0.010, 0.030):
        partes_diss.append(
            cilindro_uv(
                radius=0.0032,
                height=cx.y - 0.012 - gap,
                centro=(0.0, 0.012 + gap + (cx.y - 0.012 - gap) / 2.0, dz),
                u_min=0.04,
                u_max=0.46,
                v_gltf_topo=0.54,
                v_gltf_base=0.96,
                sections=10,
            )
        )
    # 14 aletas horizontais de alumínio (Y in [0.040, 0.165]) — Q1 alumínio
    for i in range(14):
        y_fin = 0.040 + i * 0.0095
        partes_diss.append(
            caixa_uv((0.068, 0.0022, 0.095), (0.0, y_fin, 0.0), 0.04, 0.46, 0.04, 0.46)
        )
    # Moldura lateral da ventoinha (+X)
    partes_diss.append(
        caixa_uv((0.006, 0.112, 0.095), (0.038, 0.104, 0.0), 0.54, 0.96, 0.04, 0.46)
    )
    malha_diss = concatenar_com_uv(partes_diss)

    # Nó animável `ventoinha` lateral (pivô em (0.052, 0.104, 0.0), giro em X)
    partes_fan: list[trimesh.Trimesh] = [
        cilindro_uv(0.016, 0.016, (0.0, 0.0, 0.0), 0.54, 0.96, 0.54, 0.96, sections=14, eixo="x")
    ]
    for i in range(7):
        ang = i * (2.0 * np.pi / 7.0)
        pa = trimesh.creation.box(extents=(0.0022, 0.034, 0.012))
        pa.apply_transform(trimesh.transformations.rotation_matrix(np.radians(22.0), [0, 1, 0]))
        pa.apply_translation((0.0, 0.030, 0.0))
        pa.apply_transform(trimesh.transformations.rotation_matrix(ang, [1, 0, 0]))
        partes_fan.append(aplicar_uv_regiao_planar(pa, 0.54, 0.96, 0.04, 0.46))
    malha_fan = concatenar_com_uv(partes_fan)

    atlas, textos = gerar_atlas_cooler(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("dissipador", malha_diss, pivo_m=(0.0, 0.0, 0.0)),
            SubMalhaExport("ventoinha", malha_fan, pivo_m=(0.052, 0.104, 0.0)),
        ],
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cooler_torre_170mm_principal",
    )


def _construir_ssd_sata_480gb(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    SSD 2,5\" SATA III 480 GB (69,85 × 7,0 × 100,0 mm — padrão SATA-IO 2.5\"):
    - Carcaça metálica fina + etiqueta superior Q1 + conector SATA (dados + energia) na face -Z
    """
    cx = spec.caixa_esperada_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Carcaça principal (Y in [0, 0.0062]) — Q2 alumínio escuro
        caixa_uv((cx.x, 0.0062, cx.z - 0.004), (0.0, 0.0031, 0.002), 0.54, 0.96, 0.04, 0.46),
        # Etiqueta superior (atinge Y = 0.0070) — Q1 azul técnico
        caixa_uv(
            (cx.x - 0.008, 0.00075, cx.z - 0.016),
            (0.0, 0.0062 + gap + 0.000375, 0.002),
            0.03,
            0.47,
            0.03,
            0.47,
            eixo_u=0,
            eixo_v=2,
        ),
        # Conector SATA energia + dados (-Z) — Q3 plástico + Q4 dourado
        caixa_uv((0.038, 0.0050, 0.004), (-0.004, 0.0025, -cx.z / 2.0 + 0.002), 0.04, 0.46, 0.54, 0.96),
        caixa_uv((0.034, 0.0014, 0.003), (-0.004, 0.0036, -cx.z / 2.0 + 0.0018), 0.54, 0.96, 0.54, 0.96),
    ]
    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ssd(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="ssd_sata_480gb_principal",
    )


def _construir_gpu_gtx_pcie(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Placa de Vídeo Dedicada PCIe x16 com 2 Ventoinhas (0,240 × 0,112 × 0,042 m):
    - Origem no barramento PCIe x16 (`ponto_pcie1 = [0, 0, 0]`)
    - Conector auxiliar PCIe 6 pinos no topo (`ponto_pcie_energia = [0.088, 0.112, 0.0]`)
    - 3 nós nomeados: `gpu_corpo`, `ventoinha_1`, `ventoinha_2` (AC-16)
    """
    cx = spec.caixa_esperada_m
    gap = 0.00008
    partes_corpo: list[trimesh.Trimesh] = [
        # Barramento de contatos dourados PCIe x16 (Y in [0, 0.010]) — Q4 ouro
        caixa_uv((0.089, 0.010, 0.0024), (0.0, 0.005, 0.0), 0.54, 0.96, 0.54, 0.96),
        # PCB + backplate superior (Y in [0.010, 0.112]) — Q1 stealth dark
        caixa_uv(
            (cx.x - 0.004, cx.y - 0.010 - gap, 0.004),
            (0.020, 0.010 + gap + (cx.y - 0.010 - gap) / 2.0, -0.014),
            0.03,
            0.47,
            0.03,
            0.47,
            eixo_u=0,
            eixo_v=1,
        ),
        # Bloco dissipador alumínio — Q2 alumínio
        caixa_uv((cx.x - 0.016, cx.y - 0.022, 0.022), (0.020, 0.062, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Carenagem frontal (+Z) — Q1 escuro
        caixa_uv((cx.x - 0.008, cx.y - 0.016, 0.008), (0.020, 0.062, 0.016), 0.04, 0.46, 0.04, 0.46),
        # Espelho metálico traseiro (-X) — Q2 alumínio
        caixa_uv((0.003, cx.y, cx.z), (-cx.x / 2.0 + 0.0215, cx.y / 2.0, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Conector auxiliar PCIe 6 pinos no topo — Q3 preto
        caixa_uv((0.016, 0.012, 0.012), (0.088, cx.y - 0.006, 0.0), 0.04, 0.46, 0.54, 0.96),
    ]
    malha_corpo = concatenar_com_uv(partes_corpo)

    def _criar_fan_gpu() -> trimesh.Trimesh:
        partes_f: list[trimesh.Trimesh] = [
            cilindro_uv(0.012, 0.006, (0.0, 0.0, 0.0), 0.04, 0.46, 0.54, 0.96, sections=12, eixo="z")
        ]
        for i in range(7):
            ang = i * (2.0 * np.pi / 7.0)
            pa = trimesh.creation.box(extents=(0.026, 0.010, 0.0020))
            pa.apply_transform(trimesh.transformations.rotation_matrix(np.radians(20.0), [1, 0, 0]))
            pa.apply_translation((0.024, 0.0, 0.0))
            pa.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
            partes_f.append(aplicar_uv_regiao_planar(pa, 0.04, 0.46, 0.54, 0.96))
        return concatenar_com_uv(partes_f)

    fan1 = _criar_fan_gpu()
    fan2 = _criar_fan_gpu()

    atlas, textos = gerar_atlas_gpu(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("gpu_corpo", malha_corpo, pivo_m=(0.0, 0.0, 0.0)),
            SubMalhaExport("ventoinha_1", fan1, pivo_m=(-0.030, 0.062, 0.0205)),
            SubMalhaExport("ventoinha_2", fan2, pivo_m=(0.072, 0.062, 0.0205)),
        ],
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="gpu_gtx_pcie_principal",
    )


def _construir_cabo_pcie_6p(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """Cabo de energia auxiliar PCIe 6 pinos (2×3) da GPU até a fonte."""
    p_dest = next(p for p in spec.pontos if p.nome == "ponto_saida_pcie").posicao_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        caixa_uv((0.016, 0.014, 0.012), (0.0, 0.007, 0.0), 0.54, 0.96, 0.04, 0.46),
        caixa_uv((0.016, 0.014, 0.012), (p_dest[0], p_dest[1] + 0.007, p_dest[2]), 0.54, 0.96, 0.04, 0.46),
    ]
    p0 = np.array([0.0, 0.014 + gap, 0.0])
    p1 = np.array([0.03, 0.055, 0.02])
    p2 = np.array([p_dest[0] - 0.03, p_dest[1] + 0.055, p_dest[2] - 0.02])
    p3 = np.array([p_dest[0], p_dest[1] + 0.014 + gap, p_dest[2]])
    curva = _curva_bezier_cubica(p0, p1, p2, p3, passos=14)
    partes.append(tubo_curvo_uv(curva, 0.0042, 0.04, 0.46, 0.04, 0.46, secoes=8))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((24, 28, 34), (249, 115, 22), "PCIE 6P", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_pcie_6p_principal",
    )


def _construir_cabo_sata_dados(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """Cabo plano vermelho de dados SATA III (7 pinos em L) interligando placa-mãe e SSD."""
    gap = 0.00005
    p_dest = (0.080, 0.004, 0.068)
    partes: list[trimesh.Trimesh] = [
        caixa_uv((0.014, 0.010, 0.016), (0.0, 0.005, 0.0), 0.54, 0.96, 0.04, 0.46),
        caixa_uv((0.014, 0.010, 0.016), (p_dest[0], p_dest[1] + 0.005, p_dest[2]), 0.54, 0.96, 0.04, 0.46),
    ]
    p0 = np.array([0.0, 0.010 + gap, 0.0])
    p1 = np.array([0.028, 0.036, 0.012])
    p2 = np.array([p_dest[0] - 0.024, p_dest[1] + 0.036, p_dest[2] - 0.012])
    p3 = np.array([p_dest[0], p_dest[1] + 0.010 + gap, p_dest[2]])
    curva = _curva_bezier_cubica(p0, p1, p2, p3, passos=14)
    partes.append(tubo_curvo_uv(curva, 0.0032, 0.04, 0.46, 0.04, 0.46, secoes=8))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((185, 28, 28), (24, 28, 34), "SATA III", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_sata_dados_principal",
    )


def _construir_cabo_painel_frontal(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """Chicote do botão Power (PWR_SW, 2 pinos 2,54 mm) do painel frontal ao cabeçalho F_PANEL."""
    gap = 0.00005
    p_dest = (0.160, 0.145, 0.040)
    partes: list[trimesh.Trimesh] = [
        caixa_uv((0.006, 0.012, 0.003), (0.0, 0.006, 0.0), 0.54, 0.96, 0.04, 0.46),
        caixa_uv((0.008, 0.010, 0.008), (p_dest[0], p_dest[1], p_dest[2]), 0.54, 0.96, 0.04, 0.46),
    ]
    p0 = np.array([0.0, 0.012 + gap, 0.0])
    p1 = np.array([0.055, 0.050, 0.015])
    p2 = np.array([p_dest[0] - 0.030, p_dest[1] - 0.025, p_dest[2]])
    p3 = np.array([p_dest[0], p_dest[1], p_dest[2]])
    curva = _curva_bezier_cubica(p0, p1, p2, p3, passos=14)
    partes.append(tubo_curvo_uv(curva, 0.0024, 0.04, 0.46, 0.04, 0.46, secoes=6))

    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_cabo((22, 163, 74), (241, 245, 249), "PWR_SW", spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="cabo_painel_frontal_principal",
    )


def _construir_fan_120mm(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Ventoinha Exaustora de Gabinete 120 mm PWM (0,025 × 0,120 × 0,120 m — V4 Airflow):
    - Origem no centro da base inferior (Y = 0), eixo X = espessura/fluxo de ar (-X exaustão)
    - 2 nós nomeados: `moldura` e `ventoinha` (pivô central em (0, 0.060, 0), giro livre em X — AC-16)
    """
    cx = spec.caixa_esperada_m
    esp_borda = 0.008
    partes_moldura: list[trimesh.Trimesh] = [
        # Base inferior e topo da moldura 120 × 120 × 25 mm
        caixa_uv((cx.x, esp_borda, cx.z), (0.0, esp_borda / 2.0, 0.0), 0.54, 0.96, 0.04, 0.46),
        caixa_uv(
            (cx.x, esp_borda, cx.z),
            (0.0, cx.y - esp_borda / 2.0, 0.0),
            0.54,
            0.96,
            0.04,
            0.46,
        ),
        # Laterais -Z e +Z
        caixa_uv(
            (cx.x, cx.y - 2 * esp_borda, esp_borda),
            (0.0, cx.y / 2.0, -cx.z / 2.0 + esp_borda / 2.0),
            0.54,
            0.96,
            0.04,
            0.46,
        ),
        caixa_uv(
            (cx.x, cx.y - 2 * esp_borda, esp_borda),
            (0.0, cx.y / 2.0, cx.z / 2.0 - esp_borda / 2.0),
            0.54,
            0.96,
            0.04,
            0.46,
        ),
        # Hastes traseiras de suporte do motor (-X) indicando lado de exaustão
        caixa_uv((0.003, cx.y - 0.018, 0.005), (-cx.x / 2.0 + 0.0025, cx.y / 2.0, 0.0), 0.54, 0.96, 0.04, 0.46),
        caixa_uv((0.003, 0.005, cx.z - 0.018), (-cx.x / 2.0 + 0.0025, cx.y / 2.0, 0.0), 0.54, 0.96, 0.04, 0.46),
    ]
    malha_moldura = concatenar_com_uv(partes_moldura)

    # Nó animável `ventoinha` centrado em (0, 0.060, 0), giro em X
    partes_fan: list[trimesh.Trimesh] = [
        cilindro_uv(0.018, 0.016, (0.0, 0.0, 0.0), 0.54, 0.96, 0.54, 0.96, sections=14, eixo="x")
    ]
    for i in range(7):
        ang = i * (2.0 * np.pi / 7.0)
        pa = trimesh.creation.box(extents=(0.0024, 0.036, 0.015))
        pa.apply_transform(trimesh.transformations.rotation_matrix(np.radians(24.0), [0, 1, 0]))
        pa.apply_translation((0.0, 0.033, 0.0))
        pa.apply_transform(trimesh.transformations.rotation_matrix(ang, [1, 0, 0]))
        partes_fan.append(aplicar_uv_regiao_planar(pa, 0.04, 0.46, 0.04, 0.46))
    malha_fan = concatenar_com_uv(partes_fan)

    atlas, textos = gerar_atlas_cooler(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("moldura", malha_moldura, pivo_m=(0.0, 0.0, 0.0)),
            SubMalhaExport("ventoinha", malha_fan, pivo_m=(0.0, cx.y / 2.0, 0.0)),
        ],
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="fan_120mm_principal",
    )


def _construir_pendrive_usb(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Pendrive USB 3.0 Técnico 32 GB (0,058 × 0,010 × 0,019 m — V4 BIOS Flash & Live ISO):
    - Origem na ponta do conector USB-A (X = 0, Y = 0), estendendo-se para -X
    """
    cx = spec.caixa_esperada_m
    gap = 0.00005
    partes: list[trimesh.Trimesh] = [
        # Conector metálico USB-A (X in [-0.013, 0.0]) — Q2 alumínio
        caixa_uv((0.013, 0.0050, 0.0120), (-0.0065, 0.0050, 0.0), 0.54, 0.96, 0.04, 0.46),
        # Corpo principal azul técnico (X in [-0.058, -0.013]) — Q1 azul
        caixa_uv(
            (cx.x - 0.013 - gap, cx.y, cx.z),
            (-0.013 - gap - (cx.x - 0.013 - gap) / 2.0, cx.y / 2.0, 0.0),
            0.03,
            0.47,
            0.03,
            0.47,
            eixo_u=0,
            eixo_v=2,
        ),
    ]
    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ssd(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="pendrive_usb_principal",
    )


def _construir_placa_diagnostico_post(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Placa de Diagnóstico POST PCIe com display hexadecimal 2 dígitos (0,088 × 0,062 × 0,012 m — V5 Aula 64):
    - Origem na base do conector PCIe (Y = 0), estendendo-se para +Y
    - Sub-malha `display_hex` animável/emissiva para leitura de códigos POST (00, C1, 2E, D0, AA)
    """
    cx = spec.caixa_esperada_m
    gap = 0.0001
    partes_pcb: list[trimesh.Trimesh] = [
        # Borda de contatos dourados PCIe (Y in [0, 0.008])
        caixa_uv((0.040, 0.008, 0.0022), (0.0, 0.004, 0.0), 0.04, 0.46, 0.54, 0.96),
        # PCB principal da placa POST (Y in [0.008, 0.062])
        caixa_uv(
            (cx.x, cx.y - 0.008 - gap, 0.0032),
            (0.0, 0.008 + gap + (cx.y - 0.008 - gap) / 2.0, -0.0024),
            0.03,
            0.47,
            0.03,
            0.47,
            eixo_u=0,
            eixo_v=1,
        ),
        # Controlador LPC/PCIe e micro-buzzer lateral
        caixa_uv((0.018, 0.018, 0.0040), (-0.022, 0.036, 0.0012), 0.54, 0.96, 0.04, 0.46),
        cilindro_uv(0.006, 0.005, (-0.026, 0.018, 0.0016), 0.54, 0.96, 0.54, 0.96, sections=12, eixo="z"),
    ]
    malha_pcb = concatenar_com_uv(partes_pcb)

    # Display 7 segmentos duplo (Z até +0.008 -> largura total Z = 0.012 m)
    malha_display = caixa_uv((0.028, 0.018, 0.0060), (0.0, 0.0, 0.0), 0.54, 0.96, 0.54, 0.96)
    atlas, textos = gerar_atlas_gpu(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=[
            SubMalhaExport("placa_post", malha_pcb, pivo_m=(0.0, 0.0, 0.0)),
            SubMalhaExport("display_hex", malha_display, pivo_m=(0.018, 0.038, 0.005)),
        ],
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="placa_diagnostico_post_principal",
    )


def _construir_bateria_cr2032(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Bateria de Lítio CMOS CR2032 3V (Ø 20 mm × 3,2 mm — IEC 60086 — V5 Aulas 63 e 65):
    - Origem na face inferior (polo negativo, Y = 0)
    """
    cx = spec.caixa_esperada_m
    malha = cilindro_uv(
        cx.x / 2.0,
        cx.y,
        (0.0, cx.y / 2.0, 0.0),
        0.54,
        0.96,
        0.04,
        0.46,
        sections=20,
        eixo="y",
    )
    atlas, textos = gerar_atlas_metal_hardware(
        (212, 218, 226), (168, 176, 188), rotulo="CR2032 3V", tamanho=spec.textura_max_px
    )
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="bateria_cr2032_principal",
    )


def _construir_multimetro_digital(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Multímetro Digital de Bancada (0,074 × 0,032 × 0,138 m — V5 Aula 65):
    - Deitado sobre o tapete ESD (Y = 0 na base), com visor LCD, chave seletora rotativa e bornes
    """
    cx = spec.caixa_esperada_m
    partes: list[trimesh.Trimesh] = [
        # Corpo principal amarelo técnico (Y in [0, 0.026])
        caixa_uv((cx.x, 0.026, cx.z), (0.0, 0.013, 0.0), 0.04, 0.46, 0.04, 0.46, eixo_u=0, eixo_v=2),
        # Visor LCD superior (Y in [0.026, 0.030])
        caixa_uv((0.054, 0.004, 0.034), (0.0, 0.028, -0.040), 0.54, 0.96, 0.04, 0.46),
        # Chave rotativa seletora DCV/Ω (Y in [0.026, 0.032])
        cilindro_uv(0.021, 0.006, (0.0, 0.029, 0.010), 0.54, 0.96, 0.54, 0.96, sections=16, eixo="y"),
        # Bornes das pontas de prova (10A / COM / VΩmA)
        cilindro_uv(0.0045, 0.003, (-0.018, 0.0275, 0.052), 0.54, 0.96, 0.54, 0.96, sections=10, eixo="y"),
        cilindro_uv(0.0045, 0.003, (0.0, 0.0275, 0.052), 0.54, 0.96, 0.54, 0.96, sections=10, eixo="y"),
        cilindro_uv(0.0045, 0.003, (0.018, 0.0275, 0.052), 0.54, 0.96, 0.54, 0.96, sections=10, eixo="y"),
    ]
    malha = concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_metal_hardware(
        (226, 178, 28), (36, 42, 52), rotulo="DCV 20V", tamanho=spec.textura_max_px
    )
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="multimetro_digital_principal",
    )


GERADORES_LOTE_V1 = {
    "gabinete_atx": _construir_gabinete_atx,
    "espelho_traseiro": _construir_espelho_traseiro,
    "espacadores_atx": _construir_espacadores_atx,
    "cooler_torre_170mm": _construir_cooler_torre_170mm,
    "ssd_sata_480gb": _construir_ssd_sata_480gb,
    "gpu_gtx_pcie": _construir_gpu_gtx_pcie,
    "cabo_pcie_6p": _construir_cabo_pcie_6p,
    "cabo_sata_dados": _construir_cabo_sata_dados,
    "cabo_painel_frontal": _construir_cabo_painel_frontal,
    "fan_120mm": _construir_fan_120mm,
    "pendrive_usb": _construir_pendrive_usb,
    "placa_diagnostico_post": _construir_placa_diagnostico_post,
    "bateria_cr2032": _construir_bateria_cr2032,
    "multimetro_digital": _construir_multimetro_digital,
}
