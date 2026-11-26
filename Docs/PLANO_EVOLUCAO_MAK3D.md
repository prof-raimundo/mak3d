# Análise Completa e Plano de Evolução — mak3d Studio (`v2.5.0`)

**Última Atualização:** 25 de Novembro de 2026  
**Workspace:** `C:\DevProjetcs\mak3d`  
**Runtime Validado:** Python `3.14.5` (Windows x64) | **Status do Roadmap:** **Todas as Fases (0 a 6) Concluídas**

---

## 1. Evolução e Estado Atual

Desde a auditoria inicial que identificou divergências entre `/Docs` e o código-fonte, fragmentação entre `catalogo_3d.py`/`core/` e ausência de versionamento e testes, o projeto passou por **5 entregas incrementais (Fases 0 a 4)**, atingindo a versão **`v1.6.0`**:

1. **Saneamento Concluído:** Artefatos obsoletos e quebrados removidos (`gerar_hd.py`, `setup_projeto.py`, `main.py`, `pecas/gpu.py`, `pecas/cooler_120mm.glb`, `catalogo_3d.py` e `gerar_hd_v2.py` migrado para `core/pecas/hard_disk.py`).
2. **Base de Engenharia Estabelecida:** Git inicializado na branch `main` com commits atômicos, `.gitignore`, `pyproject.toml`, `requirements.txt`, `core/paths.py`, `core/validador.py` e 31 testes automatizados garantindo integridade *watertight* e consistência de normais.
3. **Alinhamento 100% Documentação <-> Código:** Todos os módulos documentados em `/Docs` existem, estão integrados à UI (`app_mak3d.py`) e possuem cobertura automatizada.

---

## 2. Histórico de Fases e Roadmap Atualizado

| Fase | Versão | Status | Foco Principal | Principais Entregas |
| :--- | :---: | :---: | :--- | :--- |
| **Fase 0** | `v1.0.1` | **Concluída** | Fundação & Qualidade | Git + `.gitignore`, `pyproject.toml`/`requirements.txt`, `README.md`, `core/paths.py`, `core/validador.py` e suíte de testes inicial. |
| **Fase 1** | `v1.1.0` | **Concluída** | Consolidação & MVP Real | Catálogo unificado em `core/pecas/`, remoção de duplicatas (`catalogo_3d.py` / `gerar_hd_v2.py`), `motor_imagem_v2.py` vetorizado *watertight* (`rembg` + Gaussiano + CAD multi-polígono com furos). |
| **Fase 2** | `v1.2.0` | **Concluída** | Profundidade Neural | `motor_depth_v2.py` multi-backend (**ONNX Runtime** padrão + PyTorch opcional), composição neutra, normalização mascarada por alfa (`2%–98%`), gama, inversão Z e preview 2D Inferno na UI. |
| **Fase 3** | `v1.4.0` | **Concluída** | PBR Dinâmico & Multi-Formato | 5 presets PBR, 3 acabamentos metálicos, color pickers (PCB, metal, RGB), etiqueta HD / backplate GPU, exportação `.glb`, `.gltf` autocontido, `.stl` (`mm` para impressão 3D) e `.obj`, telemetria com dimensões e volume. |
| **Fase 4** | `v1.6.0` | **Concluída** | PC Builder Paramétrico | Placa-Mãe ATX/mATX, Fonte PSU, Water Cooler AIO 240mm, Gabinete Mid-Tower/mATX com vidro temperado, sistema `MountPoint`, validação mecânica (ATX vs. mATX e folga GPU), aba **PC Builder** e **Vista Explodida**. |
| **Fase 5** | `v2.0.0` | **Concluída** | Reconstrução 360° IA | `motor_reconstrucao_360.py` (motor volumétrico 360° nativo `Marching Cubes` + EDT + Depth AI + workers isolados `TripoSR`/`TRELLIS`/`Hunyuan3D-2` + detecção CUDA/DirectML/CPU) e `core/pos_processamento.py` (reparo *watertight*, decimação, escala `cm`, auto-orientação `Y=0`, textura dilatada anti-halo) integrados na Aba 4 da UI. |
| **Fase 6** | `v2.5.0` | **Concluída** | CLI Batch, API & Plugins | Sistema de plugins dinâmicos (`core/plugins.py` + `plugins/suporte_gpu.py`), CLI profissional (`cli.py` via `typer`/`rich` + geração em lote YAML/JSON + `exemplos/catalogo_batch.yaml`) e API REST headless (`api/server.py` via `FastAPI` + fila assíncrona de jobs 360°). |
| **Fase 7.0** | `v2.5.0` | **Concluída** | Descoberta VIRTUHAR3D (§11.1) | Relatório somente leitura (`Docs/assets/RELATORIO_DESCOBERTA.md`) e registro de divergências (`Docs/assets/DIVERGENCIAS.md`: `D-13` a `D-20`) cruzando `mak3d` × `virtuhar3d`. |
| **Fase 7.1** | `v3.0.0` | **Concluída** | Fatia Vertical VIRTUHAR3D (§11.2) | Perfil exportador (metros, Y-up, WebP, empties `ponto_*`), `placa-mae-lga1151` + `ram-ddr4-8gb`/`ram-ddr3-4gb`, Meshopt + `gltf-validator` (`0 erros`), validador `AC-01`..`AC-18`, inspetor dev-only `/dev/assets` (`AC-22`) e `Docs/assets/fase1/`. |
| **Fase 8** | `v3.2.0` | **Concluída** | Pacote MVP VIRTUHAR3D (Lotes A–D) | 15 peças do catálogo + auxiliar `pasta-gota` (`16` GLBs Meshopt+WebP, `5.160` tris, `182,3 KiB`, `gltf-validator` 0 erros), nós animáveis `ventoinha`/`interruptor`/`tela`, empilhamento D-04, fragmento Zod 15 peças e `Docs/assets/fase2/`. |
| **Fase 8.5** | `v3.3.0` | **Planejada** | Fechamento MVP (§11.4) | Sincronização de `pecas.json`/créditos, benchmark GT 710 (`AC-21`), atualização do Doc. 12 e README `mak3d`. |
| **Fase 9** | `v3.5.0` | **Planejada** | Pacote V1 VIRTUHAR3D | Gabinete painel removível, SSD/HD, GPU, espaçadores/espelho/cabos SATA e F_PANEL + sincronizador Zod e thumbnails WebP. |
| **Fase 10** | `v4.0.0` | **Planejada** | Defeitos V5 + Foto do Lab -> Asset | Variantes paramétricas com defeitos físicos, equipamentos de reparo V5 e fluxo `Foto Real -> Depth/360° -> Asset VIRTUHAR3D`. |

---

## 3. Detalhamento das Próximas Fases

### Fase 5 — Reconstrução 360° Volumétrica via IA (`v2.0`)
* **Objetivo:** Reconstruir objetos 3D completos (frente, laterais e verso reais) a partir de uma única imagem 2D, complementando o modo relevo 2.5D da Fase 2.
* **Entregas Planejadas:**
  1. Módulo `motor_reconstrucao_360.py` com execução em worker/processo isolado e detecção automática de aceleração GPU (CUDA / DirectML) + aviso de tempo estimado em CPU.
  2. Suporte plugável a modelos locais de *Single-Image-to-3D* (`TripoSR`, `TRELLIS` ou `Hunyuan3D-2`).
  3. Pipeline de pós-processamento automático: auto-alinhamento de eixos, normalização de escala em `cm`, decimação configurável (*5k / 25k / 80k* triângulos), reparo *watertight* e empacotamento PBR em `.glb`/`.stl`.

### Fase 6 — Plataforma Extensível: CLI Batch, API REST & Ecossistema (`v2.5`)
* **Objetivo:** Permitir automação industrial de catálogos 3D e integração headless com e-commerces e pipelines CI/CD.
* **Entregas Planejadas:**
  1. **CLI (`mak3d` via `typer`):** Comandos `mak3d hardware`, `mak3d pc-build`, `mak3d image2mesh` e `mak3d batch catalogo.yaml`.
  2. **API Headless (`FastAPI` + `uvicorn`):** Endpoints REST para geração sob demanda com fila assíncrona para tarefas pesadas de IA.
  3. **Sistema de Plugins:** Registro dinâmico de novas peças paramétricas e presets PBR em pasta `plugins/`.
  4. **Visualizador WebGL Avançado (Opcional):** Iluminação HDRI (*Studio Lighting*), wireframe, inspeção de árvore de nós (`gabinete/`, `placa_mae/`, etc.) e capturas ortográficas automáticas (thumbnails PNG).
