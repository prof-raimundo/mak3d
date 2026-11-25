"""Gerador procedural de atlas de texturas WebP genéricas (sem marcas registradas)."""

import io
from PIL import Image, ImageDraw

# Registro de textos usados nas texturas para auditoria automática AC-15
TERMOS_PROIBIDOS_AC15 = (
    "intel",
    "amd",
    "nvidia",
    "asus",
    "msi",
    "gigabyte",
    "corsair",
    "kingston",
    "samsung",
    "geforce",
    "ryzen",
    "radeon",
)


def codificar_webp(img: Image.Image, max_px: int = 512, qualidade: int = 85) -> bytes:
    """Redimensiona se necessário e codifica imagem PIL para WebP determinístico."""
    rgb = img.convert("RGB")
    if max(rgb.size) > max_px:
        rgb.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    rgb.save(buf, format="WEBP", quality=qualidade, method=4)
    return buf.getvalue()


def gerar_atlas_ram(
    tipo: str = "DDR4", tamanho: int = 512
) -> tuple[Image.Image, list[str]]:
    """
    Gera um atlas procedural 512x512 dividido em 4 faixas horizontais (V em [0..1]):
    - [0.00 .. 0.25] (topo da imagem, V alto): dissipador (DDR4) ou chips DRAM (DDR3)
    - [0.25 .. 0.50]: corpo do PCB (preto fosco para DDR4, verde clássico para DDR3)
    - [0.50 .. 0.75]: contatos dourados (288 pinos DDR4 / 240 pinos DDR3)
    - [0.75 .. 1.00]: detalhes metálicos / travas / serigrafia genérica
    """
    img = Image.new("RGB", (tamanho, tamanho), (22, 26, 32))
    draw = ImageDraw.Draw(img)
    textos_usados: list[str] = []

    eh_ddr4 = tipo.upper() == "DDR4"
    q = tamanho // 4

    # Faixa 0 (y: 0..q): Dissipador metálico (DDR4) ou Chips DRAM pretos (DDR3)
    if eh_ddr4:
        draw.rectangle((0, 0, tamanho, q), fill=(30, 56, 86))
        for y in range(0, q, 6):
            draw.line((0, y, tamanho, y), fill=(42, 74, 112), width=1)
        draw.rectangle((0, 0, tamanho, 18), fill=(14, 165, 233))
        rotulo = "DDR4 8GB 2666"
        draw.text((24, q // 2 - 6), rotulo, fill=(226, 238, 250))
        textos_usados.append(rotulo)
    else:
        draw.rectangle((0, 0, tamanho, q), fill=(18, 20, 24))
        for cx in range(16, tamanho - 16, tamanho // 8):
            draw.rectangle((cx, 12, cx + tamanho // 10, q - 12), fill=(26, 28, 34), outline=(58, 64, 72))
        rotulo = "DDR3 4GB 1600"
        draw.text((24, q // 2 - 6), rotulo, fill=(195, 205, 215))
        textos_usados.append(rotulo)

    # Faixa 1+2 (y: q..3q): Elevação proporcional do PCB (84% corpo PCB + 16% contatos dourados na base)
    cor_pcb = (16, 22, 28) if eh_ddr4 else (14, 92, 46)
    cor_trilha = (28, 42, 54) if eh_ddr4 else (24, 124, 64)
    y_pcb_ini = q
    y_pcb_fim = 3 * q
    altura_elev = y_pcb_fim - y_pcb_ini
    y_ouro_ini = y_pcb_fim - int(altura_elev * 0.16)

    draw.rectangle((0, y_pcb_ini, tamanho, y_pcb_fim), fill=cor_pcb)
    for y in range(y_pcb_ini + 10, y_ouro_ini - 8, 12):
        draw.line((8, y, tamanho - 8, y), fill=cor_trilha, width=2)
    # Contatos dourados proporcionais na borda inferior (5 mm de 31,25 mm)
    num_pinos = 96 if eh_ddr4 else 72
    passo = tamanho / float(num_pinos)
    for i in range(num_pinos):
        x0 = int(i * passo) + 1
        x1 = max(x0 + 1, int((i + 0.65) * passo))
        draw.rectangle((x0, y_ouro_ini, x1, y_pcb_fim - 2), fill=(224, 178, 48))

    # Faixa 3 (y: 3q..4q): Acabamento metálico / neutro
    draw.rectangle((0, 3 * q, tamanho, tamanho), fill=(148, 160, 172))
    return img, textos_usados


def gerar_atlas_placa_mae(tamanho: int = 1024) -> tuple[Image.Image, list[str]]:
    """
    Gera um atlas 1024x1024 para a placa-mãe ATX LGA1151 com 4 quadrantes:
    - Q1 (x: 0..512, y: 0..512): PCB verde-escuro com trilhas e serigrafia genérica
    - Q2 (x: 512..1024, y: 0..512): Metal alumínio/prata (soquete, dissipadores, I/O)
    - Q3 (x: 0..512, y: 512..1024): Plástico escuro (slots DIMM, ATX24, EPS, PCIe)
    - Q4 (x: 512..1024, y: 512..1024): Contatos dourados (pinos soquete, PWR_SW)
    """
    img = Image.new("RGB", (tamanho, tamanho), (14, 34, 24))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    textos_usados: list[str] = []

    # Q1: PCB escuro com trilhas e serigrafia
    draw.rectangle((0, 0, m, m), fill=(14, 36, 26))
    for i in range(20, m - 20, 18):
        draw.line((16, i, m // 2, i), fill=(24, 62, 44), width=2)
        draw.line((m // 2, i, m - 16, min(m - 8, i + 14)), fill=(24, 62, 44), width=2)

    rotulos = [
        ((24, 24), "VH3D-ATX LGA1151 DDR4"),
        ((300, 72), "DIMM_A1  DIMM_B1"),
        ((220, 48), "CPU_FAN1"),
        ((390, 230), "ATX_24P"),
        ((360, 460), "PWR_SW"),
        ((36, 460), "PCIEX16"),
    ]
    for pos, txt in rotulos:
        draw.text(pos, txt, fill=(212, 224, 232))
        textos_usados.append(txt)

    # Q2: Alumínio escovado
    draw.rectangle((m, 0, tamanho, m), fill=(176, 184, 192))
    for y in range(0, m, 8):
        draw.line((m, y, tamanho, y), fill=(160, 168, 176), width=1)

    # Q3: Plástico técnico escuro (slots)
    draw.rectangle((0, m, m, tamanho), fill=(26, 30, 38))
    for x in range(12, m - 12, 24):
        draw.line((x, m + 10, x, tamanho - 10), fill=(38, 44, 54), width=3)

    # Q4: Ouro / contatos
    draw.rectangle((m, m, tamanho, tamanho), fill=(224, 178, 46))
    for x in range(m + 8, tamanho - 8, 16):
        draw.line((x, m + 8, x, tamanho - 8), fill=(198, 150, 32), width=2)

    return img, textos_usados
