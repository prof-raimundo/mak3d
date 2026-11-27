"""Gerador procedural de atlas de texturas WebP genéricas (sem marcas registradas — AC-15)."""

import io
from PIL import Image, ImageDraw

# Registro de marcas proibidas para auditoria automática AC-15 nas serigrafias 3D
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
    "core i3",
    "core i5",
    "core i7",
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
    Atlas procedural 512x512 para módulos DIMM DDR4/DDR3:
    - Faixa 0 (y: 0..q): dissipador metálico (DDR4) ou chips DRAM (DDR3)
    - Faixa 1+2 (y: q..3q): elevação proporcional do PCB (84% corpo + 16% contatos dourados)
    - Faixa 3 (y: 3q..4q): acabamento metálico/neutro
    """
    img = Image.new("RGB", (tamanho, tamanho), (22, 26, 32))
    draw = ImageDraw.Draw(img)
    textos_usados: list[str] = []

    eh_ddr4 = tipo.upper() == "DDR4"
    q = tamanho // 4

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
            draw.rectangle(
                (cx, 12, cx + tamanho // 10, q - 12),
                fill=(26, 28, 34),
                outline=(58, 64, 72),
            )
        rotulo = "DDR3 4GB 1600"
        draw.text((24, q // 2 - 6), rotulo, fill=(195, 205, 215))
        textos_usados.append(rotulo)

    cor_pcb = (16, 22, 28) if eh_ddr4 else (14, 92, 46)
    cor_trilha = (28, 42, 54) if eh_ddr4 else (24, 124, 64)
    y_pcb_ini = q
    y_pcb_fim = 3 * q
    altura_elev = y_pcb_fim - y_pcb_ini
    y_ouro_ini = y_pcb_fim - int(altura_elev * 0.16)

    draw.rectangle((0, y_pcb_ini, tamanho, y_pcb_fim), fill=cor_pcb)
    for y in range(y_pcb_ini + 10, y_ouro_ini - 8, 12):
        draw.line((8, y, tamanho - 8, y), fill=cor_trilha, width=2)
    num_pinos = 96 if eh_ddr4 else 72
    passo = tamanho / float(num_pinos)
    for i in range(num_pinos):
        x0 = int(i * passo) + 1
        x1 = max(x0 + 1, int((i + 0.65) * passo))
        draw.rectangle((x0, y_ouro_ini, x1, y_pcb_fim - 2), fill=(224, 178, 48))

    draw.rectangle((0, 3 * q, tamanho, tamanho), fill=(148, 160, 172))
    return img, textos_usados


def gerar_atlas_placa_mae(tamanho: int = 1024) -> tuple[Image.Image, list[str]]:
    """
    Atlas 1024x1024 para placa-mãe ATX LGA1151 completa (4 quadrantes):
    - Q1 (0..m, 0..m): PCB escuro com trilhas e serigrafia técnica genérica
    - Q2 (m..2m, 0..m): Alumínio escovado (soquete, dissipadores VRM/chipset, I/O, bateria CR2032)
    - Q3 (0..m, m..2m): Plástico técnico escuro (slots DIMM/PCIe/ATX24/EPS/SATA)
    - Q4 (m..2m, m..2m): Contatos dourados e realce azul/cobre (pinos soquete, PWR_SW, capacitores)
    """
    img = Image.new("RGB", (tamanho, tamanho), (14, 34, 24))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    textos_usados: list[str] = []

    # Q1: PCB escuro com trilhas e serigrafia
    draw.rectangle((0, 0, m, m), fill=(14, 40, 28))
    for i in range(18, m - 18, 16):
        draw.line((12, i, m // 2, i), fill=(22, 68, 46), width=2)
        draw.line((m // 2, i, m - 12, min(m - 8, i + 14)), fill=(22, 68, 46), width=2)
    # Marca de furos de montagem nos cantos
    for fx, fy in ((20, 20), (m - 20, 20), (20, m - 20), (m - 20, m - 20)):
        draw.ellipse((fx - 8, fy - 8, fx + 8, fy + 8), outline=(210, 180, 70), width=2)

    rotulos = [
        ((24, 24), "VH3D-ATX LGA1151 DDR4"),
        ((270, 72), "DIMM_A1   DIMM_B1"),
        ((210, 44), "CPU_FAN1"),
        ((46, 44), "EPS_8P"),
        ((380, 230), "ATX_24P"),
        ((355, 452), "F_PANEL PWR_SW"),
        ((36, 452), "PCIEX16  M2_1  SATA1-2"),
    ]
    for pos, txt in rotulos:
        draw.text(pos, txt, fill=(214, 226, 234))
        textos_usados.append(txt)

    # Q2: Alumínio escovado (dissipadores, blindagem I/O, alavanca, pilha)
    draw.rectangle((m, 0, tamanho, m), fill=(178, 186, 194))
    for y in range(0, m, 6):
        draw.line((m, y, tamanho, y), fill=(158, 166, 174), width=1)
    # Faixa superior azul-aço para destaque em dissipadores VRM/chipset
    draw.rectangle((m, 0, tamanho, m // 4), fill=(52, 74, 98))

    # Q3: Plástico técnico escuro (slots) + faixa cinza-claro para par dual-channel
    draw.rectangle((0, m, m, tamanho), fill=(24, 28, 36))
    draw.rectangle((0, m, m, m + m // 4), fill=(46, 56, 72))
    for x in range(12, m - 12, 22):
        draw.line((x, m + 10, x, tamanho - 10), fill=(36, 42, 52), width=2)

    # Q4: Ouro / contatos
    draw.rectangle((m, m, tamanho, tamanho), fill=(224, 178, 46))
    for x in range(m + 8, tamanho - 8, 14):
        draw.line((x, m + 8, x, tamanho - 8), fill=(196, 148, 30), width=2)

    return img, textos_usados


def gerar_atlas_cpu(
    soquete: str = "LGA1151", tamanho: int = 512
) -> tuple[Image.Image, list[str]]:
    """
    Atlas 512x512 para processadores LGA1151 e AM4 (4 quadrantes):
    - Q1 (0..m, 0..m): IHS metálico superior com serigrafia genérica e triângulo dourado no canto
    - Q2 (m..2m, 0..m): Substrato PCB verde-azulado com triângulo dourado de Pino 1
    - Q3 (0..m, m..2m): Face inferior — pads dourados (LGA1151) ou grade densa de pinos PGA (AM4)
    - Q4 (m..2m, m..2m): Borda metálica / chanfro
    """
    img = Image.new("RGB", (tamanho, tamanho), (186, 192, 198))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    eh_am4 = soquete.upper() == "AM4"
    textos_usados: list[str] = []

    # Q1: IHS alumínio/níquel + serigrafia genérica + triângulo dourado Pino 1
    draw.rectangle((0, 0, m, m), fill=(190, 196, 202))
    for y in range(4, m, 6):
        draw.line((4, y, m - 4, y), fill=(176, 182, 188), width=1)
    rotulo1 = "VH3D CPU AM4" if eh_am4 else "VH3D CPU LGA1151"
    rotulo2 = "6C 3.6GHZ 65W" if eh_am4 else "4C 3.6GHZ 65W"
    draw.text((38, m // 2 - 22), rotulo1, fill=(38, 44, 52))
    draw.text((46, m // 2 + 4), rotulo2, fill=(58, 66, 76))
    textos_usados.extend([rotulo1, rotulo2])
    # Triângulo dourado visível no canto (+X, +Z -> canto superior direito/esquerdo do Q1)
    draw.polygon([(14, m - 14), (48, m - 14), (14, m - 48)], fill=(238, 190, 38))

    # Q2: Substrato verde-petróleo
    cor_sub = (18, 96, 62) if eh_am4 else (16, 86, 72)
    draw.rectangle((m, 0, tamanho, m), fill=cor_sub)
    draw.polygon([(m + 12, m - 12), (m + 42, m - 12), (m + 12, m - 42)], fill=(238, 190, 38))

    # Q3: Face inferior (pads LGA ou pinos PGA por textura — §6.5)
    draw.rectangle((0, m, m, tamanho), fill=(26, 76, 48))
    passo = 8 if eh_am4 else 10
    for gx in range(12, m - 12, passo):
        for gy in range(m + 12, tamanho - 12, passo):
            # Região central de capacitores SMD no LGA1151 / abertura central no AM4
            if (m * 0.34 < gx < m * 0.66) and (m + m * 0.34 < gy < m + m * 0.66):
                continue
            if eh_am4:
                # Pinos PGA brilhantes com sombra sutil
                draw.ellipse((gx, gy, gx + 4, gy + 4), fill=(238, 196, 56), outline=(140, 108, 20))
            else:
                # Contatos LGA planos dourados
                draw.rectangle((gx, gy, gx + 6, gy + 6), fill=(224, 178, 46))
    draw.polygon([(12, tamanho - 12), (44, tamanho - 12), (12, tamanho - 44)], fill=(250, 210, 50))

    # Q4: Lateral metálica
    draw.rectangle((m, m, tamanho, tamanho), fill=(154, 162, 170))
    return img, textos_usados


def gerar_atlas_cooler(tamanho: int = 512) -> tuple[Image.Image, list[str]]:
    """
    Atlas 512x512 para cooler box LGA1151 (4 quadrantes):
    - Q1: Alumínio aletado do dissipador
    - Q2: Plástico preto fosco da carcaça e pás da ventoinha
    - Q3: Base de cobre (contato térmico)
    - Q4: Hub central / etiqueta genérica `PWM 12V`
    """
    img = Image.new("RGB", (tamanho, tamanho), (180, 188, 196))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    textos_usados: list[str] = []

    # Q1: Alumínio escovado
    draw.rectangle((0, 0, m, m), fill=(188, 196, 204))
    for i in range(0, m, 8):
        draw.line((0, i, m, i), fill=(160, 168, 178), width=2)

    # Q2: Plástico preto (ventoinha/moldura)
    draw.rectangle((m, 0, tamanho, m), fill=(24, 28, 34))
    for i in range(m, tamanho, 14):
        draw.line((i, 0, i, m), fill=(36, 40, 48), width=1)

    # Q3: Cobre polido
    draw.rectangle((0, m, m, tamanho), fill=(196, 118, 68))
    for i in range(m, tamanho, 10):
        draw.line((0, i, m, i), fill=(178, 102, 54), width=1)

    # Q4: Etiqueta central da ventoinha
    draw.rectangle((m, m, tamanho, tamanho), fill=(30, 36, 44))
    draw.ellipse((m + 32, m + 32, tamanho - 32, tamanho - 32), fill=(18, 22, 28), outline=(56, 189, 248), width=4)
    rotulo = "VH3D PWM 12V"
    draw.text((m + 76, m + m // 2 - 6), rotulo, fill=(220, 232, 244))
    textos_usados.append(rotulo)

    return img, textos_usados


def gerar_atlas_fonte(potencia_w: int = 500, tamanho: int = 512) -> tuple[Image.Image, list[str]]:
    """
    Atlas 512x512 para Fonte ATX (4 quadrantes):
    - Q1: Chassi aço pintado preto fosco + grade traseira
    - Q2: Etiqueta lateral genérica (`500W 80+`, tensões +3.3V/+5V/+12V, sem marcas)
    - Q3: Pás da ventoinha + grade
    - Q4: Interruptor vermelho/preto com marcação I / O
    """
    img = Image.new("RGB", (tamanho, tamanho), (26, 30, 36))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    textos_usados: list[str] = []

    # Q1: Chassi preto fosco
    draw.rectangle((0, 0, m, m), fill=(28, 32, 38))
    for x in range(16, m - 16, 16):
        draw.line((x, 16, x, m - 16), fill=(38, 44, 52), width=2)

    # Q2: Etiqueta técnica genérica
    draw.rectangle((m, 0, tamanho, m), fill=(236, 240, 244))
    draw.rectangle((m + 8, 8, tamanho - 8, 56), fill=(15, 23, 42))
    r1 = f"ATX PSU {potencia_w}W"
    r2 = "+12V 38A | +5V 18A | +3.3V 18A"
    r3 = "EFICIENCIA 80+ | BIVOLT"
    draw.text((m + 24, 24), r1, fill=(56, 189, 248))
    draw.text((m + 18, 82), r2, fill=(30, 41, 59))
    draw.text((m + 18, 118), r3, fill=(30, 41, 59))
    textos_usados.extend([r1, r2, r3])
    draw.rectangle((m + 14, 152, tamanho - 14, m - 14), outline=(100, 116, 139), width=2)

    # Q3: Ventoinha cinza-escuro
    draw.rectangle((0, m, m, tamanho), fill=(42, 48, 56))
    draw.ellipse((24, m + 24, m - 24, tamanho - 24), outline=(120, 132, 146), width=4)

    # Q4: Interruptor I / O
    draw.rectangle((m, m, tamanho, tamanho), fill=(185, 28, 28))
    draw.text((m + 60, m + 40), "I", fill=(255, 255, 255))
    draw.text((m + 60, tamanho - 64), "O", fill=(255, 255, 255))
    textos_usados.append("I O")

    return img, textos_usados


def gerar_atlas_cabo(
    cor_capa: tuple[int, int, int] = (24, 28, 34),
    cor_detalhe: tuple[int, int, int] = (212, 170, 44),
    rotulo: str = "CABLE",
    tamanho: int = 256,
) -> tuple[Image.Image, list[str]]:
    """Atlas 256x256 para cabos rígidos (capa, conector plástico, detalhe/contatos)."""
    img = Image.new("RGB", (tamanho, tamanho), cor_capa)
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    draw.rectangle((0, 0, m, m), fill=cor_capa)
    for y in range(6, m, 10):
        draw.line((0, y, m, y), fill=(min(255, cor_capa[0] + 16), min(255, cor_capa[1] + 16), min(255, cor_capa[2] + 16)), width=2)
    draw.rectangle((m, 0, tamanho, m), fill=(36, 40, 48))
    draw.text((m + 14, m // 2 - 6), rotulo, fill=(220, 228, 236))
    draw.rectangle((0, m, m, tamanho), fill=cor_detalhe)
    draw.rectangle((m, m, tamanho, tamanho), fill=(180, 188, 196))
    return img, [rotulo]


def gerar_atlas_bancada_madeira(tamanho: int = 512) -> tuple[Image.Image, list[str]]:
    """Textura procedural de madeira clara + estrutura metálica para a bancada ESD."""
    img = Image.new("RGB", (tamanho, tamanho), (168, 128, 86))
    draw = ImageDraw.Draw(img)
    h_mad = int(tamanho * 0.72)
    draw.rectangle((0, 0, tamanho, h_mad), fill=(172, 132, 88))
    for y in range(0, h_mad, 8):
        tom = 158 + (y * 7) % 24
        draw.line((0, y, tamanho, y), fill=(tom, int(tom * 0.76), int(tom * 0.50)), width=2)
    # Faixa inferior: aço pintado (esquerda), espelho tomada NBR 14136 (centro-dir) e interruptor vermelho (dir)
    x_tomada = int(tamanho * 0.50)
    x_chave = int(tamanho * 0.78)
    draw.rectangle((0, h_mad, x_tomada, tamanho), fill=(52, 60, 70))
    draw.rectangle((x_tomada, h_mad, x_chave, tamanho), fill=(224, 230, 238))
    draw.rectangle((x_tomada + 4, h_mad + 4, x_chave - 4, tamanho - 4), outline=(100, 116, 139), width=2)
    # 3 orifícios padrão NBR 14136 (2P+T)
    cy_tom = (h_mad + tamanho) // 2 + 6
    cx_tom = (x_tomada + x_chave) // 2
    for dx_p, dy_p in ((-18, 0), (0, -8), (18, 0)):
        draw.ellipse((cx_tom + dx_p - 5, cy_tom + dy_p - 5, cx_tom + dx_p + 5, cy_tom + dy_p + 5), fill=(18, 22, 28))
    rotulo_ac = "220V AC"
    draw.text((x_tomada + 14, h_mad + 8), rotulo_ac, fill=(30, 41, 59))
    draw.rectangle((x_chave, h_mad, tamanho, tamanho), fill=(215, 38, 38))
    draw.rectangle((x_chave + 8, h_mad + 12, tamanho - 8, tamanho - 12), outline=(254, 202, 202), width=2)
    return img, [rotulo_ac]


def gerar_atlas_bancada_tapete(tamanho: int = 512) -> tuple[Image.Image, list[str]]:
    """Textura procedural do tapete antiestático azul com grade e marcação ESD."""
    img = Image.new("RGB", (tamanho, tamanho), (22, 92, 168))
    draw = ImageDraw.Draw(img)
    for x in range(0, tamanho, 32):
        draw.line((x, 0, x, tamanho), fill=(32, 108, 186), width=1)
    for y in range(0, tamanho, 32):
        draw.line((0, y, tamanho, y), fill=(32, 108, 186), width=1)
    draw.rectangle((8, 8, tamanho - 8, tamanho - 8), outline=(147, 197, 253), width=3)
    rotulo = "ESD SAFE MAT 1M OHM"
    draw.text((24, 24), rotulo, fill=(219, 234, 254))
    return img, [rotulo]


def gerar_atlas_monitor_corpo(tamanho: int = 512) -> tuple[Image.Image, list[str]]:
    """Textura procedural do chassi/base do monitor virtual de bancada."""
    img = Image.new("RGB", (tamanho, tamanho), (26, 30, 38))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    draw.rectangle((0, 0, tamanho, m), fill=(26, 30, 38))
    draw.rectangle((0, m, tamanho, tamanho), fill=(44, 50, 60))
    draw.rectangle((m - 20, m + 16, m + 20, m + 28), fill=(34, 197, 94))
    return img, []


def gerar_atlas_monitor_tela(tamanho: int = 512) -> tuple[Image.Image, list[str]]:
    """Textura 16:9 padrão da tela do monitor (modo standby pronto para troca pelo motor — D-07)."""
    img = Image.new("RGB", (tamanho, tamanho), (10, 14, 22))
    draw = ImageDraw.Draw(img)
    draw.rectangle((12, 12, tamanho - 12, tamanho - 12), outline=(30, 41, 59), width=3)
    rotulo = "VIRTUHAR3D MONITOR STANDBY"
    draw.text((tamanho // 2 - 90, tamanho // 2 - 8), rotulo, fill=(100, 116, 139))
    return img, [rotulo]


def gerar_atlas_ferramenta(
    cor_primaria: tuple[int, int, int],
    cor_secundaria: tuple[int, int, int],
    rotulo: str = "TOOL",
    tamanho: int = 256,
) -> tuple[Image.Image, list[str]]:
    """Atlas 256x256 em 4 quadrantes para ferramentas (seringa, pasta, pulseira ESD, chave de fenda)."""
    img = Image.new("RGB", (tamanho, tamanho), cor_primaria)
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    draw.rectangle((0, 0, m, m), fill=cor_primaria)
    draw.text((12, m // 2 - 6), rotulo, fill=(245, 248, 252))
    draw.rectangle((m, 0, tamanho, m), fill=cor_secundaria)
    draw.rectangle((0, m, m, tamanho), fill=(188, 196, 204))
    draw.rectangle((m, m, tamanho, tamanho), fill=(36, 42, 50))
    return img, [rotulo]


def gerar_atlas_gabinete(tamanho: int = 1024) -> tuple[Image.Image, list[str]]:
    """
    Atlas 1024x1024 para Gabinete Mid-Tower ATX aberto (4 quadrantes, sem marcas — AC-15):
    - Q1: Aço preto fosco do chassi externo e grade de ventilação
    - Q2: Bandeja metálica interna com marcação ATX / Micro-ATX / Mini-ITX
    - Q3: Painel frontal escovado escuro
    - Q4: Botão Power iluminado (ciano) e detalhes metálicos
    """
    img = Image.new("RGB", (tamanho, tamanho), (22, 26, 34))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    textos_usados: list[str] = []

    # Q1: Chassi aço preto fosco com ranhuras de ventilação
    draw.rectangle((0, 0, m, m), fill=(24, 30, 38))
    for y in range(20, m - 20, 18):
        draw.line((18, y, m - 18, y), fill=(34, 42, 54), width=2)

    # Q2: Bandeja interna ATX com serigrafia técnica genérica
    draw.rectangle((m, 0, tamanho, m), fill=(34, 42, 54))
    draw.rectangle((m + 18, 18, tamanho - 18, m - 18), outline=(72, 86, 106), width=3)
    r1 = "VH3D MID-TOWER ATX"
    r2 = "ATX / MICRO-ATX / MINI-ITX | COOLER MAX 160MM"
    draw.text((m + 34, 38), r1, fill=(186, 210, 232))
    draw.text((m + 34, 68), r2, fill=(148, 168, 188))
    textos_usados.extend([r1, r2])

    # Q3: Painel frontal escovado
    draw.rectangle((0, m, m, tamanho), fill=(16, 20, 28))
    for x in range(12, m - 12, 16):
        draw.line((x, m + 12, x, tamanho - 12), fill=(26, 32, 44), width=2)

    # Q4: Botão Power ciano + metal
    draw.rectangle((m, m, tamanho, tamanho), fill=(14, 165, 233))
    draw.ellipse((m + 48, m + 48, tamanho - 48, tamanho - 48), outline=(224, 242, 254), width=8)
    draw.text((m + m // 2 - 22, m + m // 2 - 6), "PWR", fill=(240, 249, 255))
    textos_usados.append("PWR")

    return img, textos_usados


def gerar_atlas_ssd(tamanho: int = 512) -> tuple[Image.Image, list[str]]:
    """Atlas 512x512 para SSD 2,5\" SATA III 480 GB (4 quadrantes, sem marcas — AC-15)."""
    img = Image.new("RGB", (tamanho, tamanho), (22, 26, 34))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    textos_usados: list[str] = []

    # Q1: Etiqueta superior azul/escura
    draw.rectangle((0, 0, m, m), fill=(18, 24, 34))
    draw.rectangle((14, 14, m - 14, m - 14), fill=(12, 74, 110), outline=(56, 189, 248), width=3)
    r1 = "VH3D SSD 480GB"
    r2 = "SATA III 2.5 INCH"
    draw.text((34, m // 2 - 22), r1, fill=(240, 249, 255))
    draw.text((34, m // 2 + 6), r2, fill=(186, 230, 253))
    textos_usados.extend([r1, r2])

    # Q2: Carcaça alumínio escuro
    draw.rectangle((m, 0, tamanho, m), fill=(30, 36, 46))
    for y in range(8, m, 10):
        draw.line((m + 8, y, tamanho - 8, y), fill=(40, 48, 60), width=1)

    # Q3: Conector plástico preto SATA
    draw.rectangle((0, m, m, tamanho), fill=(16, 18, 24))

    # Q4: Contatos dourados SATA
    draw.rectangle((m, m, tamanho, tamanho), fill=(224, 178, 46))
    for x in range(m + 8, tamanho - 8, 12):
        draw.line((x, m + 8, x, tamanho - 8), fill=(188, 140, 28), width=2)

    return img, textos_usados


def gerar_atlas_gpu(tamanho: int = 512) -> tuple[Image.Image, list[str]]:
    """Atlas 512x512 para Placa de Vídeo Dedicada PCIe x16 (4 quadrantes, sem marcas — AC-15)."""
    img = Image.new("RGB", (tamanho, tamanho), (24, 28, 36))
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    textos_usados: list[str] = []

    # Q1: Backplate + carenagem escura com faixa azul-técnico
    draw.rectangle((0, 0, m, m), fill=(24, 30, 40))
    draw.rectangle((10, 18, m - 10, 44), fill=(2, 132, 199))
    r1 = "VH3D GPU PCIE X16"
    r2 = "6-PIN AUX 120W"
    draw.text((26, 25), r1, fill=(240, 249, 255))
    draw.text((26, m // 2), r2, fill=(148, 163, 184))
    textos_usados.extend([r1, r2])

    # Q2: Alumínio do dissipador e espelho metálico traseiro
    draw.rectangle((m, 0, tamanho, m), fill=(176, 184, 194))
    for y in range(4, m, 6):
        draw.line((m, y, tamanho, y), fill=(152, 160, 170), width=1)

    # Q3: Ventoinhas / plástico técnico preto
    draw.rectangle((0, m, m, tamanho), fill=(18, 22, 28))
    draw.ellipse((24, m + 24, m - 24, tamanho - 24), outline=(56, 189, 248), width=3)

    # Q4: Barramento PCIe x16 contatos dourados
    draw.rectangle((m, m, tamanho, tamanho), fill=(224, 178, 46))
    for x in range(m + 6, tamanho - 6, 10):
        draw.line((x, m + 6, x, tamanho - 6), fill=(188, 140, 28), width=2)

    return img, textos_usados


def gerar_atlas_metal_hardware(
    cor_base: tuple[int, int, int],
    cor_detalhe: tuple[int, int, int],
    rotulo: str = "ATX",
    tamanho: int = 256,
) -> tuple[Image.Image, list[str]]:
    """Atlas 256x256 metálico para espelho traseiro (aço) e espaçadores ATX (latão)."""
    img = Image.new("RGB", (tamanho, tamanho), cor_base)
    draw = ImageDraw.Draw(img)
    m = tamanho // 2
    draw.rectangle((0, 0, m, m), fill=cor_base)
    for y in range(4, m, 6):
        draw.line((0, y, m, y), fill=cor_detalhe, width=1)
    draw.rectangle((m, 0, tamanho, m), fill=cor_detalhe)
    draw.text((m + 12, m // 2 - 6), rotulo, fill=(30, 36, 46))
    draw.rectangle((0, m, m, tamanho), fill=(40, 46, 56))
    draw.rectangle((m, m, tamanho, tamanho), fill=cor_base)
    return img, [rotulo]
