# Relatório de Descoberta (Fase 0 — Somente Leitura)

| Campo | Valor |
| --- | --- |
| **Status da Entrega** | **Concluída** (aguardando aprovação humana antes da Fase 1) |
| **Data** | 25/11/2026 |
| **Base Normativa** | `Docs/GUIA_PRODUCAO_ASSETS_VIRTUHAR3D.md` (seção 11.1) |
| **Repositórios Inspecionados** | `C:\DevProjetcs\mak3d` (`v2.5.0`) e `C:\DevProjetcs\virtuhar3d` (`v0.3.0`) |
| **Regra de Fase 0** | Nenhum arquivo de código ou conteúdo foi alterado; somente leitura e evidências reais. |

---

## 1. Respostas às Perguntas sobre o `mak3d` (Seção 11.1)

### 1.1 Como o `MountPoint` é representado? O exportador atual o inclui no GLB como nós?
* **Representação:** Definido em `core/mount_points.py:8-37` como `@dataclass(frozen=True) class MountPoint` com `nome: str`, `categoria: str`, `posicao: tuple[float, float, float]` (em `cm`), `rotacao_deg: tuple[float, float, float]` (Euler `sxyz`), `vetor_explosao: tuple[float, float, float]` e `limites_cm: tuple[float, float, float] | None`. O método `matriz_transformacao()` (`core/mount_points.py:19-37`) retorna matriz homogênea `4×4` (`mat_trans @ mat_rot`).
* **Hierarquia:** Os `MountPoint`s são retornados separadamente em dicionários por `obter_mount_points_placa_mae()` (`core/pecas/placa_mae.py:19-83`) e `obter_mount_points_gabinete()` (`core/pecas/gabinete.py:29-95`), e consumidos em Python por `acoplar_cena()` (`core/mount_points.py:40-63`) dentro de `core/pecas/pc_builder.py`.
* **Inclusão no GLB atual:** **Não.** Hoje `core/exportador.py:72-112` exporta apenas os nós com geometria presentes na `trimesh.Scene`; os `MountPoint`s **não** são adicionados ao grafo da cena como nós vazios (*empties*).

### 1.2 Quais são as unidades internas e onde ocorrem as conversões (cm, mm)?
* **Unidade interna:** **Centímetros (`cm`)** em todas as peças de `core/pecas/*.py` (ex.: `placa_mae.py:13-16` usa `(24.4, 30.5)` cm; `memoria_ram.py:17` usa `(13.33, 3.12, 0.12)` cm; `fonte_psu.py:28` usa `(15.0, 8.6, 15.0)` cm).
* **Conversões existentes:** A única conversão ocorre na camada de exportação para STL em `core/exportador.py:99-103` (`malha.apply_scale(10.0)` de `cm -> mm` quando `escala_stl_mm=True`), e na exibição textual em `core/validador.py:109-112`. **Nenhuma conversão para metros (`x0.01`) existe hoje.**

### 1.3 Quais peças existentes são reaproveitáveis e quantos triângulos produzem hoje?
Medição executada em `25/11/2026` diretamente no Python `3.14.5` via `core.validador.validar_geometria()`:

| Peça Atual (`core/pecas/`) | Geometrias | Vértices | Triângulos Atuais | Teto VIRTUHAR3D | Dimensões Atuais (`cm`) | Watertight | Reaproveitamento |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `memoria_ram(rgb=True)` | 5 | 72 | **120** | 2.000 | `13.33 × 3.42 × 0.48` | Sim | Alto (ajustar eixos Y-up/Z-comprimento, chanfro JEDEC DDR3/DDR4 e atlas) |
| `memoria_ram(rgb=False)` | 4 | 64 | **108** | 2.000 | `13.33 × 3.12 × 0.48` | Sim | Alto (base direta para `ram-b` PCB nua + chips visíveis) |
| `placa_mae(ATX)` | 16 | 448 | **852** | 15.000 | `24.40 × 30.50 × 3.98` | Sim | Alto (rotacionar para horizontal Y-up, ajustar eixos, adicionar EPS, F_PANEL, SATA, HDMI, serigrafia) |
| `fonte_psu` | 13 | 291 | **530** | 5.000 | `15.65 × 8.60 × 15.11` | Sim | Alto (separar nós pivô `ventoinha` e `interruptor`, criar variante compacta `fonte-b`) |
| `cooler_120mm` | 11 | 498 | **972** | 8.000 | `12.00 × 12.00 × 2.50` | Sim | Parcial (é fan de gabinete 120mm; `cooler-a` box e `cooler-b` torre exigem novas geometrias) |
| `hard_disk(3.5)` *(V1)* | 14 | 582 | **1.108** | 4.000 | `10.16 × 14.71 × 2.71` | Sim | Alto para V1 |
| `ssd_nvme` *(V1)* | 5 | 90 | **156** | 4.000 | `2.20 × 8.00 × 0.18` | Sim | Alto para V1 |
| `gpu(3)` *(V1)* | 10 | 618 | **1.196** | 12.000 | `28.00 × 12.65 × 4.94` | Sim | Alto para V1 |
| `gabinete(ATX)` *(V1)* | 11 | 352 | **676** | 25.000 | `46.00 × 48.80 × 22.00` | Sim | Alto para V1 (revisar transparência do vidro) |

### 1.4 Como o GLB é escrito? Suporta nós vazios, `extras`, materiais, texturas e UVs?
* **Biblioteca:** `trimesh 5.2.2` via `objeto.export(str(destino), file_type="glb")` (`core/exportador.py:95`).
* **Evidência experimental (Python `3.14.5` em memória):**
  * **Nós vazios (Empties):** `trimesh` exporta nós vazios adicionados via `scene.graph.update(frame_from=..., frame_to='ponto_teste', matrix=...)` no chunk JSON do GLB (`{'name': 'ponto_teste', 'matrix': [...]}`). Porém, emite `matrix` em vez de `translation`/`rotation` TRS e não garante automaticamente nó raiz único nomeado com o `id` da peça. Um normalizador leve do chunk JSON glTF 2.0 na camada de exportação resolve raiz única, TRS exato (`scale=(1,1,1)` implícito) e `extras`.
  * **`extras`:** `mesh.metadata['extras']` **não** foi serializado automaticamente em `nodes[i]` pelo `trimesh 5.2.2` no teste realizado (`NODES: [{'name': 'raiz_teste', 'mesh': 0}]`).
  * **Materiais, texturas e UVs:** Suporte nativo via `PBRMaterial` e `TextureVisuals(uv=uv, material=...)` (já usado em `motor_imagem_v2.py:293-303` e `core/pecas/hard_disk.py:67-76`). Porém, `trimesh` embute texturas como `image/png` por padrão; a conversão para WebP (`EXT_texture_webp`) + Meshopt (`EXT_meshopt_compression`) ocorrerá no pós-processamento (`@gltf-transform` ou Pillow+WebP).

### 1.5 O que o `validador.py` valida e o que pode ser reaproveitado?
* `core/validador.py:9-96` valida `num_geometrias`, `total_vertices`, `total_faces`, `todas_watertight`, `normais_consistentes`, `dimensoes_cm` (`extents`), `volume_cm3` e `tamanho_bytes`.
* **Reaproveitável:** Verificação básica de carregamento GLB, contagem de triângulos, *watertight* condicional (`solido: true`, AC-14) e `extents` (AC-11/AC-12).
* **Lacunas para AC-01..AC-19:** Precisa ser complementado por um validador de perfil VIRTUHAR3D para inspecionar JSON bruto do GLB (extensões `EXT_meshopt_compression`/`EXT_texture_webp`, ausência de Draco/câmeras/luzes/animações, contagem de materiais, formato/dimensão de texturas, pose `+Y`/`+Z` dos empties `ponto_*`, `scale=(1,1,1)`, nós animáveis e hash reprodutível AC-18).

### 1.6 Melhor ponto para plugar o perfil VIRTUHAR3D no `mak3d`
* **Pacote dedicado:** `core/perfis/virtuhar3d/` (ou `core/virtuhar3d/`) contendo o leitor de manifesto YAML, adaptadores/geradores de peças, exportador em metros (`Y-up`, raiz única, empties `ponto_*`), validador AC-01..AC-18 e gerador de fragmento `pecas.json`.
* **CLI (`cli.py`):** Subgrupo Typer `python cli.py virtuhar3d gerar <manifesto.yaml> --saida <dir>` e `python cli.py virtuhar3d validar <manifesto.yaml> --dir <dir>`, mantendo zero alteração nas APIs, peças e UI existentes do `mak3d` (seção 11.6).

### 1.7 Dependências e *wheels* para Python `3.14.5` (Windows x64)
* Todas as bibliotecas Python necessárias **já estão instaladas e validadas** em Python `3.14.5`: `trimesh 5.2.2`, `manifold3d 3.5.5`, `numpy 2.5.5`, `scipy 1.18.1`, `pillow 12.3.0` (suporte WebP testado: `PIL_WEBP_OK: 62 bytes`), `PyYAML 6.0.3`, `typer 0.29.2`, `rich 15.0.0`.
* **Nenhuma nova dependência Python** é necessária para a geração no `mak3d`.

### 1.8 Quantos testes existem hoje no `mak3d` e quanto tempo levam?
* **Quantidade:** **41 testes** em 7 arquivos (`tests/test_paths.py`, `test_hardware_models.py`, `test_image_pipeline.py`, `test_depth_v2.py`, `test_pbr_and_export.py`, `test_pc_builder.py`, `test_reconstrucao_360.py`, `test_plugins_cli_api.py`).
* **Tempo medido (evidência real `python -m unittest discover -s tests -v`):** `Ran 41 tests in 8.670s — OK`.

---

## 2. Respostas às Perguntas sobre o `VIRTUHAR3D` (Seção 11.1)

### 2.1 O que `npm run validate:assets` verifica hoje? Onde está o código?
* **Código:** `C:\DevProjetcs\virtuhar3d\scripts\validate-assets.ts` (linhas 1–459), acionado via `package.json:29` (`tsx scripts/validate-assets.ts`).
* **O que verifica hoje:**
  * Metadados de `content/data/pecas.json` (`validate-assets.ts:278-296`): regex de `id` (`^[a-z0-9-]+$`), `textoAlternativo` (`>= 5` chars), licença (`CC0` ou `CC-BY`), `autor`/`origem` não vazios, `modelo3d` terminando em `.glb`.
  * Binários em `public/modelos/**` (`validate-assets.ts:299-374`): cabeçalho GLB v2, `<= 1,5 MB` (`MAX_GLB_BYTES`, linha 6), presença de ao menos 1 nó `ponto_*` (linha 324), texturas **somente `image/webp`** e `<= 1024 px` (linhas 328–342), orçamento de triângulos `TRIANGLE_BUDGET_BY_TIPO` (linhas 12–25 e 346–351) e igualdade literal de `peca.pontosDeEncaixe` em `parsed.snapPoints` (linhas 352–358).
  * Orçamento por missão (`validate-assets.ts:377-421`): soma bytes (`<= 30 MB`) e teto estimado de triângulos (`<= 100.000`) de `content/data/missoes/*.json`.
  * **Nota:** Hoje `validate-assets.ts` ainda **não** verifica `EXT_meshopt_compression`, `gltf-validator`, pose `+Y/+Z` dos pontos (AC-10), `caixaEsperadaM` (AC-11), origem (AC-12), nós animáveis (AC-16) nem hash reprodutível (AC-18).

### 2.2 Qual é o esquema Zod de `pecas.json`?
* **Código:** `C:\DevProjetcs\virtuhar3d\content\src\schemas.ts` (linhas 8–159).
* **Campos normativos reais no código:**
  * `schemaVersion`: string SemVer `^\d+\.\d+\.\d+$` (`schemas.ts:8-10`, ex.: `"1.0.0"`).
  * `licenca`: `{ tipo: 'CC0' | 'CC-BY', autor: string, origem: string, url?: string }` (`schemas.ts:12-17`).
  * `modelo3d`: `^modelos\/[a-z0-9/_-]+\.glb$` (`schemas.ts:22-24`).
  * `pontosDeEncaixe`: `string[]` (`schemas.ts:25`), atualmente preenchido **com prefixo `ponto_`** em todos os 15 itens de `content/data/pecas.json`.
  * `PecaCaboSchema` (`schemas.ts:119-125`): `atributos: { categoria: 'energia_atx24' | 'energia_eps' | 'energia_pcie' | 'video' | 'sata' | 'esd', interface: string }`.
  * `PecaPlacaMaeSchema` (`schemas.ts:72-84`): `saidaVideo: boolean` (linha 81) e `conectoresEnergia: Array<'ATX_24P' | 'EPS_4P' | 'EPS_8P'>` (linha 82).

### 2.3 O carregador Three.js/R3F tem Meshopt e `EXT_texture_webp`?
* **Código:** `C:\DevProjetcs\virtuhar3d\web\src\three\gltfLoader.ts:1-20` e `package.json:49,56`.
* **Meshopt:** **Sim**, configurado (`await MeshoptDecoder.ready; loader.setMeshoptDecoder(MeshoptDecoder)` com `meshoptimizer@^1.3.0`).
* **`EXT_texture_webp`:** **Sim**, suportado nativamente pelo `GLTFLoader` do `three@0.187.0` em Chromium 157 / Firefox 160.

### 2.4 Existe cena de bancada ou visualizador? Como o encaixe usa os pontos?
* **Cena existente:** `web/src/three/BancadaScene.tsx:1-608` (usada por `BancadaWorkspace.tsx` e `PrototipoBancada.tsx:451`).
* **Inspetor de assets (`/dev/assets`):** **Não existe** em `web/src/App.tsx:19-35` (há apenas o protótipo da bancada `PrototipoBancada.tsx` e as telas do MVP).
* **Como o encaixe funciona hoje:**
  * `BancadaScene.tsx:45-59` define um mapa estático `SNAP_POINTS_WORLD` com 13 pontos (`ponto_placa_mae`, `ponto_fonte`, `ponto_monitor`, `ponto_aterramento`, `ponto_soquete`, `ponto_ram1`, `ponto_ram2`, `ponto_pcie1`, `ponto_24pinos`, `ponto_eps`, `ponto_cpu_fan`, `ponto_f_panel_power`, `ponto_hdmi_placa`).
  * `BancadaScene.tsx:281-316` carrega apenas `/modelos/teste/cpu-teste.glb` via `loadGlbAsset()` (extraindo `snapPoints` via `extractSnapPoints()` em `gltfLoader.ts:40-48`), enquanto todas as peças instaladas são desenhadas por primitivas TypeScript em `web/src/three/hardwareModels.ts:136-569` (chamado em `BancadaScene.tsx:205-242`).
  * **Em `/rules` (`rules/src/engine.ts`):**
    * Linha `195`: valida `!peca.pontosDeEncaixe.includes(ponto)` (comparação literal com `ponto_` — **incompatível com D-01 e D-02 sem alterar `/rules`**!).
    * Linha `176`: permite `cooler` sobre `cpu` no `ponto_soquete` (compatível com D-04).
    * Linhas `138-145`: mapeia cabos para `ponto_24pinos`, `ponto_eps`, `ponto_hdmi_placa`, `ponto_hdmi_monitor`, `ponto_sata1/2`.

### 2.5 Onde os GLBs ficam e como são servidos?
* **Armazenamento atual:** `public/modelos/**` (ex.: `public/modelos/teste/cpu-teste.glb`), validado por `scripts/validate-assets.ts:270` (`path.join(rootDir, 'public', 'modelos')`).
* **Serviço em produção (Docker + Nginx):** O build do Vite copia `public/**` para `dist/`, que é montado em `/usr/share/nginx/html` (`docker-compose.yml:61`). `infra/nginx/conf.d/virtuhar3d.conf:25-30` serve `^/(assets|modelos)/.*\.(js|css|glb|webp|woff2)$` a partir de `/usr/share/nginx/html` com cache imutável de 1 ano e MIME `model/gltf-binary` + `image/webp` (`infra/nginx/nginx.conf:13-16`).
* **Nota:** `./content/data` é montado apenas em `/usr/share/nginx/content` (`docker-compose.yml:62`, `virtuhar3d.conf:33-38`) — **não** há `/content/modelos` configurado hoje.

### 2.6 Qual é a convenção de unidades e eixos no `/web` hoje?
* **Unidades e eixos:** Metros, `Y-up`, sistema destro (`BancadaScene.tsx:482` câmera em `[0.65, 0.72, 0.92]`, `buildMinimalCpuGlb` em `scripts/build-test-glb.mjs:11-14` usa `0.04m × 0.004m × 0.04m`).
* **Atenção:** As geometrias provisórias de `web/src/three/hardwareModels.ts` usam proporções didáticas ampliadas (~1,5×, ex.: placa-mãe `0.46 × 0.012 × 0.38 m` na linha `194`, RAM `0.195 m` na linha `393`), que diferem da escala real 1:1 (`0.305 × 0.244 m` e `0.13335 m`) pedida pelo Doc. 12 e pelo Guia.

### 2.7 Há suporte para cabos rígidos de duas extremidades (D-03)?
* **Em `/rules` (`engine.ts:704-776`):** Um cabo é registrado por **um único ponto-chave** (`estado.instaladas[acao.ponto] = cabo.id`, ex.: `ponto_24pinos`, `ponto_eps`, `ponto_hdmi_placa` em `m01-bancada-post.json:124-142`).
* **Em `BancadaScene.tsx:524-530`:** O grupo 3D do cabo é posicionado na coordenada `SNAP_POINTS_WORLD[ponto]`. Logo, cabos rígidos com origem no conector da placa-mãe e segunda extremidade coincidindo com o layout fixo da bancada funcionam sem alterar `/rules`.

---

## 3. Tabela de Lacunas (Guia × Código Atual)

| Requisito do Guia | Estado Atual | Lacuna |
| :--- | :--- | :--- |
| Manifesto YAML como fonte única (seção 8.3) | Inexistente | Criar manifesto estruturado validado por esquema. |
| Exportador em **metros**, `Y-up`, origem no contato e raiz única (4.1, 4.2) | `mak3d` exporta em `cm`, centro geométrico | Criar camada de exportação do perfil VIRTUHAR3D em `mak3d`. |
| Empties `ponto_*` com pose `+Y`/`+Z` no GLB (5.1, 5.2) | `MountPoint` não é exportado no GLB | Serializar `MountPoint` como nós vazios TRS filhos do nó raiz. |
| Pós-processamento WebP + Meshopt preservando empties (8.5, 5.3) | `meshoptimizer` instalado no VIRTUHAR3D; `@gltf-transform/*`, `sharp` e `gltf-validator` ausentes | Instalar devDependencies de pipeline no VIRTUHAR3D (ou definir pipeline equivalente) + `keepLeaves: true`. |
| Validador completo AC-01..AC-19 + relatório JSON/MD (seção 9) | `validate-assets.ts` cobre parcialmente AC-01, AC-05, AC-06, AC-07, AC-09, AC-17, AC-19 | Estender validador com AC-02, AC-04, AC-08, AC-10..AC-14, AC-16, AC-18 e relatório estruturado. |
| Inspetor `/dev/assets` (seção 10) | Inexistente no `/web` | Criar rota de desenvolvimento fora do build de produção. |
| Assets MVP (15–17 peças + `pasta-gota`) | Apenas `public/modelos/teste/cpu-teste.glb` existe em disco | Produzir incrementalmente: Fatia Vertical -> Lotes A, B, C, D. |
| Carregamento dos `.glb` reais em `BancadaScene.tsx` | Usa `hardwareModels.ts` (primitivas inline) | Trocar fallback por `loadGlbAsset()` quando os GLBs forem aprovados. |

---

## 4. Resumo de Novas Divergências (`D-13` a `D-20`)

Todas detalhadas no modelo normativo em `Docs/assets/DIVERGENCIAS.md`:
* **`D-13`:** Conflito entre `D-01` (sem prefixo `ponto_` em `pecas.json`) e o código real de `rules/src/engine.ts:195`, `pecas.json` e `validate-assets.ts:352-358` (que exigem prefixo `ponto_`).
* **`D-14`:** Conflito entre `D-02` (`ponto_ram` único na RAM / 4 slots na placa) e o código real (`pecas.json:48-65,167,188` tem 2 slots e `validate-assets.ts:352-358` exige todos os `pontosDeEncaixe` no GLB da RAM).
* **`D-15`:** Divergência de IDs e nomes de pontos entre o Guia (`placa-mae-a`, `ram-a`, `ponto_video`, `ponto_pwr_sw_1/2`) e o código atual do VIRTUHAR3D (`placa-mae-lga1151`, `ram-ddr4-8gb`, `ponto_hdmi_placa`, `ponto_f_panel_power`), além da ausência de `cooler-b` e `fonte-b` em `pecas.json`.
* **`D-16`:** Destino dos GLBs no Guia (`/content/modelos/`) vs. destino real servido por Vite/Nginx/validador (`public/modelos/`).
* **`D-17`:** Schema Zod real (`content/src/schemas.ts`) diverge do exemplo do Guia (`schemaVersion` SemVer string, `licenca.url`, `saidaVideo: boolean`, `conectoresEnergia` enum, `PecaCaboSchema`).
* **`D-18`:** Ferramentas de pós-processamento Node (`@gltf-transform/*`, `sharp`, `gltf-validator`) não estão instaladas em `virtuhar3d/package.json`.
* **`D-19`:** Cabos rígidos com 2 extremidades (`D-03`) vs. modelo de 1 ponto-chave em `rules/src/engine.ts:757-763` e `BancadaScene.tsx:524-530`.
* **`D-20`:** Escala ampliada (~1,5×) das geometrias provisórias em `hardwareModels.ts` e `SNAP_POINTS_WORLD` vs. escala real 1:1 em metros exigida pelo Guia e Doc. 12.

---

## 5. Plano Proposto e Status das Entregas

| Fase | Entrega | Status |
| :--- | :--- | :---: |
| **Fase 0** | Descoberta somente leitura (`Docs/assets/RELATORIO_DESCOBERTA.md` e `Docs/assets/DIVERGENCIAS.md`) | **Concluída** |
| **Fase 1** | Fatia vertical: manifesto inicial + exportador perfil VIRTUHAR3D (metros, Y-up, empties) + `placa-mae` mínima + `ram` DDR4/DDR3 + WebP/Meshopt + validador AC + inspetor `/dev/assets` + teste de encaixe AC-22 | **Planejada** |
| **Fase 2 — Lote A** | `placa-mae` completa (`<= 15.000` tris, todos os pontos MVP + Reservados V1, teste golden dos pontos da fatia) | **Planejada** |
| **Fase 2 — Lote B** | CPUs (LGA1151 / AM4), Coolers (Box / Torre), `seringa-pasta` e `pasta-gota` (validação D-04 no inspetor) | **Planejada** |
| **Fase 2 — Lote C** | Fontes (500W / 120W compacta com pivôs `ventoinha`/`interruptor`) e cabos rígidos (ATX 24P, EPS, HDMI) | **Planejada** |
| **Fase 2 — Lote D** | Bancada ESD, Monitor Virtual (2 materiais + malha `tela`), `pulseira-esd` e `chave-fenda` | **Planejada** |
| **Fase 3** | Geração/validação de `pecas.json` (Zod), extensão do `validate:assets` (AC-19), benchmark GT 710 (AC-21) e fechamento documental | **Planejada** |

---

## 6. Decisões Humanas Obrigatórias Antes da Fase 1

Para respeitar a seção 11.1 e evitar retrabalho, **aguardo sua decisão** sobre:

1. **Nomenclatura de IDs e pontos (`D-13`, `D-14`, `D-15`) — CRÍTICO:**
   * **Opção A (Recomendada — zero impacto em `/rules` e E2E existentes):** Alinhar o manifesto do gerador aos IDs e pontos já usados em `virtuhar3d/content/data/pecas.json`, `m00`, `m01` e `rules/src/engine.ts` (`placa-mae-lga1151`, `ram-ddr4-8gb`, `ram-ddr3-4gb`, prefixo `ponto_` em `pontosDeEncaixe`, `ponto_hdmi_placa`, `ponto_f_panel_power`), adicionando apenas as variantes faltantes (`cooler-am4-torre`, `fonte-120w-compacta`, `pasta-gota`) quando desejado.
   * **Opção B:** Adotar os IDs curtos do Guia (`placa-mae-a`, `ram-a`, `ponto_ram` sem prefixo), o que exigirá migrar `pecas.json`, `m00`, `m01`, `validate-assets.ts` e adaptar `/rules`.
2. **Destino dos arquivos GLB (`D-16`) e local do manifesto (seção 8.3):**
   * Confirmar `C:\DevProjetcs\virtuhar3d\public\modelos\<tipo>\<id>.glb` como destino final (já servido por Vite e Nginx) e onde manter a fonte única do manifesto YAML (`mak3d/exemplos/virtuhar3d_mvp.yaml` ou `virtuhar3d/content/assets/manifesto-assets.yaml`).
3. **Instalação de `@gltf-transform/*` + `sharp` (`D-18`):**
   * Autoriza instalar `@gltf-transform/core`, `@gltf-transform/extensions`, `@gltf-transform/functions` e `sharp` como `devDependencies` no VIRTUHAR3D na Fase 1 para compressão Meshopt + WebP (ou prefere WebP direto em Python/Pillow no `mak3d` + Meshopt apenas via script Node)?
4. **Confirmação das decisões `D-03` (cabos rígidos), `D-11` (consumos W), licença (`CC0` — autor `Projeto VIRTUHAR3D`) e máquina de referência para AC-21.**
