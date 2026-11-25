# Análise Completa e Plano de Continuidade — mak3d Studio

**Data da Análise:** 25 de Novembro de 2026  
**Workspace:** `C:\DevProjetcs\mak3d`  
**Runtime Validado:** Python `3.14.5` (Windows x64)

---

## 1. Resumo Executivo

O **mak3d Studio** possui uma proposta de valor sólida e bem fundamentada: geração local/offline de modelos 3D em formato `glTF 2.0 (.glb)` com materiais PBR e operações booleanas reais (`Manifold3D`), combinando um catálogo paramétrico de hardware de PC com reconstrução 3D a partir de imagens 2D.

A auditoria completa entre os documentos em `/Docs` e o código efetivamente presente no disco revelou **três pontos críticos** a endereçar antes de avançar para a Fase 2 (`Depth Anything V2`):

1. **Divergência Documentação vs. Código (*Documentation Drift*):** O PRD (`DOCUMENTACAO_TECNICA_PRD_MAK3D_STUDIO.md`) marca como *"Concluído"* funcionalidades da v2 (`motor_imagem_v2.py` com `rembg`, filtro Gaussiano, malha dupla-face fechada e extrusão por canal alfa) que **ainda não existem no código-fonte**.
2. **Arquitetura Fragmentada e Regressão Geométrica:** O projeto foi bifurcado entre uma arquitetura modular inicial (`core/` e `core/pecas/`) e um script monolítico posterior (`catalogo_3d.py` + `app_mak3d.py`). Como consequência, a UI atual (`app_mak3d.py`) **perdeu recursos já implementados** em `core/pecas/` e `gerar_hd_v2.py` (Cooler 120mm, conector PCIe x16 e backplate da GPU, chanfros laterais da RAM, detalhamento completo do HD 3.5"/2.5" e `node_name` nos nós `.glb`).
3. **Ausência de Fundação de Engenharia:** O workspace não possui repositório Git (`.git`), `.gitignore`, `pyproject.toml`/`requirements.txt`, testes automatizados ou validação de integridade de malha (*watertight*).

---

## 2. Auditoria de Conformidade: `/Docs` vs. Código Real

### 2.1. Requisitos Funcionais (PRD)

| ID | Requisito no PRD | Status no PRD | Status Real no Código | Diagnóstico Detalhado |
| :--- | :--- | :---: | :---: | :--- |
| **RF-01** | Exportação Binária `.glb` | Concluído | **Parcial / Atendido** | `trimesh` exporta `.glb` corretamente, porém `catalogo_3d.py` perdeu os `node_name` semânticos que existiam em `core/pecas/`. |
| **RF-02** | Operações Booleanas CSG (`Manifold3D`) | Concluído | **Atendido** | `furar_malha` e `cortar_caixa` funcionam via `engine="manifold"` em `catalogo_3d.py` e `core/csg_utils.py`. |
| **RF-03** | Catálogo Paramétrico (HD 3.5"/2.5", SSD, RAM, Cooler 120mm, GPU) | Concluído | **Parcial (Regressão)** | A UI (`app_mak3d.py`) **não expõe o Cooler 120mm** (que só existe em `core/pecas/cooler.py`) nem o **HD 2.5"**. O `gerar_hd_35` da UI é um stub de 2 primitivas, ignorando o modelo completo de `gerar_hd_v2.py`. Na GPU do `catalogo_3d.py`, faltam o conector PCIe x16, backplate e o ajuste de comprimento para 2 fans (`21.0 cm`). |
| **RF-04** | Materiais PBR Nativos | Concluído | **Atendido** | `PBRMaterial` com `metallicFactor`, `roughnessFactor` e `emissiveFactor` implementado (porém duplicado entre `core/materiais.py`, `catalogo_3d.py` e inline em `core/pecas/ssd_nvme.py`). |
| **RF-05** | Remoção Automática de Fundo (`rembg` / `u2net`) | Concluído | **Não Implementado** | `rembg 2.0.88` e `onnxruntime 1.32.0` estão instalados no Python, mas **nenhum arquivo `.py` importa ou chama `rembg`**. |
| **RF-06** | Imagem -> Sólido 3D (Dupla-face fechada + Gaussiano + Extrusão Alfa) | Concluído | **Parcial (v1 apenas)** | `motor_imagem_v2.py` **não existe**. `catalogo_3d.py::imagem_para_relevo_3d` gera apenas uma **folha 2D aberta** (não *watertight*), sem suavização Gaussiana, sem face traseira e sem paredes laterais. `imagem_para_silhueta_3d` binariza escala de cinza (`arr < limiar`) em vez do canal alfa. |
| **RF-07** | Interface Web Local (`Gradio`) | Concluído | **Parcial (v1)** | `app_mak3d.py` funciona (Gradio `6.32.0`), mas está na v1: faltam controles de `Remover Fundo (rembg)`, `Volume Dupla-Face`, `Suavização (Sigma)`, seleção de Cooler/HD 2.5" e checkbox Depth AI. |
| **Fase 2** | Profundidade Neural (`Depth Anything V2`) | Planejado | **Não Implementado** | `motor_depth_v2.py` não existe e `torch`/`torchvision`/`transformers`/`accelerate` não estão instalados no ambiente. |

---

## 3. Auditoria Técnica: Bugs, Dívidas e Riscos Identificados

### 3.1. Problemas no Código Atual
1. **Concorrência e Caminhos Hardcoded (`app_mak3d.py`):** Arquivos gravados em nomes fixos (`saida_glb/modelo_da_imagem.glb`, `saida_glb/gpu_custom.glb`) com paths relativos ao CWD.
2. **Silhueta Frágil (`catalogo_3d.py` / `core/csg_utils.py`):** `imagem_para_silhueta_3d` pega apenas `max(contornos, key=len)` (perdendo logotipos compostos e furos internos) e não sanitiza geometrias auto-interceptantes (`poli.buffer(0)`).
3. **Inconsistência na GPU (`catalogo_3d.py`):** Com `num_fans=2`, o comprimento permanece fixo em `28.0 cm` (em `core/pecas/gpu.py` ajusta para `21.0 cm`).
4. **Duplicação de Materiais:** `core/pecas/ssd_nvme.py` cria materiais inline e `catalogo_3d.py` duplica `core/materiais.py` com chaves divergentes.

### 3.2. Revisão Preventiva da Especificação da Fase 2 (`IMPLEMENTACAO_FASE2_DEPTH_ANYTHING_V2.md`)
1. **Corrupção de UV com `process=True`:** `trimesh.Trimesh(..., process=True)` pode fundir vértices coincidentes, quebrando o alinhamento 1:1 com `TextureVisuals(uv=uv)`. Usar `process=False`.
2. **Distorção na Normalização Min-Max:** Rodar profundidade em `img_resized` (baixa resolução) com fundo transparente preenchido de preto distorce `d_min`/`d_max`. Inferir em resolução adequada (~518px) e normalizar Min-Max **apenas nos pixels do objeto (`alfa > 0.5`)**.
3. **Performance dos Loops de Faces:** Substituir laços duplos Python por indexação vetorizada em NumPy (ganho de 20x–50x).
4. **Compatibilidade Python 3.14 Windows:** `onnxruntime 1.32.0` já está instalado; adotar backend **ONNX Runtime** como padrão para `Depth-Anything-V2-Small` (~95 MB) e manter `torch`/`transformers` como backend opcional para CUDA.

---

## 4. Saneamento Executado (Artefatos Obsoletos)

### Removidos
* `gerar_hd.py` — Protótipo legado v0 sem PBR/CSG.
* `setup_projeto.py` — Script descartável de scaffolding com erros de indentação.
* `pecas/gpu.py` — Duplicata quebrada (`IndentationError` na linha 54), superada por `core/pecas/gpu.py`.
* `pecas/cooler_120mm.glb` e diretório `pecas/` — Binário extraviado em diretório de código-fonte.
* `main.py` — CLI legado quebrado (`ModuleNotFoundError` em `pecas.*`).
* `__pycache__/` — Cache de bytecode compilado.

### Preservados Intencionalmente (até a Fase 1)
* `gerar_hd_v2.py` — Contém a única implementação detalhada de HD 3.5"/2.5" PBR (será migrado para `core/pecas/hard_disk.py` na Fase 1 antes de ser removido).
* `saida_glb/*.glb` — Exportações geradas pelo usuário (devem entrar no `.gitignore` na Fase 0).

---

## 5. Plano de Continuidade e Fases de Evolução

| Fase | Versão | Status | Foco Principal | Principais Entregas |
| :--- | :---: | :---: | :--- | :--- |
| **Fase 0** | `v1.0.1` | **Concluída** | Fundação & Qualidade | Git + `.gitignore`, `pyproject.toml`/`requirements.txt`, `README.md`, testes `unittest`/`pytest`, `core/paths.py` e `core/validador.py`. |
| **Fase 1** | `v1.1.0` | **Concluída** | Consolidação & MVP Real | Catálogo unificado em `core/pecas/` (`hard_disk`, `ssd_nvme`, `memoria_ram`, `cooler`, `gpu`), remoção de `catalogo_3d.py` e `gerar_hd_v2.py`, `motor_imagem_v2.py` vetorizado (`rembg` + dupla-face *watertight* + Gaussiano + CAD multi-polígono com furos), UI `app_mak3d.py` v1.1 e `/Docs` atualizados. |
| **Fase 2** | `v1.2.0` | **Concluída** | Profundidade Neural | `motor_depth_v2.py` multi-backend (ONNX Runtime padrão + PyTorch opcional), normalização mascarada por alfa (percentis 2%–98%), preview 2D do mapa de profundidade e controle de gama/inversão Z na UI. |
| **Fase 3** | `v1.4.0` | **Concluída** | PBR Dinâmico & Multi-Formato | Presets PBR + color pickers (PCB, metal, RGB) e acabamento metálico, upload de imagem para backplate GPU / etiqueta HD, exportação `.glb`/`.gltf` autocontido/`.stl` (mm para impressão 3D)/`.obj`, telemetria com dimensões e volume na UI. |
| **Fase 4** | `v1.6` | Próxima | PC Builder Paramétrico | Placa-Mãe ATX/mATX, PSU, Gabinete, Water Cooler, sistema de encaixe `MountPoint`/sockets, vista explodida e cena `.glb` unificada. |
| **Fase 5** | `v2.0` | Planejada | Reconstrução 360° IA | Worker opcional `TripoSR` / `TRELLIS` / `Hunyuan3D-2` com detecção GPU, decimação controlada, remeshing *watertight* e bake PBR. |
| **Fase 6** | `v2.5` | Planejada | CLI Batch, API & Plugins | CLI (`typer`) para lote YAML/JSON, API REST (`FastAPI`), carregamento dinâmico de plugins de peças e visualizador WebGL com iluminação HDRI. |
