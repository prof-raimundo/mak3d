# Documentação Técnica e PRD — mak3d Studio (`v2.5.0`)

**Projeto:** mak3d Studio — Plataforma Local 3D CSG, PC Builder, Visão Computacional 360°, CLI Batch, API REST & Plugins  
**Versão do Documento:** 2.5 (Roadmap Completo — Fases 0 a 6 Concluídas)  
**Data:** 25 de Novembro de 2026  
**Ambiente Base:** Python 3.14.5 (Windows x64) | Caminho Raiz: `C:\DevProjetcs\mak3d\`

---

## 1. Visão Geral do Produto (Product Overview)

### 1.1. Declaração do Problema
A criação de ativos 3D no padrão da web, motores gráficos (`glTF 2.0 / .glb`) e impressão 3D (`.stl`) exige normalmente modelagem manual em softwares CAD/DCC (Blender, SolidWorks) ou dependência de APIs pagas em nuvem. Para catálogos de hardware de computadores, composições de sistemas completos e prototipagem rápida a partir de imagens 2D, falta uma solução local, automatizada, parametrizável e capaz de gerar malhas sólidas fechadas (*watertight*) com materiais físicos realistas (PBR).

### 1.2. Proposta de Valor
O **mak3d Studio** é uma aplicação híbrida 100% local em Python que combina:
1. **Modelagem procedural paramétrica com CSG real (`Manifold3D`)** para peças individuais de hardware.
2. **Montador de Cena 3D (`PC Builder`)** baseado em pontos de ancoragem mecânica (`MountPoint`) com validação física de compatibilidade e **Vista Explodida**.
3. **Reconstrução volumétrica a partir de imagens 2D (`.jpg` / `.png`)** com remoção automática de fundo (`rembg` / `u2net`) e estimativa neural de profundidade (**Depth Anything V2** via ONNX Runtime ou PyTorch).
4. **Customização PBR dinâmica e exportação multi-formato** (`.glb`, `.gltf` autocontido, `.stl` em `mm` e `.obj`) com telemetria geométrica em tempo real.

### 1.3. Público-Alvo e Casos de Uso
* **Desenvolvedores Web e de Jogos (Three.js, Unity, Unreal):** Geração rápida de ativos *Low/Mid-Poly* leves com hierarquia de nós preservada e materiais PBR nativos.
* **Integradores e Lojas de Hardware:** Criação de catálogos visuais 3D interativos e pré-visualização de montagens completas de PC com checagem de espaço interno.
* **Designers e Makers:** Conversão de logotipos, adesivos e fotografias em sólidos 3D texturizados *watertight* prontos para visualização web ou fatiamento 3D (`.stl` em `mm`).

---

## 2. Requisitos do Produto (PRD)

### 2.1. Requisitos Funcionais (RF)

| ID | Requisito | Descrição Técnica | Status |
| :--- | :--- | :--- | :---: |
| **RF-01** | **Exportação Multi-Formato** | Exportar cenas e malhas em `.glb` (glTF 2.0 binário), `.gltf` autocontido (buffers embutidos Data URI), `.stl` (escala automática `cm -> mm` para impressão 3D) e `.obj`. | **Concluído (`v1.4`)** |
| **RF-02** | **Operações Booleanas Reais (CSG)** | Executar cortes cilíndricos e retangulares reais via `Manifold3D`, garantindo malhas *watertight* em todas as peças paramétricas. | **Concluído (`v1.0`)** |
| **RF-03** | **Catálogo Paramétrico Completo** | Gerar 12 variações de hardware em medidas reais: HD 3.5"/2.5", SSD NVMe M.2 2280, RAM DDR4/DDR5 RGB, Cooler 120mm, GPU Dual/Triple Fan, Placa-Mãe ATX/mATX, Fonte ATX (PSU), Water Cooler AIO 240mm e Gabinete Mid-Tower/mATX. | **Concluído (`v1.6`)** |
| **RF-04** | **Materiais PBR Dinâmicos** | Presets PBR, seleção de acabamento metálico (`Polido`, `Escovado`, `Fosco`), color pickers dinâmicos (PCB, metal, RGB emissivo) e vidro temperado (`alphaMode="BLEND"`). | **Concluído (`v1.4`)** |
| **RF-05** | **Remoção Automática de Fundo (IA)** | Isolar o objeto principal via segmentação neural offline (`rembg` / `u2net`) em sessão singleton sob demanda. | **Concluído (`v1.1`)** |
| **RF-06** | **Reconstrução Imagem -> Sólido 3D** | (a) **Sólido Texturizado + Relevo Suave** (malha dupla-face *watertight* vetorizada em NumPy com filtro Gaussiano e UV 1:1) e (b) **Extrusão CAD** multi-polígono com furos internos e sanitização `.buffer(0)`. | **Concluído (`v1.1`)** |
| **RF-07** | **Profundidade Neural (Depth Anything V2)** | Estimativa monocular de profundidade multi-backend (**ONNX Runtime** padrão + **PyTorch/Transformers** opcional), normalização mascarada por alfa (percentis `2%–98%`), gama, inversão Z e preview 2D (Inferno). | **Concluído (`v1.2`)** |
| **RF-08** | **Personalização com Imagens em Hardware** | Upload opcional de imagem para backplate da GPU (silhueta CAD) ou etiqueta superior texturizada UV em HDs. | **Concluído (`v1.4`)** |
| **RF-09** | **Montador de Cena (PC Builder)** | Encaixe automático via `MountPoint` em cena única com hierarquia de nós preservada, validação física (ATX vs. mATX, folga da GPU) e **Vista Explodida** contínua (`0.0..1.0`). | **Concluído (`v1.6`)** |
| **RF-10** | **Telemetria e Validação Geométrica** | Validação automática de vértices, triângulos, dimensões bounding-box (`cm`/`mm`), volume (`cm³`), *watertight* e consistência de normais (`core/validador.py`). | **Concluído (`v1.4`)** |
| **RF-11** | **Interface Web Local Interativa** | UI em `Gradio` com 4 abas (`Catálogo de Hardware`, `PC Builder`, `Imagem -> Sólido 3D`, `Reconstrução 360° IA`), visualizador WebGL `gr.Model3D`, download dedicado (`gr.File`) e nomes únicos livres de colisão (`core/paths.py`). | **Concluído (`v2.0`)** |
| **RF-12** | **Reconstrução 360° & Pós-Processamento** | Motor volumétrico nativo 360° (`Marching Cubes` + EDT + Depth AI + textura dilatada anti-halo), orquestrador de workers isolados (`TripoSR`/`TRELLIS`/`Hunyuan3D-2`) e pipeline automático de reparo *watertight*, decimação, escala `cm` e auto-orientação (`Y = 0`). | **Concluído (`v2.0`)** |
| **RF-13** | **Sistema de Plugins Dinâmicos** | Carregamento automático de novas peças paramétricas em `plugins/*.py` (`core/plugins.py`), expostas automaticamente na UI, CLI e API REST (inclui exemplo `plugins/suporte_gpu.py`). | **Concluído (`v2.5`)** |
| **RF-14** | **CLI Profissional & Batch YAML/JSON** | Interface de linha de comando (`cli.py` via `typer` + `rich`) com geração em lote de múltiplos SKUs via manifestos YAML/JSON e relatório automático `relatorio_batch.json`. | **Concluído (`v2.5`)** |
| **RF-15** | **API REST Headless (FastAPI)** | Servidor REST (`api/server.py`) com endpoints síncronos (`/api/v1/catalogo`, `/api/v1/hardware`, `/api/v1/pc-build`), fila assíncrona de jobs (`/api/v1/jobs/reconstrucao-360`) e download seguro (`/api/v1/arquivos/{nome}`). | **Concluído (`v2.5`)** |

### 2.2. Requisitos Não Funcionais (RNF)
* **RNF-01 (Execução Local / Offline):** Todo o processamento geométrico, booleano e de IA roda localmente após o cache inicial dos modelos ONNX (`u2net.onnx` e `depth-anything-v2-small/onnx/model.onnx`).
* **RNF-02 (Compatibilidade de Runtime):** Validado em Python `3.14.5` (Windows x64) utilizando `onnxruntime 1.32.0` como backend padrão de IA, sem exigir PyTorch para operar.
* **RNF-03 (Integridade de Malha Verificada):** Todas as malhas geradas são testadas continuamente por **31 testes automatizados** (`tests/`) verificando `is_watertight`, `is_winding_consistent`, volume positivo e round-trip `.glb`/`.stl`/`.gltf`/`.obj`.
* **RNF-04 (Performance Interativa):** Geração de peças individuais em `< 0,2s`, montagem completa de PC em `< 0,8s` e malhas de imagem `150x150` vetorizadas em `< 0,4s` (em CPU).

---

## 3. Arquitetura do Sistema e Stack Tecnológica

### 3.1. Stack de Bibliotecas

| Camada | Biblioteca / Ferramenta | Versão Validada | Função no Sistema |
| :--- | :--- | :---: | :--- |
| **Núcleo 3D & glTF** | `trimesh` | `5.2.2` | Primitivas, cenas hierárquicas, PBR, UV mapping e exportação `.glb/.gltf/.stl/.obj`. |
| **Motor Booleano (CSG)** | `manifold3d` | `3.5.5` | Operações booleanas de precisão com garantia de malhas *manifold*. |
| **Computação Numérica** | `numpy` / `scipy` | `2.5.5` / `1.18.1` | Construção vetorizada de malhas, matrizes homogêneas 4x4 e `gaussian_filter`. |
| **Visão Computacional** | `scikit-image` / `Pillow` | `0.26.0` / `12.3.0` | Detecção de contornos (`marching squares`), manipulação RGBA e preview de profundidade. |
| **IA Local (Segmentação & Depth)** | `rembg` / `onnxruntime` / `huggingface-hub` | `2.0.88` / `1.32.0` / `2.4.0` | Remoção de fundo (`u2net`) e profundidade neural (`Depth-Anything-V2-Small` ONNX). |
| **IA Opcional (CUDA)** | `torch` / `transformers` | Opcional | Backend alternativo PyTorch/Transformers para GPUs NVIDIA CUDA. |
| **Geometria Planar** | `shapely` / `mapbox-earcut` | `2.2.0` / `2.1.0` | Hierarquia de polígonos com furos, sanitização `.buffer(0)` e extrusão CAD. |
| **Interface Gráfica** | `gradio` | `6.32.0` | Servidor web local com 3 abas, renderizador WebGL (`gr.Model3D`) e downloads (`gr.File`). |

### 3.2. Estrutura de Diretórios do Projeto

```text
C:\DevProjetcs\mak3d\
├── app_mak3d.py                 # Interface Visual Gradio (3 abas — v1.6.0)
├── motor_depth_v2.py            # Motor Depth Anything V2 (ONNX Runtime padrão + PyTorch opcional)
├── motor_imagem_v2.py           # Pipeline Imagem -> Sólido 3D Watertight (rembg + Depth AI + CAD)
├── pyproject.toml               # Metadados PEP 621, extras opcionais e config pytest/ruff
├── requirements.txt             # Dependências principais fixadas
├── README.md                    # Guia rápido do projeto
├── core/                        # Núcleo compartilhado
│   ├── paths.py                 # Paths absolutos seguros e rotação de saídas
│   ├── exportador.py            # Exportação .glb, .gltf embutido, .stl (mm) e .obj
│   ├── validador.py             # Integridade geométrica, dimensões, volume e telemetria
│   ├── csg_utils.py             # Operações booleanas Manifold3D
│   ├── materiais.py             # Presets, acabamentos e customização dinâmica PBR
│   ├── mount_points.py          # Ancoragem mecânica (MountPoint) e acoplamento de cenas
│   └── pecas/                   # Catálogo paramétrico (10 módulos + pc_builder.py)
├── tests/                       # 5 módulos / 31 testes automatizados (unittest/pytest)
├── Docs/                        # PRD, diagramas Mermaid, spec Fase 2 e plano de evolução
└── saida_glb/                   # Diretório de saída dos modelos gerados (ignorado no Git)
```

---

## 4. Pipelines Técnicos Detalhados

### 4.1. Pipeline de Hardware Procedural (CSG + PBR Dinâmico)
1. **Resolução de Materiais (`core/materiais.py`):** Seleção de preset PBR + acabamento metálico (`Polido`, `Escovado`, `Fosco`) + sobrescrita opcional por cores hex/RGB.
2. **Construção de Cena (`core/pecas/construir_*`):** Primitivas em centímetros (`cm`) com subtrações booleanas reais via `Manifold3D` (furos M2, entalhes M-Key/DDR/PCIe, túneis de coolers, aberturas de fonte e gabinete) e `node_name` semânticos em cada peça.
3. **Exportação Multi-Formato (`core/exportador.py`):** Gravação em `.glb`, `.gltf` autocontido (buffers base64 Data URI), `.stl` unificado via `Scene.to_geometry()` com escala `x10` (`cm -> mm`), ou `.obj`.

### 4.2. Pipeline do PC Builder (`core/pecas/pc_builder.py` + `core/mount_points.py`)
1. **Validação Física (`validar_compatibilidade_pc`):** Checa compatibilidade de formato (`ATX` vs. `Compacto mATX`), limite de coolers frontais e folga exata da GPU considerando a espessura dos coolers frontais.
2. **Ancoragem Hierárquica (`MountPoint` + `acoplar_cena`):**
   * O gabinete fornece pontos de encaixe raiz (`placa_mae`, `bay_psu`, `bay_hdd_0`, `fan_rear`, `fan_front_0..N`).
   * A placa-mãe fornece pontos relativos (`cpu_socket`, `slot_dimm_0..3`, `slot_m2_0`, `slot_pcie_0`) compostos via produto de matrizes homogêneas 4x4 (`mat_base @ mat_local`).
   * O parâmetro `fator_explosao` (`0.0..1.0`) desloca cada subsistema ao longo do seu vetor natural de montagem, gerando uma **Vista Explodida** limpa.

### 4.3. Pipeline Imagem -> Sólido 3D (`motor_imagem_v2.py` + `motor_depth_v2.py`)
1. **Segmentação (`preparar_imagem`):** Carregamento em `RGBA` e remoção opcional de fundo via `rembg` (`u2net` em sessão singleton).
2. **Fluxo A — Sólido Texturizado + Relevo (Nível 1 & Fase 2 Depth AI):**
   * **Depth AI (`usar_depth_ai=True`):** Composição sobre fundo cinza neutro (`(128, 128, 128)`), redimensionamento múltiplo de 14 (`<= 518px`), inferência ONNX Runtime (ou PyTorch) e normalização robusta por percentis `2%–98%` **mascarada pelo canal alfa (`alfa > 0.5`)**.
   * **Luminância (`usar_depth_ai=False`):** Mapa baseado em brilho mascarado pelo canal alfa.
   * **Pós-processamento:** Curva de `gama`, inversão opcional, suavização `gaussian_filter(sigma)` e geração de preview RGB perceptual (paleta Inferno).
   * **Construção Vetorizada *Watertight*:** Grade dupla-face (`+Z` e `-Z`) + 4 paredes perimetrais construídas inteiramente via NumPy, `process=False` (preservando correspondência 1:1 vértice–UV), `fix_normals()` e `PBRMaterial(..., alphaMode="MASK")`.
3. **Fluxo B — Extrusão CAD (`imagem_para_silhueta_solida`):**
   * Binarização por canal alfa (com fallback para luminância) + *padding* de 1px.
   * Vetorização multi-polígono com resolução de furos internos via diferença simétrica + `.buffer(0)` e extrusão sólida via `trimesh.creation.extrude_polygon`.

---

## 5. Especificação da Interface do Usuário (UI/UX — `v1.6.0`)

A interface ([app_mak3d.py](file:///c:/DevProjetcs/mak3d/app_mak3d.py)) opera localmente em `http://127.0.0.1:7860` organizada em **3 abas**:

1. **Aba `🖥️ Catálogo de Hardware`:**
   * Seletor de 12 variações de peças, parâmetros específicos (fans GPU, pás Cooler, RGB RAM), accordion `🎨 Customização PBR & Personalização` (presets, acabamento, 3 color pickers, imagem opcional para backplate/etiqueta), seletor de formato (`GLB`, `STL mm`, `OBJ`, `GLTF`), visualizador 3D, download e telemetria.
2. **Aba `🧩 PC Builder (Montador 3D)`:**
   * Seleção de gabinete, placa-mãe, GPU, RAM (1/2/4 + RGB), SSD NVMe, HD, coolers frontais/traseiro, Water Cooler AIO, PSU, painel lateral de vidro, slider **Vista Explodida (`0.0..1.0`)**, preset PBR e formato de exportação.
   * Saídas: preview 3D hierárquico, **Relatório de Compatibilidade Mecânica** (folga GPU em `cm` + avisos/erros), download e telemetria da cena completa.
3. **Aba `🖼️ Imagem -> Sólido 3D (Depth AI)`:**
   * Upload de imagem, modo (`Sólido Texturizado` vs. `Extrusão CAD`), toggle **Depth Anything V2**, seletor de backend (`auto`/`onnx`/`torch`), `rembg`, modo dupla-face simétrico, inversão de relevo, sliders de dimensões/sigma/gama/resolução e formato de exportação.
   * Saídas: preview 3D, download, **Preview 2D do Mapa de Profundidade (Inferno)** e telemetria.

---

## 6. Guia de Instalação, Execução e Testes

```powershell
# Instalação
python -m pip install -r requirements.txt

# Execução da Interface Web
python app_mak3d.py

# Execução da Suíte de Testes (31 testes)
python -m unittest discover -s tests -v
```

---

## 7. Roadmap de Evolução

| Fase | Versão | Status | Entregas |
| :--- | :---: | :---: | :--- |
| **Fase 0: Fundação & Qualidade** | `v1.0.1` | **Concluída** | Git, `.gitignore`, `pyproject.toml`, `core/paths.py`, `core/validador.py`, testes automatizados. |
| **Fase 1: Consolidação MVP** | `v1.1.0` | **Concluída** | Catálogo unificado em `core/pecas/`, `motor_imagem_v2.py` vetorizado *watertight* com `rembg` e CAD multi-polígono. |
| **Fase 2: Profundidade Neural** | `v1.2.0` | **Concluída** | `motor_depth_v2.py` multi-backend (ONNX Runtime + PyTorch opcional), normalização mascarada por alfa, gama/inversão e preview 2D. |
| **Fase 3: PBR Dinâmico & Multi-Formato** | `v1.4.0` | **Concluída** | Presets/color pickers PBR, backplate/etiqueta, exportação `.glb/.gltf/.stl(mm)/.obj` e telemetria completa. |
| **Fase 4: PC Builder Paramétrico** | `v1.6.0` | **Concluída** | Placa-Mãe ATX/mATX, PSU, Gabinete com vidro, AIO 240mm, `MountPoints`, compatibilidade física e Vista Explodida. |
| **Fase 5: Reconstrução 360° via IA** | `v2.0.0` | **Concluída** | Motor volumétrico 360° nativo (`Marching Cubes` + EDT + Depth AI + UV dilatado anti-halo), orquestrador de workers isolados (`TripoSR`/`TRELLIS`/`Hunyuan3D-2`), detecção de hardware IA e pós-processamento automático (*watertight*, decimação, escala `cm`, auto-orientação `Y=0`). |
| **Fase 6: CLI Batch, API & Plugins** | `v2.5.0` | **Concluída** | Sistema de plugins (`core/plugins.py` + `plugins/suporte_gpu.py`), CLI profissional (`cli.py` com batch YAML/JSON e `exemplos/catalogo_batch.yaml`) e API REST headless (`api/server.py` com FastAPI + fila assíncrona de jobs). |
