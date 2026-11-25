"""Biblioteca centralizada e customizável de materiais PBR do mak3d Studio."""

import re
from trimesh.visual.material import PBRMaterial

_RGB_FUNC_RE = re.compile(
    r"rgba?\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)(?:\s*,\s*([0-9.]+))?\s*\)",
    re.IGNORECASE,
)

ACABAMENTOS_METAL: dict[str, tuple[float, float]] = {
    "Polido": (0.96, 0.14),
    "Escovado": (0.88, 0.34),
    "Fosco / Anodizado": (0.72, 0.56),
}

PRESETS_PBR: dict[str, dict[str, str]] = {
    "Padrão (Stealth Dark)": {
        "pcb": "#0D0D12",
        "metal": "#24262B",
        "aluminio": "#BFC7CC",
        "rgb": "#1AE6FF",
        "acabamento": "Escovado",
    },
    "PCB Clássico Verde": {
        "pcb": "#0A5229",
        "metal": "#282C32",
        "aluminio": "#C4CCD0",
        "rgb": "#39FF14",
        "acabamento": "Escovado",
    },
    "Branco Neve (White Edition)": {
        "pcb": "#E6EAF0",
        "metal": "#D8DEE6",
        "aluminio": "#EEF2F6",
        "rgb": "#4CC9FF",
        "acabamento": "Fosco / Anodizado",
    },
    "Ouro & Cobre Premium": {
        "pcb": "#101014",
        "metal": "#C99A2E",
        "aluminio": "#D97347",
        "rgb": "#FFB703",
        "acabamento": "Polido",
    },
    "Crimson Gaming": {
        "pcb": "#4A0A14",
        "metal": "#1C1D22",
        "aluminio": "#9AA2AA",
        "rgb": "#FF1E42",
        "acabamento": "Escovado",
    },
}


def hex_para_rgba(
    cor: str | tuple[float, ...], alfa: float = 1.0
) -> tuple[float, float, float, float]:
    """
    Converte cor `#RRGGBB`, `#RGB`, `rgb(r,g,b)` ou tupla normalizada para RGBA `[0.0..1.0]`.
    """
    if isinstance(cor, (tuple, list)):
        if len(cor) == 3:
            return (float(cor[0]), float(cor[1]), float(cor[2]), float(alfa))
        if len(cor) == 4:
            return (float(cor[0]), float(cor[1]), float(cor[2]), float(cor[3]))
        raise ValueError(f"Tupla de cor inválida: {cor}")

    texto = cor.strip()
    match_rgb = _RGB_FUNC_RE.fullmatch(texto)
    if match_rgb:
        r = min(255.0, max(0.0, float(match_rgb.group(1)))) / 255.0
        g = min(255.0, max(0.0, float(match_rgb.group(2)))) / 255.0
        b = min(255.0, max(0.0, float(match_rgb.group(3)))) / 255.0
        a = float(match_rgb.group(4)) if match_rgb.group(4) is not None else float(alfa)
        return (r, g, b, min(1.0, max(0.0, a)))

    hex_limpo = texto.lstrip("#")
    if len(hex_limpo) == 3:
        hex_limpo = "".join(ch * 2 for ch in hex_limpo)
    if len(hex_limpo) not in (6, 8):
        raise ValueError(f"Formato de cor inválido: '{cor}'")

    r = int(hex_limpo[0:2], 16) / 255.0
    g = int(hex_limpo[2:4], 16) / 255.0
    b = int(hex_limpo[4:6], 16) / 255.0
    a = int(hex_limpo[6:8], 16) / 255.0 if len(hex_limpo) == 8 else float(alfa)
    return (r, g, b, a)


def obter_materiais(
    preset: str = "Padrão (Stealth Dark)",
    cor_pcb: str | None = None,
    cor_metal: str | None = None,
    cor_rgb: str | None = None,
    acabamento_metal: str | None = None,
) -> dict[str, PBRMaterial]:
    """
    Retorna a biblioteca de materiais PBR do mak3d Studio com suporte a presets
    e sobrescrita dinâmica de cores (PCB, metal/chassi, RGB) e acabamento metálico.
    """
    if preset not in PRESETS_PBR:
        raise ValueError(
            f"Preset PBR desconhecido: '{preset}'. Opções: {list(PRESETS_PBR)}"
        )

    cfg = PRESETS_PBR[preset]
    acab = acabamento_metal or cfg["acabamento"]
    if acab not in ACABAMENTOS_METAL:
        raise ValueError(
            f"Acabamento metálico inválido: '{acab}'. Opções: {list(ACABAMENTOS_METAL)}"
        )
    fator_metal, rugosidade_metal = ACABAMENTOS_METAL[acab]

    rgba_pcb = hex_para_rgba(cor_pcb or cfg["pcb"])
    rgba_metal = hex_para_rgba(cor_metal or cfg["metal"])
    rgba_aluminio = hex_para_rgba(cfg["aluminio"])
    rgba_rgb = hex_para_rgba(cor_rgb or cfg["rgb"])

    # Se usuário customizou PCB ou escolheu preset diferente do padrão, aplica também em pcb_verde
    pcb_verde_rgba = (
        rgba_pcb
        if (cor_pcb is not None or preset != "Padrão (Stealth Dark)")
        else (0.04, 0.32, 0.16, 1.0)
    )

    return {
        "pcb_preto": PBRMaterial(
            baseColorFactor=rgba_pcb,
            metallicFactor=0.1,
            roughnessFactor=0.4,
        ),
        "pcb_verde": PBRMaterial(
            baseColorFactor=pcb_verde_rgba,
            metallicFactor=0.1,
            roughnessFactor=0.4,
        ),
        "ouro": PBRMaterial(
            baseColorFactor=(0.88, 0.68, 0.20, 1.0),
            metallicFactor=0.95,
            roughnessFactor=max(0.12, rugosidade_metal * 0.6),
        ),
        "aluminio": PBRMaterial(
            baseColorFactor=rgba_aluminio,
            metallicFactor=min(1.0, fator_metal + 0.04),
            roughnessFactor=max(0.12, rugosidade_metal * 0.85),
        ),
        "espelho": PBRMaterial(
            baseColorFactor=(0.92, 0.95, 0.98, 1.0),
            metallicFactor=1.00,
            roughnessFactor=0.05,
        ),
        "metal_escuro": PBRMaterial(
            baseColorFactor=rgba_metal,
            metallicFactor=fator_metal,
            roughnessFactor=rugosidade_metal,
        ),
        "cobre": PBRMaterial(
            baseColorFactor=(0.85, 0.45, 0.28, 1.0),
            metallicFactor=0.95,
            roughnessFactor=max(0.12, rugosidade_metal * 0.65),
        ),
        "chip_silicio": PBRMaterial(
            baseColorFactor=(0.12, 0.12, 0.14, 1.0),
            metallicFactor=0.2,
            roughnessFactor=0.5,
        ),
        "plastico_fosco": PBRMaterial(
            baseColorFactor=(0.08, 0.08, 0.09, 1.0),
            metallicFactor=0.0,
            roughnessFactor=0.65,
        ),
        "rgb_ciano": PBRMaterial(
            baseColorFactor=rgba_rgb,
            emissiveFactor=(rgba_rgb[0] * 0.95, rgba_rgb[1] * 0.95, rgba_rgb[2] * 0.95),
            roughnessFactor=0.2,
        ),
        "vidro_temperado": PBRMaterial(
            baseColorFactor=(0.72, 0.84, 0.92, 0.22),
            metallicFactor=0.1,
            roughnessFactor=0.08,
            alphaMode="BLEND",
        ),
    }
