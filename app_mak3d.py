import gradio as gr

from core.paths import (
    garantir_diretorio_saida,
    gerar_caminho_saida,
    limpar_saidas_antigas,
)
from core.pecas import (
    gerar_cooler,
    gerar_gpu,
    gerar_hard_disk,
    gerar_memoria_ram,
    gerar_ssd_nvme,
)
from core.validador import validar_glb
from motor_imagem_v2 import (
    imagem_para_silhueta_solida,
    imagem_para_solido_relevo,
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


def _formatar_telemetria(caminho_glb: str) -> str:
    res = validar_glb(caminho_glb)
    tamanho_kb = (res.tamanho_bytes or 0) / 1024.0
    status_wt = "Sim (Watertight)" if res.todas_watertight else "Não"
    return (
        f"**Validação da Malha:** {res.num_geometrias} geometria(s) | "
        f"{res.total_vertices:,} vértices | {res.total_faces:,} triângulos | "
        f"Sólido fechado: **{status_wt}** | Tamanho: **{tamanho_kb:.1f} KB**"
    )


def processar_peca_catalogo(
    tipo_peca: str, num_fans_gpu: int, num_pas_cooler: int, ram_rgb: bool
) -> tuple[str, str]:
    limpar_saidas_antigas()

    if tipo_peca == 'Hard Disk (HD 3.5" Desktop)':
        caminho = str(gerar_caminho_saida("hd_35_desktop"))
        gerar_hard_disk(caminho, formato="3.5")
    elif tipo_peca == 'Hard Disk (HD 2.5" Notebook)':
        caminho = str(gerar_caminho_saida("hd_25_notebook"))
        gerar_hard_disk(caminho, formato="2.5")
    elif tipo_peca == "SSD NVMe M.2 2280":
        caminho = str(gerar_caminho_saida("ssd_nvme_2280"))
        gerar_ssd_nvme(caminho)
    elif tipo_peca == "Memória RAM DDR4/DDR5":
        sufixo = "ram_rgb" if ram_rgb else "ram_padrao"
        caminho = str(gerar_caminho_saida(sufixo))
        gerar_memoria_ram(caminho, rgb=bool(ram_rgb))
    elif tipo_peca == "Cooler 120mm":
        caminho = str(gerar_caminho_saida(f"cooler_120mm_{int(num_pas_cooler)}pas"))
        gerar_cooler(caminho, num_pas=int(num_pas_cooler))
    elif tipo_peca == "Placa de Vídeo (GPU)":
        fans = int(num_fans_gpu)
        caminho = str(gerar_caminho_saida(f"gpu_{fans}fan"))
        gerar_gpu(caminho, num_fans=fans)
    else:
        raise gr.Error(f"Peça não suportada: {tipo_peca}")

    return caminho, _formatar_telemetria(caminho)


def processar_imagem_v2(
    imagem_path: str | None,
    modo: str,
    remover_fundo: bool,
    simetrico_3d: bool,
    largura_cm: float,
    profundidade_cm: float,
    espessura_base_cm: float,
    suavizacao_sigma: float,
    resolucao: int,
) -> tuple[str, str]:
    if not imagem_path:
        raise gr.Error("Por favor, faça upload de uma imagem (.jpg ou .png).")

    limpar_saidas_antigas()
    if modo == "Sólido Texturizado + Relevo Suave":
        saida = str(gerar_caminho_saida("imagem_relevo_solido"))
        malha = imagem_para_solido_relevo(
            imagem_path,
            largura_cm=float(largura_cm),
            profundidade_relevo=float(profundidade_cm),
            espessura_base=float(espessura_base_cm),
            resolucao=int(resolucao),
            suavizacao_sigma=float(suavizacao_sigma),
            simetrico_3d=bool(simetrico_3d),
            remover_fundo=bool(remover_fundo),
        )
    else:
        saida = str(gerar_caminho_saida("imagem_extrusao_cad"))
        malha = imagem_para_silhueta_solida(
            imagem_path,
            largura_cm=float(largura_cm),
            espessura_cm=float(profundidade_cm),
            remover_fundo=bool(remover_fundo),
        )

    malha.export(saida, file_type="glb")
    return saida, _formatar_telemetria(saida)


# ==========================================
# INTERFACE VISUAL (GRADIO — v1.1)
# ==========================================
with gr.Blocks(title="mak3d Studio - Gerador GLB") as app:
    gr.Markdown("# 🛠️ mak3d Studio — Gerador de Modelos 3D (.glb)")
    gr.Markdown(
        "Gere peças de hardware paramétricas com CSG (`Manifold3D`) ou converta imagens "
        "`.jpg`/`.png` em sólidos 3D fechados (*watertight*) com materiais PBR."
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
                    btn_gerar_peca = gr.Button(
                        "Gerar Modelo 3D (.glb)", variant="primary"
                    )

                with gr.Column(scale=2):
                    visor_peca = gr.Model3D(
                        label="Visualizador 3D Interativo (Arraste para girar / Scroll para zoom)",
                        height=480,
                    )
                    status_peca = gr.Markdown("")

            btn_gerar_peca.click(
                fn=processar_peca_catalogo,
                inputs=[seletor_peca, slider_fans, slider_pas, check_ram_rgb],
                outputs=[visor_peca, status_peca],
            )

        # ABA 2: IMAGEM (.JPG / .PNG) -> SÓLIDO 3D (NÍVEL 1)
        with gr.Tab("🖼️ Imagem -> Sólido 3D (Nível 1)"):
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
                    check_rembg = gr.Checkbox(
                        value=True,
                        label="Remover Fundo Automaticamente (IA rembg / u2net)",
                    )
                    check_simetrico = gr.Checkbox(
                        value=False,
                        label="Volume Dupla-Face Simétrico (Relevo Frente e Verso)",
                    )
                    largura_slider = gr.Slider(
                        2.0, 30.0, value=12.0, step=0.5, label="Largura (cm)"
                    )
                    prof_slider = gr.Slider(
                        0.05,
                        2.0,
                        value=0.35,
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
                    res_slider = gr.Slider(
                        40,
                        250,
                        value=150,
                        step=10,
                        label="Resolução da Malha (detalhe do relevo)",
                    )
                    btn_gerar_img = gr.Button(
                        "Converter Imagem para .GLB", variant="primary"
                    )

                with gr.Column(scale=2):
                    visor_img = gr.Model3D(
                        label="Preview 3D do Sólido Gerado", height=480
                    )
                    status_img = gr.Markdown("")

            btn_gerar_img.click(
                fn=processar_imagem_v2,
                inputs=[
                    input_img,
                    modo_img,
                    check_rembg,
                    check_simetrico,
                    largura_slider,
                    prof_slider,
                    base_slider,
                    sigma_slider,
                    res_slider,
                ],
                outputs=[visor_img, status_img],
            )

if __name__ == "__main__":
    app.launch(inbrowser=True)
