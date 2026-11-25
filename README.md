# mak3d Studio

Motor local em Python para geração de modelos 3D (`glTF 2.0 / .glb`) com materiais **PBR**, operações booleanas reais (**CSG** via `Manifold3D`) e reconstrução volumétrica 3D a partir de imagens 2D (`.jpg` / `.png`), integrado a uma interface web interativa em **Gradio**.

## Recursos Atuais (`v1.2.0` — Fase 2: Depth Anything V2)

* **Catálogo Paramétrico de Hardware Unificado (`core/pecas/`):**
  * Hard Disk **3.5" Desktop** e **2.5" Notebook** (PCB, conectores SATA, prato espelhado, atuador, cabeçote dourado e parafusos).
  * SSD **NVMe M.2 2280** (furo M2 e entalhe M-Key via CSG).
  * Memória **RAM DDR4/DDR5** (chanfro de slot, travas laterais e barra RGB opcional).
  * **Cooler 120mm** (túnel central e furos de montagem via CSG, nº de pás configurável).
  * **Placa de Vídeo (GPU)** Dual ou Triple Fan (shroud escavado, dissipador, heatpipes, conector PCIe x16 e backplate).
* **Motor de Profundidade Neural (`motor_depth_v2.py` — Fase 2):**
  * **Multi-backend:** executa `onnx-community/depth-anything-v2-small` sobre **ONNX Runtime** por padrão (leve e 100% compatível com Python 3.14 sem exigir PyTorch), com suporte opcional ao backend **PyTorch/Transformers** (`depth-anything/Depth-Anything-V2-Small-hf`) para GPU CUDA.
  * Normalização robusta por percentis (2%–98%) **mascarada pelo canal alfa** (evita que o fundo distorça o relevo do objeto), controle de **Gama/Contraste**, **Inversão de Relevo** e visualização 2D do mapa de profundidade (paleta Inferno) na UI.
* **Motor Imagem -> Sólido 3D (`motor_imagem_v2.py`):**
  * Remoção automática de fundo offline via IA (`rembg` / `u2net` em sessão singleton).
  * **Sólido Texturizado + Relevo Suave:** malha dupla-face fechada (*watertight*) vetorizada em NumPy, suavização Gaussiana (`scipy`), modo simétrico opcional e `alphaMode="MASK"`.
  * **Extrusão de Contorno CAD:** vetorização por canal alfa (com fallback para luminância), suporte a múltiplos polígonos e furos internos com sanitização topológica (`shapely`).
* **Qualidade & Engenharia:** gerenciamento seguro de saídas ([core/paths.py](core/paths.py)), validação geométrica em tempo real ([core/validador.py](core/validador.py)) e suíte automatizada em `tests/`.

## Instalação

```powershell
python -m pip install -r requirements.txt
```

Para instalar dependências de desenvolvimento (`pytest`, `ruff`):

```powershell
python -m pip install -e ".[dev]"
```

## Execução

```powershell
python app_mak3d.py
```

A interface abrirá localmente no navegador em `http://127.0.0.1:7860`.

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
├── app_mak3d.py           # Interface Web Gradio (mak3d Studio v1.2)
├── motor_depth_v2.py      # Motor Depth Anything V2 (ONNX Runtime padrão + PyTorch opcional)
├── motor_imagem_v2.py     # Pipeline Imagem 2D -> Sólido 3D Watertight (rembg + Depth AI + CAD)
├── core/                  # Núcleo compartilhado
│   ├── paths.py           # Resolução segura de caminhos e rotação de saídas
│   ├── validador.py       # Validação de integridade de malhas e arquivos .glb
│   ├── csg_utils.py       # Operações booleanas Manifold3D
│   ├── materiais.py       # Biblioteca centralizada de materiais PBR
│   └── pecas/             # Catálogo paramétrico (hard_disk, ssd_nvme, memoria_ram, cooler, gpu)
├── tests/                 # Suíte de testes automatizados
├── Docs/                  # Documentação técnica, PRD, diagramas e plano de evolução
└── saida_glb/             # Diretório de saída dos modelos .glb gerados
```

## Documentação Técnica (`/Docs`)

* [PRD e Documentação Técnica](Docs/DOCUMENTACAO_TECNICA_PRD_MAK3D_STUDIO.md)
* [Diagramas de Arquitetura (Mermaid)](Docs/DIAGRAMAS_ARQUITETURA_MERMAID_MAK3D.md)
* [Especificação Fase 2 — Depth Anything V2](Docs/IMPLEMENTACAO_FASE2_DEPTH_ANYTHING_V2.md)
* [Análise Completa e Plano de Evolução](Docs/PLANO_EVOLUCAO_MAK3D.md)
