import gradio as gr
from PIL import Image
import trimesh

from core.exportador import ROTULOS_FORMATO, exportar_modelo
from core.materiais import ACABAMENTOS_METAL, PRESETS_PBR, obter_materiais
from core.paths import (
    garantir_diretorio_saida,
    gerar_caminho_saida,
    limpar_saidas_antigas,
)
from core.pecas import (
    ConfiguracaoPC,
    ESPECIFICACOES_GABINETE,
    construir_cooler,
    construir_fonte_psu,
    construir_gabinete,
    construir_gpu,
    construir_hard_disk,
    construir_memoria_ram,
    construir_pc_completo,
    construir_placa_mae,
    construir_ssd_nvme,
    construir_water_cooler,
)
from core.pos_processamento import PRESETS_POLIGONOS, pos_processar_malha_360
from core.plugins import obter_registro_plugins
from core.validador import (
    formatar_telemetria_markdown,
    validar_geometria,
    validar_glb,
)
from motor_depth_v2 import detectar_backends_disponiveis
from motor_imagem_v2 import (
    imagem_para_silhueta_solida,
    imagem_para_solido_relevo_com_preview,
)
from motor_reconstrucao_360 import (
    MOTORES_360,
    detectar_hardware_ia,
    reconstruir_imagem_360,
)

garantir_diretorio_saida()
_REGISTRO_PLUGINS = obter_registro_plugins()
_PLUGINS_POR_ROTULO = {
    f"🔌 {p.nome}": p.id for p in _REGISTRO_PLUGINS.listar_pecas(apenas_plugins=True)
}

OPCOES_HARDWARE = [
    'Hard Disk (HD 3.5" Desktop)',
    'Hard Disk (HD 2.5" Notebook)',
    "SSD NVMe M.2 2280",
    "Memória RAM DDR4/DDR5",
    "Cooler 120mm",
    "Placa de Vídeo (GPU)",
    "Placa-Mãe ATX",
    "Placa-Mãe Micro-ATX (mATX)",
    "Fonte de Alimentação ATX (PSU)",
    "Water Cooler AIO 240mm",
    "Gabinete Mid-Tower ATX",
    "Gabinete Compacto mATX",
    *list(_PLUGINS_POR_ROTULO.keys()),
]


def _exportar_com_preview(
    objeto, prefixo: str, rotulo_formato: str, extra: str = ""
) -> tuple[str, str, str]:
    """
    Exporta o modelo no formato escolhido (para download) e garante um preview
    `.glb` para renderização PBR confiável no `gr.Model3D`.
    """
    formato = ROTULOS_FORMATO.get(rotulo_formato, "glb")
    caminho_preview = gerar_caminho_saida(prefixo, extensao="glb")
    exportar_modelo(objeto, caminho_preview, formato="glb")

    if formato == "glb":
        caminho_download = caminho_preview
    else:
        caminho_export = gerar_caminho_saida(prefixo, extensao=formato)
        caminho_download = exportar_modelo(objeto, caminho_export, formato=formato)

    res_geometria = validar_geometria(objeto)
    res_preview = validar_glb(caminho_preview)
    res_geometria.tamanho_bytes = res_preview.tamanho_bytes
    telemetria = formatar_telemetria_markdown(
        res_geometria,
        formato=formato,
        tamanho_export_bytes=caminho_download.stat().st_size,
        extra=extra,
    )
    return str(caminho_preview), str(caminho_download), telemetria


def processar_peca_catalogo(
    tipo_peca: str,
    num_fans_gpu: int,
    num_pas_cooler: int,
    ram_rgb: bool,
    preset_pbr: str,
    acabamento_metal: str,
    usar_cores_custom: bool,
    cor_pcb: str,
    cor_metal: str,
    cor_rgb: str,
    imagem_custom: str | None,
    rotulo_formato: str,
) -> tuple[str, str, str]:
    limpar_saidas_antigas()

    try:
        mats = obter_materiais(
            preset=preset_pbr,
            cor_pcb=cor_pcb if usar_cores_custom else None,
            cor_metal=cor_metal if usar_cores_custom else None,
            cor_rgb=cor_rgb if usar_cores_custom else None,
            acabamento_metal=acabamento_metal,
        )

        if tipo_peca == 'Hard Disk (HD 3.5" Desktop)':
            prefixo = "hd_35_desktop"
            cena = construir_hard_disk(
                formato="3.5", materiais=mats, imagem_etiqueta=imagem_custom
            )
        elif tipo_peca == 'Hard Disk (HD 2.5" Notebook)':
            prefixo = "hd_25_notebook"
            cena = construir_hard_disk(
                formato="2.5", materiais=mats, imagem_etiqueta=imagem_custom
            )
        elif tipo_peca == "SSD NVMe M.2 2280":
            prefixo = "ssd_nvme_2280"
            cena = construir_ssd_nvme(materiais=mats)
        elif tipo_peca == "Memória RAM DDR4/DDR5":
            prefixo = "ram_rgb" if ram_rgb else "ram_padrao"
            cena = construir_memoria_ram(rgb=bool(ram_rgb), materiais=mats)
        elif tipo_peca == "Cooler 120mm":
            prefixo = f"cooler_120mm_{int(num_pas_cooler)}pas"
            cena = construir_cooler(num_pas=int(num_pas_cooler), materiais=mats)
        elif tipo_peca == "Placa de Vídeo (GPU)":
            fans = int(num_fans_gpu)
            prefixo = f"gpu_{fans}fan"
            cena = construir_gpu(
                num_fans=fans, imagem_backplate=imagem_custom, materiais=mats
            )
        elif tipo_peca == "Placa-Mãe ATX":
            prefixo = "placa_mae_atx"
            cena = construir_placa_mae(formato="ATX", materiais=mats)
        elif tipo_peca == "Placa-Mãe Micro-ATX (mATX)":
            prefixo = "placa_mae_matx"
            cena = construir_placa_mae(formato="mATX", materiais=mats)
        elif tipo_peca == "Fonte de Alimentação ATX (PSU)":
            prefixo = "fonte_atx_psu"
            cena = construir_fonte_psu(materiais=mats)
        elif tipo_peca == "Water Cooler AIO 240mm":
            prefixo = "water_cooler_aio_240"
            cena = construir_water_cooler(materiais=mats)
        elif tipo_peca == "Gabinete Mid-Tower ATX":
            prefixo = "gabinete_mid_tower"
            cena = construir_gabinete(formato="Mid-Tower ATX", materiais=mats)
        elif tipo_peca == "Gabinete Compacto mATX":
            prefixo = "gabinete_compacto_matx"
            cena = construir_gabinete(formato="Compacto mATX", materiais=mats)
        elif tipo_peca in _PLUGINS_POR_ROTULO:
            plugin_id = _PLUGINS_POR_ROTULO[tipo_peca]
            prefixo = f"plugin_{plugin_id}"
            cena = _REGISTRO_PLUGINS.construir_peca(plugin_id, materiais=mats)
        else:
            raise ValueError(f"Peça não suportada: {tipo_peca}")
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        raise gr.Error(str(exc)) from exc

    extra = f"Preset: **{preset_pbr}** ({acabamento_metal})"
    return _exportar_com_preview(cena, prefixo, rotulo_formato, extra=extra)


def processar_pc_builder(
    formato_gabinete: str,
    formato_placa_mae: str,
    qtd_ram: int,
    ram_rgb: bool,
    incluir_ssd: bool,
    formato_hd: str,
    opcao_gpu: str,
    qtd_coolers_frontais: int,
    incluir_cooler_traseiro: bool,
    incluir_water_cooler: bool,
    incluir_psu: bool,
    incluir_vidro: bool,
    fator_explosao: float,
    preset_pbr: str,
    acabamento_metal: str,
    rotulo_formato: str,
) -> tuple[str, str, str, str]:
    limpar_saidas_antigas()

    mapa_gpu = {
        "Triple Fan (28 cm)": 3,
        "Dual Fan (21 cm)": 2,
        "Sem GPU (Vídeo Integrado)": 0,
    }
    cfg = ConfiguracaoPC(
        formato_gabinete=formato_gabinete,
        formato_placa_mae=formato_placa_mae,
        qtd_ram=int(qtd_ram),
        ram_rgb=bool(ram_rgb),
        incluir_ssd_nvme=bool(incluir_ssd),
        formato_hd=formato_hd,
        gpu_fans=mapa_gpu.get(opcao_gpu, 3),
        qtd_coolers_frontais=int(qtd_coolers_frontais),
        incluir_cooler_traseiro=bool(incluir_cooler_traseiro),
        incluir_water_cooler=bool(incluir_water_cooler),
        incluir_psu=bool(incluir_psu),
        incluir_vidro_lateral=bool(incluir_vidro),
        fator_explosao=float(fator_explosao),
    )

    try:
        mats = obter_materiais(preset=preset_pbr, acabamento_metal=acabamento_metal)
        cena, relatorio = construir_pc_completo(cfg=cfg, materiais=mats)
    except (ValueError, RuntimeError) as exc:
        raise gr.Error(str(exc)) from exc

    modo_txt = "Explodido" if cfg.fator_explosao > 0 else "Montado"
    prefixo = f"pc_{cfg.formato_placa_mae.lower()}_{modo_txt.lower()}"
    preview, download, telemetria = _exportar_com_preview(
        cena,
        prefixo,
        rotulo_formato,
        extra=f"PC Builder: **{modo_txt}** | Preset: **{preset_pbr}**",
    )
    return preview, download, relatorio.formatar_markdown(), telemetria


def processar_imagem_v2(
    imagem_path: str | None,
    modo: str,
    usar_depth_ai: bool,
    backend_depth: str,
    remover_fundo: bool,
    simetrico_3d: bool,
    inverter_relevo: bool,
    largura_cm: float,
    profundidade_cm: float,
    espessura_base_cm: float,
    suavizacao_sigma: float,
    gama_profundidade: float,
    resolucao: int,
    rotulo_formato: str,
) -> tuple[str, str, Image.Image | None, str]:
    if not imagem_path:
        raise gr.Error("Por favor, faça upload de uma imagem (.jpg ou .png).")

    limpar_saidas_antigas()
    preview_depth: Image.Image | None = None
    detalhe_motor = "Extrusão CAD"

    try:
        if modo == "Sólido Texturizado + Relevo Suave":
            prefixo = "imagem_depth_ai" if usar_depth_ai else "imagem_relevo_lum"
            malha, preview_depth = imagem_para_solido_relevo_com_preview(
                imagem_path,
                largura_cm=float(largura_cm),
                profundidade_relevo=float(profundidade_cm),
                espessura_base=float(espessura_base_cm),
                resolucao=int(resolucao),
                suavizacao_sigma=float(suavizacao_sigma),
                simetrico_3d=bool(simetrico_3d),
                remover_fundo=bool(remover_fundo),
                usar_depth_ai=bool(usar_depth_ai),
                backend_depth=backend_depth,
                gama_profundidade=float(gama_profundidade),
                inverter_relevo=bool(inverter_relevo),
            )
            detalhe_motor = (
                f"Motor: **Depth Anything V2 ({backend_depth})**"
                if usar_depth_ai
                else "Motor: **Luminância (Nível 1)**"
            )
        else:
            prefixo = "imagem_extrusao_cad"
            malha = imagem_para_silhueta_solida(
                imagem_path,
                largura_cm=float(largura_cm),
                espessura_cm=float(profundidade_cm),
                remover_fundo=bool(remover_fundo),
            )
    except (RuntimeError, ValueError, FileNotFoundError) as exc:
        raise gr.Error(str(exc)) from exc

    preview_glb, arquivo_download, telemetria = _exportar_com_preview(
        malha, prefixo, rotulo_formato, extra=detalhe_motor
    )
    return preview_glb, arquivo_download, preview_depth, telemetria


def processar_reconstrucao_360(
    imagem_path: str | None,
    malha_externa_path: str | None,
    motor_rotulo: str,
    remover_fundo: bool,
    usar_depth_ai: bool,
    simetrico_verso: bool,
    garantir_watertight: bool,
    auto_orientar: bool,
    dimensao_max_cm: float,
    espessura_relativa: float,
    resolucao_voxel: int,
    preset_poligonos: str,
    rotulo_formato: str,
) -> tuple[str, str, str, str]:
    if not imagem_path and not malha_externa_path:
        raise gr.Error(
            "Envie uma imagem (.jpg/.png) para reconstrução 360° ou uma malha 3D "
            "(.glb/.obj/.stl) para pós-processamento automático."
        )

    limpar_saidas_antigas()
    alvo_tri = PRESETS_POLIGONOS.get(preset_poligonos, 0)

    try:
        if malha_externa_path:
            bruta = trimesh.load(malha_externa_path, force="scene")
            malha_final, rel_pos = pos_processar_malha_360(
                bruta,
                dimensao_max_cm=float(dimensao_max_cm),
                alvo_triangulos=alvo_tri,
                garantir_watertight=bool(garantir_watertight),
                auto_orientar=bool(auto_orientar),
                eixo_vertical="Y",
            )
            prefixo = "malha_pos_processada_360"
            detalhe = "Modo: **Pós-Processamento de Malha Externa**"
        else:
            res360 = reconstruir_imagem_360(
                caminho_img=imagem_path,
                motor=motor_rotulo,
                dimensao_max_cm=float(dimensao_max_cm),
                espessura_relativa=float(espessura_relativa),
                resolucao_voxel=int(resolucao_voxel),
                alvo_triangulos=alvo_tri,
                remover_fundo=bool(remover_fundo),
                usar_depth_ai=bool(usar_depth_ai),
                simetrico_verso=bool(simetrico_verso),
                garantir_watertight=bool(garantir_watertight),
                auto_orientar=bool(auto_orientar),
            )
            malha_final = res360.malha
            rel_pos = res360.relatorio_pos
            prefixo = f"reconstrucao_360_{res360.motor_utilizado}"
            detalhe = f"Motor 360°: **{res360.motor_utilizado}**"
    except (RuntimeError, ValueError, FileNotFoundError) as exc:
        raise gr.Error(str(exc)) from exc

    preview, download, telemetria = _exportar_com_preview(
        malha_final, prefixo, rotulo_formato, extra=detalhe
    )
    return preview, download, rel_pos.formatar_markdown(), telemetria


_BACKENDS = detectar_backends_disponiveis()
_RESUMO_BACKENDS = (
    f"ONNX Runtime: {'OK' if _BACKENDS['onnx'] else 'Indisponível'} | "
    f"PyTorch/Transformers: {'OK' if _BACKENDS['torch'] else 'Opcional'}"
)
_HARDWARE_IA = detectar_hardware_ia()
_OPCOES_FORMATO = list(ROTULOS_FORMATO.keys())

# ==========================================
# INTERFACE VISUAL (GRADIO — v2.5)
# ==========================================
with gr.Blocks(title="mak3d Studio v2.5 - Plataforma 3D, PC Builder, IA 360° & Plugins") as app:
    gr.Markdown("# 🛠️ mak3d Studio v2.5 — Motor 3D PBR, PC Builder, Depth AI, 360° & Plugins")
    gr.Markdown(
        "Modelagem paramétrica CSG (`Manifold3D`), **Plugins dinâmicos**, **PC Builder** com `MountPoints`, "
        "**Depth Anything V2**, **Reconstrução 360°** e exportação multi-formato (também disponível via CLI e API REST)."
    )

    with gr.Tabs():
        # ABA 1: CATÁLOGO DE HARDWARE
        with gr.Tab("🖥️ Catálogo de Hardware"):
            with gr.Row():
                with gr.Column(scale=1):
                    seletor_peca = gr.Dropdown(
                        choices=OPCOES_HARDWARE,
                        value="Placa de Vídeo (GPU)",
                        label="Selecione a Peça",
                    )
                    slider_fans = gr.Slider(
                        minimum=2,
                        maximum=3,
                        step=1,
                        value=3,
                        label="Quantidade de Ventoinhas (GPU)",
                    )
                    slider_pas = gr.Slider(
                        minimum=5,
                        maximum=11,
                        step=1,
                        value=9,
                        label="Quantidade de Pás (Cooler 120mm)",
                    )
                    check_ram_rgb = gr.Checkbox(
                        value=True,
                        label="Barra de Iluminação RGB (Memória RAM)",
                    )

                    with gr.Accordion("🎨 Customização PBR & Personalização", open=False):
                        preset_pbr = gr.Dropdown(
                            choices=list(PRESETS_PBR.keys()),
                            value="Padrão (Stealth Dark)",
                            label="Preset de Materiais PBR",
                        )
                        acabamento_metal = gr.Dropdown(
                            choices=list(ACABAMENTOS_METAL.keys()),
                            value="Escovado",
                            label="Acabamento Metálico",
                        )
                        check_cores_custom = gr.Checkbox(
                            value=False,
                            label="Sobrescrever cores do preset manualmente",
                        )
                        with gr.Row():
                            cor_pcb = gr.ColorPicker(value="#0D0D12", label="Cor PCB")
                            cor_metal = gr.ColorPicker(value="#24262B", label="Cor Metal")
                            cor_rgb = gr.ColorPicker(value="#1AE6FF", label="Cor RGB")
                        img_custom_peca = gr.Image(
                            type="filepath",
                            label="Imagem Opcional (Backplate GPU ou Etiqueta HD)",
                        )

                    formato_peca = gr.Dropdown(
                        choices=_OPCOES_FORMATO,
                        value=_OPCOES_FORMATO[0],
                        label="Formato de Exportação",
                    )
                    btn_gerar_peca = gr.Button(
                        "Gerar Modelo 3D", variant="primary"
                    )

                with gr.Column(scale=2):
                    visor_peca = gr.Model3D(
                        label="Visualizador 3D Interativo (Arraste para girar / Scroll para zoom)",
                        height=460,
                    )
                    download_peca = gr.File(label="Download do Arquivo Exportado")
                    status_peca = gr.Markdown("")

            btn_gerar_peca.click(
                fn=processar_peca_catalogo,
                inputs=[
                    seletor_peca,
                    slider_fans,
                    slider_pas,
                    check_ram_rgb,
                    preset_pbr,
                    acabamento_metal,
                    check_cores_custom,
                    cor_pcb,
                    cor_metal,
                    cor_rgb,
                    img_custom_peca,
                    formato_peca,
                ],
                outputs=[visor_peca, download_peca, status_peca],
            )

        # ABA 2: PC BUILDER (MONTADOR DE CENA 3D)
        with gr.Tab("🧩 PC Builder (Montador 3D)"):
            with gr.Row():
                with gr.Column(scale=1):
                    pc_gabinete = gr.Dropdown(
                        choices=list(ESPECIFICACOES_GABINETE.keys()),
                        value="Mid-Tower ATX",
                        label="Gabinete",
                    )
                    pc_placa_mae = gr.Radio(
                        choices=["ATX", "mATX"],
                        value="ATX",
                        label="Formato da Placa-Mãe",
                    )
                    pc_gpu = gr.Dropdown(
                        choices=[
                            "Triple Fan (28 cm)",
                            "Dual Fan (21 cm)",
                            "Sem GPU (Vídeo Integrado)",
                        ],
                        value="Triple Fan (28 cm)",
                        label="Placa de Vídeo (GPU)",
                    )
                    pc_ram_qtd = gr.Radio(
                        choices=[1, 2, 4],
                        value=2,
                        label="Módulos de Memória RAM",
                    )
                    pc_ram_rgb = gr.Checkbox(value=True, label="RAM com Iluminação RGB")
                    pc_ssd = gr.Checkbox(value=True, label="SSD NVMe M.2 2280")
                    pc_hd = gr.Radio(
                        choices=["3.5", "2.5", "Nenhum"],
                        value="3.5",
                        label="Hard Disk na Baia Inferior",
                    )
                    pc_coolers_frontais = gr.Slider(
                        minimum=0,
                        maximum=3,
                        step=1,
                        value=3,
                        label="Coolers Frontais 120mm",
                    )
                    with gr.Row():
                        pc_cooler_traseiro = gr.Checkbox(
                            value=True, label="Cooler Traseiro"
                        )
                        pc_water_cooler = gr.Checkbox(
                            value=True, label="Water Cooler AIO 240mm"
                        )
                    with gr.Row():
                        pc_psu = gr.Checkbox(value=True, label="Fonte ATX (PSU)")
                        pc_vidro = gr.Checkbox(
                            value=True, label="Painel de Vidro Lateral"
                        )
                    pc_explosao = gr.Slider(
                        minimum=0.0,
                        maximum=1.0,
                        step=0.1,
                        value=0.0,
                        label="Vista Explodida (0.0 = Montado | 1.0 = Explodido)",
                    )
                    pc_preset_pbr = gr.Dropdown(
                        choices=list(PRESETS_PBR.keys()),
                        value="Padrão (Stealth Dark)",
                        label="Preset PBR do Setup",
                    )
                    pc_acabamento = gr.Dropdown(
                        choices=list(ACABAMENTOS_METAL.keys()),
                        value="Escovado",
                        label="Acabamento Metálico",
                    )
                    pc_formato = gr.Dropdown(
                        choices=_OPCOES_FORMATO,
                        value=_OPCOES_FORMATO[0],
                        label="Formato de Exportação",
                    )
                    btn_montar_pc = gr.Button(
                        "Montar PC 3D Completo", variant="primary"
                    )

                with gr.Column(scale=2):
                    visor_pc = gr.Model3D(
                        label="Cena 3D do PC Montado (Hierarquia de Nós Preservada)",
                        height=500,
                    )
                    compat_pc = gr.Markdown("")
                    download_pc = gr.File(label="Download da Cena do PC")
                    status_pc = gr.Markdown("")

            btn_montar_pc.click(
                fn=processar_pc_builder,
                inputs=[
                    pc_gabinete,
                    pc_placa_mae,
                    pc_ram_qtd,
                    pc_ram_rgb,
                    pc_ssd,
                    pc_hd,
                    pc_gpu,
                    pc_coolers_frontais,
                    pc_cooler_traseiro,
                    pc_water_cooler,
                    pc_psu,
                    pc_vidro,
                    pc_explosao,
                    pc_preset_pbr,
                    pc_acabamento,
                    pc_formato,
                ],
                outputs=[visor_pc, download_pc, compat_pc, status_pc],
            )

        # ABA 3: IMAGEM (.JPG / .PNG) -> SÓLIDO 3D (NÍVEL 1 & FASE 2 DEPTH AI)
        with gr.Tab("🖼️ Imagem -> Sólido 3D (Depth AI)"):
            with gr.Row():
                with gr.Column(scale=1):
                    input_img = gr.Image(
                        type="filepath", label="Upload da Imagem (.jpg ou .png)"
                    )
                    modo_img = gr.Radio(
                        choices=[
                            "Sólido Texturizado + Relevo Suave",
                            "Extrusão de Contorno Recortado (CAD)",
                        ],
                        value="Sólido Texturizado + Relevo Suave",
                        label="Modo de Conversão",
                    )
                    check_depth_ai = gr.Checkbox(
                        value=any(_BACKENDS.values()),
                        label="Usar IA de Profundidade (Depth Anything V2)",
                    )
                    select_backend = gr.Dropdown(
                        choices=["auto", "onnx", "torch"],
                        value="auto",
                        label=f"Backend Depth AI ({_RESUMO_BACKENDS})",
                    )
                    check_rembg = gr.Checkbox(
                        value=True,
                        label="Remover Fundo Automaticamente (IA rembg / u2net)",
                    )
                    check_simetrico = gr.Checkbox(
                        value=False,
                        label="Volume Dupla-Face Simétrico (Relevo Frente e Verso)",
                    )
                    check_inverter = gr.Checkbox(
                        value=False,
                        label="Inverter Profundidade (Relevo Negativo / Entalhe)",
                    )
                    largura_slider = gr.Slider(
                        2.0, 30.0, value=12.0, step=0.5, label="Largura (cm)"
                    )
                    prof_slider = gr.Slider(
                        0.05,
                        2.0,
                        value=0.45,
                        step=0.05,
                        label="Altura do Relevo / Espessura CAD (cm)",
                    )
                    base_slider = gr.Slider(
                        0.05,
                        1.5,
                        value=0.25,
                        step=0.05,
                        label="Espessura da Base Sólida (cm)",
                    )
                    sigma_slider = gr.Slider(
                        0.0,
                        4.0,
                        value=1.2,
                        step=0.2,
                        label="Suavização Gaussiana (Sigma)",
                    )
                    gama_slider = gr.Slider(
                        0.3,
                        3.0,
                        value=1.0,
                        step=0.1,
                        label="Gama / Contraste de Profundidade",
                    )
                    res_slider = gr.Slider(
                        40,
                        250,
                        value=150,
                        step=10,
                        label="Resolução da Malha (detalhe do relevo)",
                    )
                    formato_img = gr.Dropdown(
                        choices=_OPCOES_FORMATO,
                        value=_OPCOES_FORMATO[0],
                        label="Formato de Exportação",
                    )
                    btn_gerar_img = gr.Button(
                        "Converter Imagem para 3D", variant="primary"
                    )

                with gr.Column(scale=2):
                    visor_img = gr.Model3D(
                        label="Preview 3D do Sólido Gerado", height=420
                    )
                    download_img = gr.File(label="Download do Arquivo Exportado")
                    preview_profundidade = gr.Image(
                        label="Mapa de Profundidade 2D Utilizado (Inferno)",
                        height=210,
                        interactive=False,
                    )
                    status_img = gr.Markdown("")

            btn_gerar_img.click(
                fn=processar_imagem_v2,
                inputs=[
                    input_img,
                    modo_img,
                    check_depth_ai,
                    select_backend,
                    check_rembg,
                    check_simetrico,
                    check_inverter,
                    largura_slider,
                    prof_slider,
                    base_slider,
                    sigma_slider,
                    gama_slider,
                    res_slider,
                    formato_img,
                ],
                outputs=[visor_img, download_img, preview_profundidade, status_img],
            )

        # ABA 4: RECONSTRUÇÃO 360° VOLUMÉTRICA & WORKERS IA (FASE 5 — v2.0)
        with gr.Tab("🌐 Reconstrução 360° IA (v2.0)"):
            gr.Markdown(_HARDWARE_IA.formatar_markdown())
            with gr.Row():
                with gr.Column(scale=1):
                    img_360 = gr.Image(
                        type="filepath",
                        label="Upload de Imagem Única (.jpg / .png) para Reconstrução 360°",
                    )
                    malha_externa_360 = gr.File(
                        label="Opcional: Upload de Malha 3D (.glb/.obj/.stl) apenas para Pós-Processamento",
                        file_types=[".glb", ".gltf", ".obj", ".stl"],
                    )
                    motor_360 = gr.Dropdown(
                        choices=list(MOTORES_360.keys()),
                        value=list(MOTORES_360.keys())[0],
                        label="Motor de Reconstrução 360°",
                    )
                    with gr.Row():
                        check_rembg_360 = gr.Checkbox(
                            value=True, label="Remover Fundo (rembg)"
                        )
                        check_depth_360 = gr.Checkbox(
                            value=False, label="Modular com Depth AI"
                        )
                    with gr.Row():
                        check_sim_360 = gr.Checkbox(
                            value=True, label="Verso Orgânico Simétrico"
                        )
                        check_wt_360 = gr.Checkbox(
                            value=True, label="Reparo Watertight"
                        )
                    check_orient_360 = gr.Checkbox(
                        value=True,
                        label="Auto-Orientar e Apoiar na Base (Y = 0)",
                    )
                    dim_max_360 = gr.Slider(
                        5.0, 40.0, value=15.0, step=0.5, label="Dimensão Máxima Final (cm)"
                    )
                    esp_rel_360 = gr.Slider(
                        0.15,
                        1.0,
                        value=0.35,
                        step=0.05,
                        label="Espessura Volumétrica Relativa 360°",
                    )
                    voxel_360 = gr.Slider(
                        32,
                        128,
                        value=76,
                        step=4,
                        label="Resolução Volumétrica (Marching Cubes)",
                    )
                    poligonos_360 = gr.Dropdown(
                        choices=list(PRESETS_POLIGONOS.keys()),
                        value="Mid-Poly (~25k triângulos)",
                        label="Alvo de Decimação (Triângulos)",
                    )
                    formato_360 = gr.Dropdown(
                        choices=_OPCOES_FORMATO,
                        value=_OPCOES_FORMATO[0],
                        label="Formato de Exportação",
                    )
                    btn_gerar_360 = gr.Button(
                        "Reconstruir Sólido 360°", variant="primary"
                    )

                with gr.Column(scale=2):
                    visor_360 = gr.Model3D(
                        label="Preview 3D do Sólido 360° (Sem Borda Retangular)",
                        height=480,
                    )
                    relatorio_360 = gr.Markdown("")
                    download_360 = gr.File(label="Download do Modelo 360°")
                    status_360 = gr.Markdown("")

            btn_gerar_360.click(
                fn=processar_reconstrucao_360,
                inputs=[
                    img_360,
                    malha_externa_360,
                    motor_360,
                    check_rembg_360,
                    check_depth_360,
                    check_sim_360,
                    check_wt_360,
                    check_orient_360,
                    dim_max_360,
                    esp_rel_360,
                    voxel_360,
                    poligonos_360,
                    formato_360,
                ],
                outputs=[visor_360, download_360, relatorio_360, status_360],
            )

if __name__ == "__main__":
    app.launch(inbrowser=True)
