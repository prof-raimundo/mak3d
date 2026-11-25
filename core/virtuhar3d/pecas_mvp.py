"""Geradores geométricos normativos (metros, Y-up, +Z frente) da Fatia Vertical VIRTUHAR3D.

Cada gerador produz:
- Malha sólida (`watertight`) já em metros com escala (1, 1, 1)
- UVs mapeados para um único atlas WebP (`materiaisMax = 1`)
- Lista de textos de serigrafia usados (para auditoria AC-15)
"""

from dataclasses import dataclass
from typing import Callable

import numpy as np
from PIL import Image
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

from core.virtuhar3d.manifesto import AssetSpec
from core.virtuhar3d.texturas import gerar_atlas_placa_mae, gerar_atlas_ram


@dataclass
class ResultadoConstrucaoAsset:
    malha: trimesh.Trimesh
    textura_atlas: Image.Image
    textos_serigrafia: list[str]
    material_nome: str


def _aplicar_uv_regiao_planar(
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
    # t_v = 0 corresponde à base geométrica (menor coordenada); t_v = 1 ao topo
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


def _caixa_uv(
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
    return _aplicar_uv_regiao_planar(
        caixa,
        u_min=u_min,
        u_max=u_max,
        v_gltf_topo=v_gltf_topo,
        v_gltf_base=v_gltf_base,
        eixo_u=eixo_u,
        eixo_v=eixo_v,
    )


def _concatenar_com_uv(partes: list[trimesh.Trimesh]) -> trimesh.Trimesh:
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


def _subtrair_csg(base: trimesh.Trimesh, corte: trimesh.Trimesh) -> trimesh.Trimesh:
    res = trimesh.boolean.difference([base, corte], engine="manifold")
    if isinstance(res, trimesh.Scene):
        res = trimesh.util.concatenate(list(res.geometry.values()))
    res.fix_normals()
    return res


def _construir_placa_mae_minima(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Placa-mãe ATX LGA1151 mínima da Fatia Vertical (seção 11.2):
    - PCB ATX real 305 × 1,6 × 244 mm com face inferior em Y = 0
    - 2 slots DIMM DDR4 completos com chave física MO-309 em `ponto_ram1` e `ponto_ram2`
    - Moldura do soquete LGA1151 em `ponto_soquete` + blocos de referência nos demais conectores
    """
    esp_pcb = 0.0016
    cx = spec.caixa_esperada_m
    partes: list[trimesh.Trimesh] = []

    # Quadrantes do atlas 1024x1024:
    # Q1 PCB: u [0.02..0.48], v [0.02..0.48]
    # Q2 Metal: u [0.52..0.98], v [0.02..0.48]
    # Q3 Plástico escuro: u [0.02..0.48], v [0.52..0.98]
    # Q4 Contatos dourados: u [0.52..0.98], v [0.52..0.98]

    # 1. PCB ATX base (Y in [0.0, 0.0016])
    partes.append(
        _caixa_uv(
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

    # 2. Soquete LGA1151 (base até Y = 0.0056 + moldura metálica de retenção)
    sx, sy, sz = pontos_map["ponto_soquete"]
    h_base_soq = sy - esp_pcb  # 0.004 m
    partes.append(
        _caixa_uv(
            (0.044, h_base_soq - 0.00005, 0.044),
            (sx, esp_pcb + 0.00005 + (h_base_soq - 0.00005) / 2.0, sz),
            0.52,
            0.98,
            0.52,
            0.98,
        )
    )
    # 4 bordas metálicas ao redor do soquete
    borda_h = 0.0026
    borda_y = sy + 0.00005 + borda_h / 2.0
    for dx, dz, ex, ez in (
        (-0.0235, 0.0, 0.003, 0.050),
        (0.0235, 0.0, 0.003, 0.050),
        (0.0, -0.0235, 0.044, 0.003),
        (0.0, 0.0235, 0.044, 0.003),
    ):
        partes.append(
            _caixa_uv((ex, borda_h, ez), (sx + dx, borda_y, sz + dz), 0.54, 0.96, 0.04, 0.46)
        )

    # 3. 2 Slots DIMM DDR4 (`ponto_ram1`, `ponto_ram2`) com chave física MO-309 (+0.002075 m em Z)
    # Altura máxima nas travas laterais = 0.0196 m (exatamente caixaEsperadaM.y)
    for nome_slot in ("ponto_ram1", "ponto_ram2"):
        rx, ry, rz = pontos_map[nome_slot]
        h_leito = ry - esp_pcb  # 0.004 m
        # Leito inferior do slot sob os contatos dourados
        partes.append(
            _caixa_uv(
                (0.0086, h_leito - 0.00005, 0.143),
                (rx, esp_pcb + 0.00005 + (h_leito - 0.00005) / 2.0, rz),
                0.04,
                0.46,
                0.54,
                0.96,
            )
        )
        # Paredes laterais esquerda e direita (deixando canal central de 2,4 mm para PCB de 1,4 mm)
        h_parede = 0.0068
        y_parede = ry + 0.00005 + h_parede / 2.0
        for sinal_x in (-1.0, 1.0):
            partes.append(
                _caixa_uv(
                    (0.0026, h_parede, 0.136),
                    (rx + sinal_x * 0.0026, y_parede, rz),
                    0.04,
                    0.46,
                    0.54,
                    0.96,
                )
            )
        # Travas de extremidade atingindo Y = 0.0196 m
        h_trava = cx.y - (ry + 0.00005)  # 0.01395 m
        y_trava = ry + 0.00005 + h_trava / 2.0
        for sinal_z in (-1.0, 1.0):
            partes.append(
                _caixa_uv(
                    (0.0086, h_trava, 0.0042),
                    (rx, y_trava, rz + sinal_z * 0.0695),
                    0.54,
                    0.96,
                    0.04,
                    0.46,
                )
            )
        # Ponte física de chaveamento DDR4 (JEDEC MO-309: z_local = +0.002075 m)
        partes.append(
            _caixa_uv(
                (0.0022, 0.0032, 0.0012),
                (rx, ry + 0.00005 + 0.0016, rz + 0.002075),
                0.04,
                0.46,
                0.54,
                0.96,
            )
        )

    # 4. Conectores de referência nos demais pontos declarados (todos <= 0.016 m de altura)
    # PCIe x16
    px, py, pz = pontos_map["ponto_pcie1"]
    partes.append(
        _caixa_uv(
            (0.089, 0.009, 0.0085),
            (px, esp_pcb + 0.00005 + 0.0045, pz),
            0.04,
            0.46,
            0.54,
            0.96,
        )
    )
    # ATX 24 pinos
    ax, ay, az = pontos_map["ponto_24pinos"]
    partes.append(
        _caixa_uv(
            (0.010, 0.012, 0.052),
            (ax, esp_pcb + 0.00005 + 0.006, az),
            0.04,
            0.46,
            0.54,
            0.96,
        )
    )
    # EPS 8 pinos
    ex_p, ey_p, ez_p = pontos_map["ponto_eps"]
    partes.append(
        _caixa_uv(
            (0.018, 0.012, 0.010),
            (ex_p, esp_pcb + 0.00005 + 0.006, ez_p),
            0.04,
            0.46,
            0.54,
            0.96,
        )
    )
    # CPU_FAN 4 pinos
    fx, fy, fz = pontos_map["ponto_cpu_fan"]
    partes.append(
        _caixa_uv(
            (0.011, 0.008, 0.006),
            (fx, esp_pcb + 0.00005 + 0.004, fz),
            0.54,
            0.96,
            0.54,
            0.96,
        )
    )
    # F_PANEL (PWR_SW)
    fpx, fpy, fpz = pontos_map["ponto_f_panel_power"]
    partes.append(
        _caixa_uv(
            (0.014, 0.007, 0.007),
            (fpx, esp_pcb + 0.00005 + 0.0035, fpz),
            0.54,
            0.96,
            0.54,
            0.96,
        )
    )
    # Bloco traseiro HDMI I/O (encostado na borda -X = -0.1525)
    hx, hy, hz = pontos_map["ponto_hdmi_placa"]
    partes.append(
        _caixa_uv(
            (0.014, 0.015, 0.018),
            (hx + 0.007, esp_pcb + 0.00005 + 0.0075, hz),
            0.54,
            0.96,
            0.04,
            0.46,
        )
    )

    malha = _concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_placa_mae(tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="placa_mae_principal",
    )


def _construir_pcb_dimm_com_entalhe(
    esp_pcb: float,
    altura_pcb: float,
    comprimento: float,
    entalhe_desde_pino1_m: float,
    largura_entalhe_m: float,
    altura_entalhe_m: float,
) -> trimesh.Trimesh:
    """
    Constrói o PCB DIMM sólido em metros com:
    - Origem em (0, 0, 0) no centro da borda inferior dos contatos dourados
    - Extremidade Pino 1 em Z = +comprimento / 2
    - Entalhe JEDEC real subtraído por CSG (`manifold`) em Z = +comprimento/2 - entalhe_desde_pino1_m
    - Recortes laterais das travas DIMM nas duas extremidades
    """
    pcb = trimesh.creation.box(extents=(esp_pcb, altura_pcb, comprimento))
    pcb.apply_translation((0.0, altura_pcb / 2.0, 0.0))

    # Entalhe principal JEDEC na borda inferior
    z_entalhe = (comprimento / 2.0) - entalhe_desde_pino1_m
    corte_chave = trimesh.creation.box(
        extents=(esp_pcb * 3.0, altura_entalhe_m + 0.001, largura_entalhe_m)
    )
    corte_chave.apply_translation((0.0, (altura_entalhe_m - 0.001) / 2.0, z_entalhe))
    pcb = _subtrair_csg(pcb, corte_chave)

    # Recortes laterais das travas de retenção (meia altura)
    for sinal_z in (-1.0, 1.0):
        corte_trava = trimesh.creation.box(extents=(esp_pcb * 3.0, 0.0030, 0.0036))
        corte_trava.apply_translation((0.0, 0.0155, sinal_z * (comprimento / 2.0)))
        pcb = _subtrair_csg(pcb, corte_trava)

    # Mapeia PCB inteiro na elevação proporcional do atlas (v_gltf: topo 0.255 .. base 0.745)
    return _aplicar_uv_regiao_planar(
        pcb,
        u_min=0.02,
        u_max=0.98,
        v_gltf_topo=0.255,
        v_gltf_base=0.745,
        eixo_u=2,
        eixo_v=1,
    )


def _construir_ram_ddr4(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Módulo DIMM DDR4 8 GB (JEDEC MO-309):
    - 7,5 × 31,25 × 133,35 mm
    - Entalhe MO-309 a 64,60 mm da extremidade Pino 1 (+Z)
    - Dissipador metálico envolvente (deixando 7,5 mm inferiores livres para encaixe no slot)
    """
    cx = spec.caixa_esperada_m
    esp_pcb = 0.0014
    entalhe_m = float(spec.parametros.get("entalheDesdeBordaPino1Mm", 64.60)) / 1000.0
    larg_ent = float(spec.parametros.get("larguraEntalheMm", 1.50)) / 1000.0
    alt_ent = float(spec.parametros.get("alturaEntalheMm", 4.00)) / 1000.0

    partes: list[trimesh.Trimesh] = []

    # 1. PCB DDR4 com entalhe JEDEC MO-309
    pcb = _construir_pcb_dimm_com_entalhe(
        esp_pcb=esp_pcb,
        altura_pcb=0.0290,
        comprimento=cx.z,
        entalhe_desde_pino1_m=entalhe_m,
        largura_entalhe_m=larg_ent,
        altura_entalhe_m=alt_ent,
    )
    partes.append(pcb)

    # 2. Dissipador metálico (placas laterais -X / +X + barra superior atingindo Y = 31,25 mm)
    # Espessura total X = 7,5 mm ([-0.00375, +0.00375])
    y_diss_ini = 0.0075
    y_diss_topo = cx.y  # 0.03125 m
    h_placa = (y_diss_topo - 0.0020) - y_diss_ini
    esp_placa = 0.00295
    offset_x = (esp_pcb / 2.0) + 0.00010 + (esp_placa / 2.0)  # outer = 0.0007 + 0.0001 + 0.00295 = 0.00375 m!

    for sinal_x in (-1.0, 1.0):
        partes.append(
            _caixa_uv(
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

    # Crista superior do dissipador (Y in [y_diss_topo - 0.00195, y_diss_topo])
    partes.append(
        _caixa_uv(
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

    malha = _concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ram(tipo="DDR4", tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="ram_ddr4_principal",
    )


def _construir_ram_ddr3(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """
    Módulo DIMM DDR3 4 GB (JEDEC MO-269):
    - 4,0 × 31,25 × 133,35 mm
    - PCB verde nua sem dissipador + 8 chips DRAM pretos salientes (4 por face)
    - Entalhe MO-269 a 54,68 mm da extremidade Pino 1 (+Z) (~9,92 mm deslocado em relação à DDR4)
    """
    cx = spec.caixa_esperada_m
    esp_pcb = 0.0014
    entalhe_m = float(spec.parametros.get("entalheDesdeBordaPino1Mm", 54.68)) / 1000.0
    larg_ent = float(spec.parametros.get("larguraEntalheMm", 1.50)) / 1000.0
    alt_ent = float(spec.parametros.get("alturaEntalheMm", 4.00)) / 1000.0

    partes: list[trimesh.Trimesh] = []

    # 1. PCB verde nua DDR3 com entalhe JEDEC MO-269
    pcb = _construir_pcb_dimm_com_entalhe(
        esp_pcb=esp_pcb,
        altura_pcb=cx.y,
        comprimento=cx.z,
        entalhe_desde_pino1_m=entalhe_m,
        largura_entalhe_m=larg_ent,
        altura_entalhe_m=alt_ent,
    )
    partes.append(pcb)

    # 2. 8 chips DRAM pretos salientes (4 na face +X, 4 na face -X)
    # Espessura total X = 4,0 mm ([-0.0020, +0.0020])
    esp_chip = 0.00125
    offset_x = (esp_pcb / 2.0) + 0.00005 + (esp_chip / 2.0)  # outer = 0.0020 m!
    posicoes_z = (-0.045, -0.015, 0.015, 0.045)
    for sinal_x in (-1.0, 1.0):
        for cz_chip in posicoes_z:
            partes.append(
                _caixa_uv(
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

    malha = _concatenar_com_uv(partes)
    atlas, textos = gerar_atlas_ram(tipo="DDR3", tamanho=spec.textura_max_px)
    return ResultadoConstrucaoAsset(
        malha=malha,
        textura_atlas=atlas,
        textos_serigrafia=textos,
        material_nome="ram_ddr3_principal",
    )


GERADORES_VIRTUHAR3D: dict[str, Callable[[AssetSpec], ResultadoConstrucaoAsset]] = {
    "placa_mae_minima": _construir_placa_mae_minima,
    "ram_ddr4": _construir_ram_ddr4,
    "ram_ddr3": _construir_ram_ddr3,
}


def construir_asset_manifesto(spec: AssetSpec) -> ResultadoConstrucaoAsset:
    """Constrói um asset normativo a partir da entrada do manifesto YAML."""
    fn = GERADORES_VIRTUHAR3D.get(spec.gerador)
    if fn is None:
        disponiveis = ", ".join(sorted(GERADORES_VIRTUHAR3D))
        raise KeyError(
            f"Gerador '{spec.gerador}' não registrado para asset '{spec.id}'. "
            f"Disponíveis: {disponiveis}"
        )
    return fn(spec)
