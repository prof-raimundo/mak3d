# mak3d Studio (`v1.6.0`)

Motor local em Python para geração de modelos 3D (`glTF 2.0 / .glb`, `.gltf`, `.stl`, `.obj`) com materiais **PBR**, operações booleanas reais (**CSG** via `Manifold3D`), **Montador de PC 3D (PC Builder)** com encaixe por `MountPoints` e reconstrução volumétrica a partir de imagens 2D com **Depth Anything V2**, integrado a uma interface web interativa em **Gradio**.

## Recursos Implementados (`v1.6.0`)

* **Catálogo Paramétrico de Hardware (`core/pecas/` — 12 variações):**
  * **Armazenamento:** Hard Disk **3.5" Desktop** e **2.5" Notebook** (com etiqueta UV opcional) e **SSD NVMe M.2 2280** (CSG).
  * **Memória & Vídeo:** **Memória RAM DDR4/DDR5** (chanfro, travas laterais, RGB opcional) e **Placa de Vídeo (GPU)** Dual ou Triple Fan (PCIe x16, heatpipes, backplate customizável).
  * **Refrigeração & Energia:** **Cooler 120mm** (5–11 pás configuráveis), **Water Cooler AIO 240mm** (bloco CPU RGB + radiador + mangueiras) e **Fonte ATX (PSU)** modular.
  * **Estrutura:** **Placa-Mãe ATX / Micro-ATX (mATX)** e **Gabinete Mid-Tower ATX / Compacto mATX** com painel lateral em vidro temperado translúcido (`alphaMode="BLEND"`).
* **PC Builder Paramétrico (`core/pecas/pc_builder.py` + `core/mount_points.py`):**
  * Encaixe automático por pontos de ancoragem (`MountPoint`) preservando hierarquia de nós (`gabinete/`, `placa_mae/`, `ram_slot_*/`, `ssd_nvme/`, `gpu/`, `water_cooler_aio/`, `fonte_psu/`, `hard_disk/`, `cooler_*/`).
  * Validação física de compatibilidade (placa ATX vs. gabinete mATX, folga exata da GPU em `cm` considerando coolers frontais, limite de ventoinhas).
  * Slider contínuo de **Vista Explodida** (`0.0` Montado até `1.0` Explodido).
* **Customização PBR Dinâmica & Exportação Multi-Formato (`core/materiais.py`, `core/exportador.py`):**
  * 5 presets PBR (*Stealth Dark*, *PCB Clássico Verde*, *White Edition*, *Ouro & Cobre*, *Crimson Gaming*), 3 acabamentos metálicos (*Polido*, *Escovado*, *Fosco/Anodizado*) e seletores de cor manuais (PCB, Metal, RGB).
  * Exportação em **`.glb`**, **`.gltf` autocontido** (buffers embutidos via Data URI base64), **`.stl`** (escala automática `x10` de `cm -> mm` para impressão 3D) e **`.obj`**.
* **Visão Computacional & Depth AI (`motor_imagem_v2.py`, `motor_depth_v2.py`):**
  * Remoção automática de fundo offline (`rembg` / `u2net` em singleton).
  * **Depth Anything V2** multi-backend: **ONNX Runtime** padrão (`onnx-community/depth-anything-v2-small`, leve e compatível com Python 3.14 sem exigir PyTorch) + **PyTorch/Transformers** opcional para GPU CUDA.
  * Normalização robusta por percentis `2%–98%` mascarada pelo canal alfa, controle de gama, inversão de relevo, preview 2D (Inferno) e malha dupla-face fechada (*watertight*) vetorizada em NumPy.
  * Extrusão CAD multi-polígono com suporte a furos internos e sanitização topológica (`shapely`).
* **Qualidade & Telemetria (`core/validador.py`, `core/paths.py`, `tests/`):**
  * Telemetria em tempo real (vértices, triângulos, dimensões bounding-box `cm`/`mm`, volume `cm³`, status *watertight*, tamanho do arquivo) e suíte com **31 testes automatizados**.

## Instalação

```powershell
python -m pip install -r requirements.txt
```

Para instalar ferramentas de desenvolvimento (`pytest`, `ruff`):

```powershell
python -m pip install -e ".[dev]"
```

## Execução

```powershell
python app_mak3d.py
```

A interface web abrirá localmente em `http://127.0.0.1:7860` com 3 abas: **Catálogo de Hardware**, **PC Builder (Montador 3D)** e **Imagem -> Sólido 3D (Depth AI)**.

## Testes Automatizados

```powershell
python -m unittest discover -s tests -v
```

Ou via `pytest` (se instalado):

```powershell
pytest -v
```

## Estrutura do Projeto

```text
mak3d/
├── app_mak3d.py                 # Interface Web Gradio (3 abas — v1.6.0)
├── motor_depth_v2.py            # Motor Depth Anything V2 (ONNX Runtime padrão + PyTorch opcional)
├── motor_imagem_v2.py           # Pipeline Imagem 2D -> Sólido 3D Watertight (rembg + Depth AI + CAD)
├── core/                        # Núcleo compartilhado
│   ├── paths.py                 # Resolução segura de caminhos e rotação automática de saídas
│   ├── exportador.py            # Exportação multi-formato (.glb, .gltf embutido, .stl mm, .obj)
│   ├── validador.py             # Validação de integridade, dimensões, volume e telemetria Markdown
│   ├── csg_utils.py             # Operações booleanas Manifold3D
│   ├── materiais.py             # Presets, acabamentos e customização dinâmica PBR
│   ├── mount_points.py          # Sistema de ancoragem mecânica (MountPoint) e acoplamento de cenas
│   └── pecas/                   # Catálogo paramétrico e montador completo
│       ├── hard_disk.py         # HD 3.5" / 2.5" + etiqueta UV opcional
│       ├── ssd_nvme.py          # SSD NVMe M.2 2280 (CSG)
│       ├── memoria_ram.py       # RAM DDR4/DDR5 + RGB opcional
│       ├── cooler.py            # Cooler 120mm (CSG)
│       ├── gpu.py               # GPU Dual/Triple Fan + PCIe x16 + backplate customizável
│       ├── placa_mae.py         # Placa-Mãe ATX / mATX + MountPoints (CPU, DIMM, M.2, PCIe)
│       ├── fonte_psu.py         # Fonte ATX modular (CSG)
│       ├── water_cooler.py      # Water Cooler AIO 240mm
│       ├── gabinete.py          # Gabinete Mid-Tower ATX / Compacto mATX + vidro temperado
│       └── pc_builder.py        # Montador de PC completo + compatibilidade + Vista Explodida
├── tests/                       # 31 testes automatizados (paths, hardware, imagem, depth, PBR, PC Builder)
├── Docs/                        # Documentação técnica, PRD, diagramas Mermaid e plano de evolução
└── saida_glb/                   # Diretório de saída dos modelos gerados
```

## Documentação Técnica (`/Docs`)

* [PRD e Documentação Técnica (`v1.6.0`)](Docs/DOCUMENTACAO_TECNICA_PRD_MAK3D_STUDIO.md)
* [Diagramas de Arquitetura e Fluxos (Mermaid `v1.6.0`)](Docs/DIAGRAMAS_ARQUITETURA_MERMAID_MAK3D.md)
* [Especificação e Implementação — Fase 2: Depth Anything V2](Docs/IMPLEMENTACAO_FASE2_DEPTH_ANYTHING_V2.md)
* [Análise Técnica e Plano de Evolução](Docs/PLANO_EVOLUCAO_MAK3D.md)
