import gradio as gr
from PIL import Image

from core.exportador import ROTULOS_FORMATO, exportar_modelo
from core.materiais import ACABAMENTOS_METAL, PRESETS_PBR, obter_materiais
from core.paths import (
    garantir_diretorio_saida,
    gerar_caminho_saida,
    limpar_saidas_antigas,
)
from core.pecas import (
    construir_cooler,
    construir_gpu,
    construir_hard_disk,
    construir_memoria_ram,
    construir_ssd_nvme,
)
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

garantir_diretorio_saida()

OPCOES_HARDWARE = [
    'Hard Disk (HD 3.5" Desktop)',
    'Hard Disk (HD 2.5" Notebook)',
    "SSD NVMe M.2 2280",
    "Memória RAM DDR4/DDR5",
    "Cooler 120mm",
    "Placa de Vídeo (GPU)",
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
        else:
            raise ValueError(f"Peça não suportada: {tipo_peca}")
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        raise gr.Error(str(exc)) from exc

    extra = f"Preset: **{preset_pbr}** ({acabamento_metal})"
    return _exportar_com_preview(cena, prefixo, rotulo_formato, extra=extra)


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


_BACKENDS = detectar_backends_disponiveis()
_RESUMO_BACKENDS = (
    f"ONNX Runtime: {'OK' if _BACKENDS['onnx'] else 'Indisponível'} | "
    f"PyTorch/Transformers: {'OK' if _BACKENDS['torch'] else 'Opcional'}"
)
_OPCOES_FORMATO = list(ROTULOS_FORMATO.keys())

# ==========================================
# INTERFACE VISUAL (GRADIO — v1.4)
# ==========================================
with gr.Blocks(title="mak3d Studio - Gerador 3D PBR") as app:
    gr.Markdown("# 🛠️ mak3d Studio — Gerador de Modelos 3D (.glb / .stl / .obj / .gltf)")
    gr.Markdown(
        "Modelagem paramétrica com CSG (`Manifold3D`), customização **PBR** dinâmica, "
        "reconstrução 3D via **Depth Anything V2** e exportação multi-formato pronta para web ou impressão 3D."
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

        # ABA 2: IMAGEM (.JPG / .PNG) -> SÓLIDO 3D (NÍVEL 1 & FASE 2 DEPTH AI)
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

if __name__ == "__main__":
    app.launch(inbrowser=True)
