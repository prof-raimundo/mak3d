# mak3d Studio (`v2.0.0`)

Motor local em Python para geração de modelos 3D (`glTF 2.0 / .glb`, `.gltf`, `.stl`, `.obj`) com materiais **PBR**, operações booleanas reais (**CSG** via `Manifold3D`), **Montador de PC 3D (PC Builder)** com `MountPoints`, reconstrução **Depth Anything V2** e **Reconstrução 360° Volumétrica / Workers IA** com pós-processamento automático, integrado a uma interface web em **Gradio** (4 abas).

## Recursos Implementados (`v2.0.0`)

* **Catálogo Paramétrico de Hardware (`core/pecas/` — 12 variações):**
  * **Armazenamento:** Hard Disk **3.5" Desktop** e **2.5" Notebook** (com etiqueta UV opcional) e **SSD NVMe M.2 2280** (CSG).
  * **Memória & Vídeo:** **Memória RAM DDR4/DDR5** (chanfro, travas laterais, RGB opcional) e **Placa de Vídeo (GPU)** Dual ou Triple Fan (PCIe x16, heatpipes, backplate customizável).
  * **Refrigeração & Energia:** **Cooler 120mm** (5–11 pás configuráveis), **Water Cooler AIO 240mm** (bloco CPU RGB + radiador + mangueiras) e **Fonte ATX (PSU)** modular.
  * **Estrutura:** **Placa-Mãe ATX / Micro-ATX (mATX)** e **Gabinete Mid-Tower ATX / Compacto mATX** com painel lateral em vidro temperado translúcido (`alphaMode="BLEND"`).
* **PC Builder Paramétrico (`core/pecas/pc_builder.py` + `core/mount_points.py`):**
  * Encaixe automático por pontos de ancoragem (`MountPoint`) preservando hierarquia de nós, validação física de compatibilidade (ATX vs. mATX e folga GPU) e slider de **Vista Explodida** (`0.0` a `1.0`).
* **Reconstrução 360° Volumétrica & Workers IA (`motor_reconstrucao_360.py`, `core/pos_processamento.py` — Fase 5):**
  * **Motor Nativo `Volumétrico 360° Local`:** extrai sólidos orgânicos 360° *watertight* sem borda retangular via **Marching Cubes** (`skimage`) + campo de distância da silhueta (`EDT`) + modulação opcional por **Depth Anything V2**, com dilatação de textura anti-halo.
  * **Workers Isolados de IA 360°:** orquestração plugável em subprocesso isolado para `TripoSR`, `TRELLIS` e `Hunyuan3D-2` (via `MAK3D_TRIPOSR_CMD`, `MAK3D_TRELLIS_CMD`, `MAK3D_HUNYUAN3D_CMD`) com detecção automática de hardware (`CUDA`, `DirectML`, `CPU`).
  * **Pós-Processamento Automático (`core/pos_processamento.py`):** reparo *watertight* com remeshing fallback, decimação por presets (`Low-Poly 5k`, `Mid-Poly 25k`, `High-Poly 80k`), normalização de escala em `cm` e auto-orientação apoiada na base (`Y = 0`) — aplicável também a malhas 3D externas enviadas pelo usuário.
* **Customização PBR Dinâmica & Exportação Multi-Formato (`core/materiais.py`, `core/exportador.py`):**
  * 5 presets PBR, 3 acabamentos metálicos, seletores manuais de cor (PCB, Metal, RGB) e exportação em **`.glb`**, **`.gltf` autocontido**, **`.stl` (`mm` para impressão 3D)** e **`.obj`**.
* **Visão Computacional & Depth AI (`motor_imagem_v2.py`, `motor_depth_v2.py`):**
  * Remoção automática de fundo offline (`rembg` / `u2net`), **Depth Anything V2** multi-backend (**ONNX Runtime** padrão + **PyTorch** opcional), normalização mascarada por alfa (`2%–98%`), preview 2D Inferno e extrusão CAD multi-polígono com furos.
* **Qualidade & Telemetria (`core/validador.py`, `core/paths.py`, `tests/`):**
  * Telemetria em tempo real e suíte com **38 testes automatizados**.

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

A interface web abrirá localmente em `http://127.0.0.1:7860` com 4 abas: **Catálogo de Hardware**, **PC Builder (Montador 3D)**, **Imagem -> Sólido 3D (Depth AI)** e **Reconstrução 360° IA (v2.0)**.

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
├── app_mak3d.py                 # Interface Web Gradio (4 abas — v2.0.0)
├── motor_depth_v2.py            # Motor Depth Anything V2 (ONNX Runtime padrão + PyTorch opcional)
├── motor_imagem_v2.py           # Pipeline Imagem 2D -> Sólido 3D Watertight (rembg + Depth AI + CAD)
├── motor_reconstrucao_360.py    # Reconstrução 360° Volumétrica (Marching Cubes) + Workers IA Isolados
├── core/                        # Núcleo compartilhado
│   ├── paths.py                 # Resolução segura de caminhos e rotação automática de saídas
│   ├── exportador.py            # Exportação multi-formato (.glb, .gltf embutido, .stl mm, .obj)
│   ├── validador.py             # Validação de integridade, dimensões, volume e telemetria Markdown
│   ├── pos_processamento.py     # Reparo watertight, decimação, escala cm, auto-orientação e UV anti-halo
│   ├── csg_utils.py             # Operações booleanas Manifold3D
│   ├── materiais.py             # Presets, acabamentos e customização dinâmica PBR
│   ├── mount_points.py          # Sistema de ancoragem mecânica (MountPoint) e acoplamento de cenas
│   └── pecas/                   # Catálogo paramétrico e montador completo (10 módulos)
├── tests/                       # 38 testes automatizados (paths, hardware, imagem, depth, PBR, PC Builder, 360°)
├── Docs/                        # Documentação técnica, PRD, diagramas Mermaid e plano de evolução
└── saida_glb/                   # Diretório de saída dos modelos gerados
```

## Documentação Técnica (`/Docs`)

* [PRD e Documentação Técnica (`v1.6.0`)](Docs/DOCUMENTACAO_TECNICA_PRD_MAK3D_STUDIO.md)
* [Diagramas de Arquitetura e Fluxos (Mermaid `v1.6.0`)](Docs/DIAGRAMAS_ARQUITETURA_MERMAID_MAK3D.md)
* [Especificação e Implementação — Fase 2: Depth Anything V2](Docs/IMPLEMENTACAO_FASE2_DEPTH_ANYTHING_V2.md)
* [Análise Técnica e Plano de Evolução](Docs/PLANO_EVOLUCAO_MAK3D.md)
