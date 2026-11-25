import gradio as gr
import trimesh
from catalogo_3d import (
    gerar_gpu,
    gerar_memoria_ram,
    gerar_ssd_nvme,
    imagem_para_relevo_3d,
    imagem_para_silhueta_3d,
    obter_materiais,
)
from core.paths import (
    garantir_diretorio_saida,
    gerar_caminho_saida,
    limpar_saidas_antigas,
)

garantir_diretorio_saida()


def gerar_hd_35(saida=None):
    saida_path = str(saida) if saida else str(gerar_caminho_saida("hd_35"))
    cena, m = trimesh.Scene(), obter_materiais()
    l, p, a = 10.16, 14.6, 2.61
    base = trimesh.creation.box(extents=(l, p, a * 0.65))
    base.visual.material = m["metal_escuro"]
    cena.add_geometry(base)

    disco = trimesh.creation.cylinder(radius=l * 0.42, height=0.12, sections=96)
    disco.apply_translation((0, p * 0.12, a * 0.45))
    disco.visual.material = m["aluminio"]
    cena.add_geometry(disco)

    cena.export(saida_path, file_type="glb")
    return saida_path


def processar_peca_catalogo(tipo_peca, num_fans_gpu):
    limpar_saidas_antigas()
    if tipo_peca == "Hard Disk (HD 3.5\")":
        return gerar_hd_35(gerar_caminho_saida("hd_custom"))
    elif tipo_peca == "SSD NVMe M.2 2280":
        caminho = str(gerar_caminho_saida("ssd_custom"))
        gerar_ssd_nvme(caminho)
        return caminho
    elif tipo_peca == "Memória RAM RGB":
        caminho = str(gerar_caminho_saida("ram_custom"))
        gerar_memoria_ram(caminho)
        return caminho
    elif tipo_peca == "Placa de Vídeo (GPU)":
        caminho = str(gerar_caminho_saida("gpu_custom"))
        gerar_gpu(caminho, num_fans=int(num_fans_gpu))
        return caminho
    raise gr.Error(f"Peça não suportada: {tipo_peca}")


def processar_imagem_para_3d(
    imagem_path, modo, largura_cm, profundidade_cm, resolucao
):
    if not imagem_path:
        raise gr.Error("Por favor, faça upload de uma imagem (.jpg ou .png).")

    limpar_saidas_antigas()
    saida = str(gerar_caminho_saida("modelo_da_imagem"))
    if modo == "Placa Texturizada + Relevo (Foto/Adesivo)":
        malha = imagem_para_relevo_3d(
            imagem_path,
            largura_cm=largura_cm,
            profundidade=profundidade_cm,
            resolucao=int(resolucao),
        )
    else:
        malha = imagem_para_silhueta_3d(
            imagem_path, largura_cm=largura_cm, espessura_cm=profundidade_cm
        )

    malha.export(saida, file_type="glb")
    return saida


# ==========================================
# INTERFACE VISUAL (GRADIO)
# ==========================================
with gr.Blocks(title="mak3d Studio - Gerador GLB") as app:
    gr.Markdown("# 🛠️ mak3d Studio — Gerador de Modelos 3D (.glb)")
    gr.Markdown(
        "Gere peças de hardware paramétricas ou converta imagens `.jpg`/`.png` em malhas 3D com materiais PBR."
    )

    with gr.Tabs():
        # ABA 1: CATÁLOGO DE HARDWARE
        with gr.Tab("🖥️ Catálogo de Hardware"):
            with gr.Row():
                with gr.Column(scale=1):
                    seletor_peca = gr.Dropdown(
                        choices=[
                            "Hard Disk (HD 3.5\")",
                            "SSD NVMe M.2 2280",
                            "Memória RAM RGB",
                            "Placa de Vídeo (GPU)",
                        ],
                        value="Placa de Vídeo (GPU)",
                        label="Selecione a Peça",
                    )
                    slider_fans = gr.Slider(
                        minimum=2,
                        maximum=3,
                        step=1,
                        value=3,
                        label="Quantidade de Ventoinhas (apenas GPU)",
                    )
                    btn_gerar_peca = gr.Button(
                        "Gerar Modelo 3D (.glb)", variant="primary"
                    )

                with gr.Column(scale=2):
                    visor_peca = gr.Model3D(
                        label="Visualizador 3D Interativo (Arraste para girar / Scroll para zoom)",
                        height=480,
                    )

            btn_gerar_peca.click(
                fn=processar_peca_catalogo,
                inputs=[seletor_peca, slider_fans],
                outputs=visor_peca,
            )

        # ABA 2: IMAGEM (.JPG / .PNG) -> 3D
        with gr.Tab("🖼️ Imagem (.jpg / .png) para 3D"):
            with gr.Row():
                with gr.Column(scale=1):
                    input_img = gr.Image(
                        type="filepath", label="Upload da Imagem (.jpg ou .png)"
                    )
                    modo_img = gr.Radio(
                        choices=[
                            "Placa Texturizada + Relevo (Foto/Adesivo)",
                            "Extrusão de Silhueta (Logotipo/Contorno)",
                        ],
                        value="Placa Texturizada + Relevo (Foto/Adesivo)",
                        label="Modo de Conversão",
                    )
                    largura_slider = gr.Slider(
                        2.0, 30.0, value=12.0, step=0.5, label="Largura (cm)"
                    )
                    prof_slider = gr.Slider(
                        0.05,
                        2.0,
                        value=0.25,
                        step=0.05,
                        label="Espessura / Altura do Relevo (cm)",
                    )
                    res_slider = gr.Slider(
                        40,
                        250,
                        value=120,
                        step=10,
                        label="Resolução da Malha (detalhe do relevo)",
                    )
                    btn_gerar_img = gr.Button(
                        "Converter Imagem para .GLB", variant="primary"
                    )

                with gr.Column(scale=2):
                    visor_img = gr.Model3D(
                        label="Preview 3D da Imagem Convertida", height=480
                    )

            btn_gerar_img.click(
                fn=processar_imagem_para_3d,
                inputs=[
                    input_img,
                    modo_img,
                    largura_slider,
                    prof_slider,
                    res_slider,
                ],
                outputs=visor_img,
            )

if __name__ == "__main__":
    app.launch(inbrowser=True)
