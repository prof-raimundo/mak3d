# Documentação Técnica e PRD — mak3d Studio (MVP v1.0)

**Projeto:** mak3d Studio — Motor Procedural & Visão Computacional para Geração de Modelos 3D (`.glb`)  
**Versão do Documento:** 1.0 (Baseline MVP)  
**Data:** 25 de Novembro de 2026  
**Ambiente Base:** Python 3.14 (Windows x64) | Caminho Raiz: `C:\DevProjetcs\mak3d\`

---

## 1. Visão Geral do Produto (Product Overview)

### 1.1. Declaração do Problema
A criação de ativos 3D no formato padrão da web e motores gráficos (`glTF 2.0 / .glb`) exige normalmente modelagem manual complexa em softwares CAD/DCC (como Blender ou SolidWorks) ou dependência de APIs pagas em nuvem. Para catálogos de hardware de computadores e prototipagem rápida a partir de imagens 2D, falta uma solução local, automatizada, parametrizável e capaz de gerar malhas sólidas fechadas (*watertight*) com materiais físicos realistas (PBR).

### 1.2. Proposta de Valor
O **mak3d Studio** é uma aplicação híbrida desenvolvida em Python que combina **modelagem procedural paramétrica (CSG)** com **reconstrução volumétrica a partir de imagens 2D (`.jpg` / `.png`)**, entregando modelos `.glb` prontos para visualização web, jogos, catálogos técnicos ou impressão 3D por meio de uma interface gráfica interativa.

### 1.3. Público-Alvo e Casos de Uso
* **Desenvolvedores Web e de Jogos (Three.js, Unity, Unreal):** Geração rápida de ativos *Low/Mid-Poly* leves com materiais PBR nativos.
* **Integradores e Lojas de Hardware:** Criação de catálogos visuais 3D interativos de componentes de PC (HDs, SSDs, RAM, GPUs, Coolers).
* **Designers e Makers:** Conversão de logotipos, adesivos e fotos de componentes em sólidos 3D texturizados e fechados.

---

## 2. Requisitos do Produto (PRD)

### 2.1. Requisitos Funcionais (RF)

| ID | Requisito | Descrição Técnica | Status (MVP) |
| :--- | :--- | :--- | :---: |
| **RF-01** | **Exportação Binária `.glb`** | Exportar cenas e malhas no padrão `glTF 2.0 Binary (.glb)` contendo geometria, normais, mapeamento UV e materiais PBR embutidos. | Concluído |
| **RF-02** | **Operações Booleanas Reais (CSG)** | Executar união, diferença (furos cilíndricos e cortes retangulares) e escavações reais via motor `Manifold3D`, garantindo malhas *watertight*. | Concluído |
| **RF-03** | **Catálogo Paramétrico de Hardware** | Gerar componentes de PC com medidas proporcionais reais: Hard Disk (3.5" e 2.5"), SSD NVMe M.2 2280, Memória RAM DDR4/DDR5 RGB, Cooler 120mm e Placa de Vídeo (Dual/Triple Fan). | Concluído |
| **RF-04** | **Materiais PBR Nativos** | Aplicar propriedades físicas de metalicidade (`metallicFactor`), rugosidade (`roughnessFactor`) e emissividade (`emissiveFactor` para RGB). | Concluído |
| **RF-05** | **Remoção Automática de Fundo (IA)** | Isolar o objeto principal de imagens `.jpg`/`.png` usando segmentação neural offline (`rembg` / `u2net`) antes da reconstrução 3D. | Concluído |
| **RF-06** | **Reconstrução Imagem -> Sólido 3D** | Suportar dois modos de conversão: (a) **Sólido Texturizado + Relevo Suave** (malha dupla-face fechada com filtro Gaussiano e UV mapping) e (b) **Extrusão de Contorno CAD** (vetorização de silhueta via `skimage` + `shapely`). | Concluído |
| **RF-07** | **Interface Web Local Interativa** | Fornecer UI baseada em `Gradio` com controles paramétricos, upload de imagem, visualizador 3D interativo (`gr.Model3D`) e download direto. | Concluído |

### 2.2. Requisitos Não Funcionais (RNF)
* **RNF-01 (Execução Local / Offline):** Todo o processamento geométrico, booleano e de segmentação de imagem deve rodar localmente sem envio de dados para servidores externos.
* **RNF-02 (Compatibilidade de Runtime):** Compatível com Python 3.14 (x64) em ambiente Windows utilizando *wheels* binárias pré-compiladas.
* **RNF-03 (Integridade de Malha):** Todas as malhas geradas por CSG ou reconstrução de imagem devem possuir normais consistentes (`fix_normals()`) e volume fechado sem faces abertas.
* **RNF-04 (Performance Interativa):** A geração de peças paramétricas deve levar menos de 2 segundos e a conversão de imagens em resolução padrão (`150x150`) menos de 5 segundos em CPU.

---

## 3. Arquitetura do Sistema e Stack Tecnológica

### 3.1. Stack de Bibliotecas

| Camada | Biblioteca / Ferramenta | Versão Validada | Função no Sistema |
| :--- | :--- | :---: | :--- |
| **Núcleo 3D & glTF** | `trimesh` | `5.2.2` | Criação de primitivas, cenas, materiais PBR, mapeamento UV e exportação `.glb`. |
| **Motor Booleano (CSG)** | `manifold3d` | `3.5.5` | Operações booleanas de alta precisão e garantia de malhas *manifold*. |
| **Computação Numérica** | `numpy` / `scipy` | `2.5.5` / `1.18.1` | Manipulação de matrizes de vértices, transformações espaciais e `gaussian_filter`. |
| **Visão Computacional** | `scikit-image` / `Pillow` | `0.26.0` / `12.3.0` | Extração de contornos (`marching squares`), manipulação de canais RGBA e luminância. |
| **Segmentação IA** | `rembg` / `onnxruntime` | Latest (py3.14) | Remoção automática de fundo via modelo `u2net.onnx`. |
| **Geometria Planar** | `shapely` / `mapbox-earcut` | `2.2.0` / `2.1.0` | Simplificação topológica de polígonos 2D e triangulação para extrusão 3D. |
| **Interface Gráfica** | `gradio` | Latest (py3.14) | Servidor web local, formulários reativos e renderizador WebGL (`gr.Model3D`). |

### 3.2. Estrutura de Diretórios do Projeto

```text
C:\DevProjetcs\mak3d\
├── app_mak3d.py             # Ponto de entrada da Interface Visual (Gradio Studio v2)
├── catalogo_3d.py           # Geradores paramétricos de hardware (HD, SSD, RAM, GPU) e materiais PBR
├── motor_imagem_v2.py       # Pipeline de Visão Computacional (rembg, sólido dupla-face, relevo Gaussiano)
├── gerar_hd.py              # Script legado (protótipo inicial Low Poly)
├── gerar_hd_v2.py           # Script legado (protótipo HD com materiais PBR)
├── core/                    # Módulos utilitários base (csg_utils.py, materiais.py)
├── pecas/                   # Módulos isolados por componente (cooler.py, etc.)
└── saida_glb/               # Diretório de saída dos arquivos .glb gerados
```

---

## 4. Pipelines Técnicos Detalhados

### 4.1. Pipeline de Hardware Procedural (CSG + PBR)
1. **Instanciação de Cena:** Inicialização de `trimesh.Scene()` com sistema de coordenadas em centímetros (`cm`).
2. **Modelagem Base:** Criação de primitivas (`box`, `cylinder`) nas dimensões padrão de indústria (ex: M.2 2280 = `2.2 x 8.0 cm`, HD 3.5" = `10.16 x 14.6 x 2.61 cm`).
3. **Subtrações Booleanas (`Manifold3D`):**
   * *SSD NVMe / RAM:* Cortes reais nos entalhes de chaveamento (*M-Key* e chanfro DDR) e furo semicircular de fixação M2.
   * *Cooler / GPU:* Escavação cilíndrica dos túneis de ventilação no *shroud* e furos passantes de parafusos nos quatro cantos.
4. **Atribuição PBR:** Vinculação de `PBRMaterial` diferenciando dielétricos (PCB, plástico fosco), condutores (ouro nos contatos, cobre nos *heatpipes*, alumínio escovado) e emissivos (barras RGB).

### 4.2. Pipeline Imagem -> Sólido 3D (`motor_imagem_v2.py`)
1. **Pré-processamento & Segmentação:** Carregamento em `RGBA`. Se `remover_fundo=True`, execução do `rembg.remove()` gerando máscara alfa precisa.
2. **Fluxo A — Sólido Texturizado + Relevo Suave:**
   * Redimensionamento proporcional com filtro *Lanczos* para a grade `(resolucao, res_y)`.
   * Conversão para luminância normalizada `[0.0, 1.0]` multiplicada pela máscara alfa e suavizada via `scipy.ndimage.gaussian_filter(sigma)`.
   * Construção de duas malhas de vértices: **Face Frontal (`+Z`)** modulada pelo mapa de altura e **Face Traseira (`-Z`)** plana ou simétrica (`simetrico_3d=True`).
   * **Costura Perimetral:** Geração de triângulos conectando as 4 bordas (superior, inferior, esquerda, direita) entre a face frontal e traseira, fechando o volume.
   * Mapeamento `TextureVisuals` com `alphaMode="MASK"` para recortar áreas transparentes na renderização PBR.
3. **Fluxo B — Extrusão de Contorno Recortado (CAD):**
   * Binarização do canal alfa (`alpha > 128`) com *padding* de segurança.
   * Detecção de contorno via `skimage.measure.find_contours`.
   * Conversão para `shapely.geometry.Polygon`, simplificação topológica (`simplify`) e extrusão sólida via `trimesh.creation.extrude_polygon`.

---

## 5. Especificação da Interface do Usuário (UI/UX)

A interface (`app_mak3d.py`) opera localmente em `http://127.0.0.1:7860` dividida em duas abas principais:

1. **Aba `Catálogo de Hardware`:**
   * **Controles:** Seletor de peça (`Hard Disk 3.5"`, `SSD NVMe M.2 2280`, `Memória RAM RGB`, `Placa de Vídeo GPU`) e slider dinâmico de ventoinhas (`2` a `3`).
   * **Saída:** Renderizador WebGL `gr.Model3D` com rotação orbital, zoom e botão de download do `.glb`.
2. **Aba `Imagem -> Sólido 3D (Nível 1)`:**
   * **Controles:** Upload de arquivo (`.jpg`/`.png`), seletor de modo (`Sólido Texturizado` vs. `Extrusão CAD`), checkboxes para `Remover Fundo (IA rembg)` e `Volume Dupla-Face`, e sliders de `Largura (cm)`, `Profundidade/Espessura (cm)`, `Suavização (Sigma)` e `Resolução da Malha`.
   * **Saída:** Preview 3D imediato do sólido texturizado pronto para exportação.

---

## 6. Guia de Instalação e Execução

### 6.1. Dependências do Ambiente
```powershell
python -m pip install trimesh numpy scipy manifold3d pillow shapely scikit-image mapbox-earcut gradio rembg onnxruntime
```

### 6.2. Inicialização do Sistema
```powershell
cd C:\DevProjetcs\mak3d
python app_mak3d.py
```

---

## 7. Roadmap de Evolução (Pós-MVP)

| Fase | Versão | Entregas Planejadas | Complexidade |
| :--- | :---: | :--- | :---: |
| **Fase 2: Profundidade Neural** | `v1.2` | Substituir o mapa de altura por luminância pelo modelo **Depth Anything V2** (`transformers`), permitindo reconstrução de profundidade real independente de iluminação/cor da foto. | Média |
| **Fase 3: Montador de Cena (PC Builder)** | `v1.5` | Adicionar Placa-Mãe ATX, Fonte e Gabinete ao catálogo, permitindo encaixar automaticamente RAM, SSD, HD e GPU nos slots correspondentes em uma única cena `.glb`. | Média |
| **Fase 4: Customização PBR Dinâmica** | `v1.8` | Seletores de cor na UI para personalizar cores do PCB, acabamento metálico (ouro, níquel, anodizado) e iluminação RGB antes de exportar. | Baixa |
| **Fase 5: Reconstrução 360° via IA** | `v2.0` | Integração opcional com modelos *Single-Image-to-3D* (`TripoSR` / `InstantMesh`) com aceleração GPU (CUDA) para reconstrução volumétrica completa de objetos complexos. | Alta |
