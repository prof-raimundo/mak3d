# mak3d Studio (`v2.5.0`)

Plataforma local completa em Python para geração de modelos 3D (`glTF 2.0 / .glb`, `.gltf`, `.stl`, `.obj`) com materiais **PBR**, operações booleanas reais (**CSG** via `Manifold3D`), **PC Builder 3D** com `MountPoints`, **Depth Anything V2**, **Reconstrução 360° Volumétrica / Workers IA**, **Sistema de Plugins**, **CLI Batch YAML/JSON** e **API REST FastAPI**.

## Recursos Completos (`v2.5.0` — Fases 0 a 6 Concluídas)

* **Catálogo Paramétrico de Hardware (`core/pecas/` — 12 variações nativas + Plugins):**
  * HD **3.5" Desktop** e **2.5" Notebook** (com etiqueta UV opcional), **SSD NVMe M.2 2280**, **Memória RAM DDR4/DDR5** (RGB opcional), **Cooler 120mm**, **Placa de Vídeo (GPU)** Dual/Triple Fan (backplate customizável), **Placa-Mãe ATX/mATX**, **Fonte ATX (PSU)**, **Water Cooler AIO 240mm** e **Gabinete Mid-Tower ATX / Compacto mATX** (vidro temperado translúcido).
* **PC Builder Paramétrico (`core/pecas/pc_builder.py` + `core/mount_points.py`):**
  * Encaixe hierárquico por `MountPoint`, validação mecânica (ATX vs. mATX e folga GPU em `cm`) e **Vista Explodida** (`0.0..1.0`).
* **Customização PBR Dinâmica & Multi-Formato (`core/materiais.py`, `core/exportador.py`):**
  * 5 presets PBR, 3 acabamentos metálicos, color pickers manuais (PCB, Metal, RGB) e exportação em **`.glb`**, **`.gltf` autocontido**, **`.stl` (`mm` para impressão 3D)** e **`.obj`**.
* **Visão Computacional, Depth AI & Reconstrução 360° (`motor_imagem_v2.py`, `motor_depth_v2.py`, `motor_reconstrucao_360.py`, `core/pos_processamento.py`):**
  * Segmentação offline (`rembg` / `u2net`), **Depth Anything V2** multi-backend (**ONNX Runtime** padrão + **PyTorch** opcional), sólido dupla-face vetorizado *watertight*, extrusão CAD multi-polígono com furos, motor **Volumétrico 360° Local (`Marching Cubes` + EDT)**, workers isolados (`TripoSR`/`TRELLIS`/`Hunyuan3D-2`) e pós-processamento automático (*watertight*, decimação, escala `cm`, auto-orientação `Y = 0` e UV dilatado anti-halo).
* **Sistema de Plugins Dinâmicos (`core/plugins.py` + `plugins/`):**
  * Descoberta automática de módulos `.py` em `plugins/` (ex.: `plugins/suporte_gpu.py`) expostos instantaneamente na UI Gradio, na CLI e na API REST.
* **CLI Profissional & Lote YAML/JSON (`cli.py` — `typer` + `rich`):**
  * Comandos `list`, `hardware`, `pc-build`, `image`, `batch`, `serve` e `studio`.
* **API REST Headless (`api/server.py` — `FastAPI` + `uvicorn`):**
  * Endpoints síncronos (`/api/v1/catalogo`, `/api/v1/hardware`, `/api/v1/pc-build`), fila assíncrona para IA 360° (`/api/v1/jobs/reconstrucao-360` + `/api/v1/jobs/{job_id}`) e download protegido contra *path traversal* (`/api/v1/arquivos/{nome}`).

## Instalação

```powershell
python -m pip install -r requirements.txt
```

Para instalar o comando `mak3d` globalmente no ambiente e ferramentas de desenvolvimento:

```powershell
python -m pip install -e ".[dev]"
```

## Modos de Uso

### 1. Interface Visual Web (Gradio — 4 Abas)
```powershell
python app_mak3d.py
# ou: python cli.py studio
```
Abre em `http://127.0.0.1:7860`.

### 2. CLI & Geração em Lote (YAML / JSON)
```powershell
python cli.py list
python cli.py hardware ssd_nvme --formato stl --saida saida_glb/ssd.stl
python cli.py hardware suporte_gpu_rgb --param altura_cm=12.5
python cli.py pc-build --placa-mae ATX --ram 4 --gpu-fans 3 --explosao 0.5
python cli.py batch exemplos/catalogo_batch.yaml
```

### 3. API REST Headless (FastAPI)
```powershell
python cli.py serve --host 127.0.0.1 --port 8000
```
Documentação interativa Swagger disponível em `http://127.0.0.1:8000/docs`.

### 4. Criando um Novo Plugin de Peça
Basta criar um arquivo `.py` em `plugins/` implementando `registrar(registro)` (veja o exemplo completo em [plugins/suporte_gpu.py](plugins/suporte_gpu.py)). O novo componente aparecerá automaticamente na UI, CLI e API.

## Testes Automatizados

```powershell
python -m unittest discover -s tests -v
```

## Estrutura do Projeto

```text
mak3d/
├── app_mak3d.py                 # Interface Web Gradio (4 abas + Plugins — v2.5.0)
├── cli.py                       # CLI profissional (Typer + Rich + Batch YAML/JSON)
├── motor_depth_v2.py            # Motor Depth Anything V2 (ONNX Runtime padrão + PyTorch opcional)
├── motor_imagem_v2.py           # Pipeline Imagem 2D -> Sólido 3D Watertight (rembg + Depth AI + CAD)
├── motor_reconstrucao_360.py    # Reconstrução 360° Volumétrica (Marching Cubes) + Workers IA Isolados
├── api/
│   └── server.py                # API REST Headless FastAPI + Fila assíncrona de jobs
├── plugins/
│   └── suporte_gpu.py           # Plugin de exemplo (Suporte Anti-Sag GPU RGB)
├── exemplos/
│   └── catalogo_batch.yaml      # Manifesto de exemplo para geração em lote
├── core/                        # Núcleo compartilhado (paths, exportador, validador, pos_processamento,
│   │                            # csg_utils, materiais, mount_points, plugins)
│   └── pecas/                   # Catálogo paramétrico e PC Builder (10 módulos)
├── tests/                       # Suíte automatizada (paths, hardware, imagem, depth, PBR, PC Builder, 360°, plugins/CLI/API)
├── Docs/                        # PRD, diagramas Mermaid, spec Fase 2 e plano de evolução
└── saida_glb/                   # Diretório de saída dos modelos gerados
```

## Documentação Técnica (`/Docs`)

* [PRD e Documentação Técnica (`v2.5.0`)](Docs/DOCUMENTACAO_TECNICA_PRD_MAK3D_STUDIO.md)
* [Diagramas de Arquitetura e Fluxos (Mermaid `v2.5.0`)](Docs/DIAGRAMAS_ARQUITETURA_MERMAID_MAK3D.md)
* [Especificação e Implementação — Fase 2: Depth Anything V2](Docs/IMPLEMENTACAO_FASE2_DEPTH_ANYTHING_V2.md)
* [Análise Técnica e Plano de Evolução (`v2.5.0`)](Docs/PLANO_EVOLUCAO_MAK3D.md)
