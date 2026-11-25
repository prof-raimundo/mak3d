# mak3d Studio

Motor local em Python para geração de modelos 3D (`glTF 2.0 / .glb`) com materiais **PBR**, operações booleanas reais (**CSG** via `Manifold3D`) e reconstrução 3D a partir de imagens 2D (`.jpg` / `.png`), integrado a uma interface web interativa em **Gradio**.

## Recursos Atuais (`v1.0.1`)

* **Catálogo Paramétrico de Hardware:** Hard Disk, SSD NVMe M.2 2280, Memória RAM RGB, Cooler 120mm (`core/pecas/`) e Placa de Vídeo (GPU Dual/Triple Fan).
* **Conversão Imagem -> 3D:** Placa texturizada com relevo e extrusão de silhueta CAD.
* **Integridade Geométrica & Caminhos Seguros:** Gerenciamento absoluto de caminhos em `core/paths.py`, validador de malhas/GLB em `core/validador.py` e suíte de testes automatizados em `tests/`.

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

Execução nativa (sem dependências extras):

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
├── app_mak3d.py           # Interface Web Gradio (mak3d Studio)
├── catalogo_3d.py         # Catálogo atual utilizado pela UI (em consolidação para core/)
├── gerar_hd_v2.py         # Gerador detalhado de HD 3.5"/2.5" (a migrar na Fase 1)
├── core/                  # Núcleo compartilhado (paths, validador, CSG, materiais e peças)
│   ├── paths.py           # Resolução segura de caminhos e rotação de saídas
│   ├── validador.py       # Validação de integridade de malhas e arquivos .glb
│   ├── csg_utils.py       # Operações booleanas Manifold3D e utilitários 2D->3D
│   ├── materiais.py       # Biblioteca de materiais PBR
│   └── pecas/             # Módulos paramétricos por componente
├── tests/                 # Suíte de testes automatizados
├── Docs/                  # Documentação técnica, PRD, diagramas e plano de evolução
└── saida_glb/             # Diretório de saída dos modelos .glb gerados
```

## Documentação Técnica (`/Docs`)

* [PRD e Documentação Técnica](Docs/DOCUMENTACAO_TECNICA_PRD_MAK3D_STUDIO.md)
* [Diagramas de Arquitetura (Mermaid)](Docs/DIAGRAMAS_ARQUITETURA_MERMAID_MAK3D.md)
* [Especificação Fase 2 — Depth Anything V2](Docs/IMPLEMENTACAO_FASE2_DEPTH_ANYTHING_V2.md)
* [Análise Completa e Plano de Evolução](Docs/PLANO_EVOLUCAO_MAK3D.md)
