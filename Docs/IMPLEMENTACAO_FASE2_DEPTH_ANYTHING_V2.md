# Especificação e Implementação — Fase 2: Motor de Profundidade IA (`Depth Anything V2`)

**Status:** **Implementado e Validado (`v1.2.0`+)**  
**Módulos:** `motor_depth_v2.py`, `motor_imagem_v2.py`, `app_mak3d.py`, `tests/test_depth_v2.py`

---

## 1. Objetivo Técnico
Na Fase 1 (Nível 1), a altura `Z` da malha 3D era calculada a partir da **luminância (brilho)** da imagem. Embora funcional para logotipos e gravações, em fotografias reais de hardware isso causa distorções (ex.: uma etiqueta branca no centro de um HD preto salta para fora como uma torre, enquanto a carcaça escura afunda).

Na **Fase 2**, implementamos a **Estimativa de Profundidade Monocular por Deep Learning** com **Depth Anything V2 Small**, utilizando arquitetura **multi-backend**:

1. **Backend Padrão — ONNX Runtime (`onnx`):** Executa `onnx-community/depth-anything-v2-small` (`onnx/model.onnx`, ~95 MB) diretamente sobre o `onnxruntime` já instalado no Python `3.14.5`, sem exigir instalação de PyTorch (>2 GB), com cache automático via `huggingface_hub` e suporte a provedores CUDA / DirectML / CPU.
2. **Backend Opcional — PyTorch / Transformers (`torch`):** Executa `depth-anything/Depth-Anything-V2-Small-hf` via Hugging Face `transformers` caso o usuário instale `[ai-torch]` para uso em GPU NVIDIA CUDA.

---

## 2. Melhorias Técnicas Aplicadas na Implementação Real

Em relação ao rascunho inicial da Fase 2, quatro otimizações críticas foram incorporadas em `motor_depth_v2.py` e `motor_imagem_v2.py`:

1. **Composição sobre Fundo Cinza Neutro (`compor_rgb_neutro`):** Antes de enviar uma imagem RGBA recortada pelo `rembg` para o modelo neural, áreas transparentes são compostas sobre cinza neutro `(128, 128, 128)`, evitando que pixels invisíveis com RGB residual preto/branco contaminem o mapa de profundidade.
2. **Resolução Proporcional Múltipla de 14 (`calcular_dimensoes_multiplo_14`):** A inferência ocorre sobre a imagem em alta resolução redimensionada proporcionalmente para múltiplos de 14 (tamanho de patch do backbone DINOv2, lado máximo `518px`), preservando detalhes semânticos antes da amostragem na grade 3D.
3. **Normalização Robusta Mascarada pelo Canal Alfa (`normalizar_mapa_profundidade`):** Os limites de normalização utilizam percentis `2%–98%` calculados **exclusivamente sobre pixels do objeto (`alfa > 0.5`)**, impedindo que o fundo achate o relevo ou que outliers nas bordas criem picos artificiais. Suporta ajuste de **Gama/Contraste** e **Inversão Z**.
4. **Construção Vetorizada e Preservação UV (`motor_imagem_v2.py`):** As faces da malha dupla-face fechada (*watertight*) são construídas inteiramente via NumPy (sem laços duplos em Python) e instanciadas com `trimesh.Trimesh(..., process=False)` para manter correspondência exata 1:1 entre vértices e coordenadas UV.

---

## 3. Instalação e Uso Offline

### Backend Padrão (ONNX Runtime — já incluso em `requirements.txt`)
```powershell
python -m pip install onnxruntime huggingface-hub
```
Na primeira geração com **Depth Anything V2** ativado, o arquivo `onnx/model.onnx` é baixado automaticamente para o cache do Hugging Face Hub e reutilizado offline nas execuções seguintes.

Para fornecer o modelo ONNX manualmente (ambiente 100% sem internet), salve o arquivo em:
* `C:\DevProjetcs\mak3d\models\depth_anything_v2_small.onnx`, **ou**
* defina a variável de ambiente `MAK3D_DEPTH_ONNX_PATH`.

### Backend Opcional (PyTorch / Transformers com CUDA)
```powershell
python -m pip install -e ".[ai-torch]"
```

---

## 4. API Principal e Validação

* `motor_depth_v2.detectar_backends_disponiveis()` — identifica disponibilidade de `onnx` e `torch`.
* `motor_depth_v2.estimar_mapa_profundidade(imagem_pil, backend="auto", mascara_alfa=None, gama=1.0, inverter=False)` — retorna matriz `float32` normalizada `[0.0, 1.0]`.
* `motor_depth_v2.gerar_preview_profundidade(mapa_norm, mascara_alfa=None)` — gera visualização RGB (paleta perceptual Inferno) exibida na aba `Imagem -> Sólido 3D (Depth AI)` do `app_mak3d.py`.
* **Cobertura de Testes:** Validado por 7 testes dedicados em `tests/test_depth_v2.py` (incluindo teste ponta a ponta com sessão ONNX simulada comprovando que um chassi escuro com etiqueta branca não sofre extrusão artificial pela luminância).
