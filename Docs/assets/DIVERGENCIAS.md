# Registro de Divergências — Produção de Assets VIRTUHAR3D

Este documento registra formalmente as divergências descobertas entre o [GUIA_PRODUCAO_ASSETS_VIRTUHAR3D.md](../GUIA_PRODUCAO_ASSETS_VIRTUHAR3D.md) e o código real dos repositórios `mak3d` e `virtuhar3d`, seguindo o formato da seção 11.5.

---

### D-13 — Prefixo `ponto_` em `pecas.json` (conflito com D-01)
- **Onde:** `virtuhar3d/content/data/pecas.json` (linhas 9, 28, 48–58, 84, 105, 126, 148, 167, 188, 209, 229, 249, 269, 289, 308), `virtuhar3d/scripts/validate-assets.ts` (linhas 352–358), `virtuhar3d/rules/src/engine.ts` (linhas 138–145, 195); Guia seções 3 (`D-01`) e 14.1.
- **O que diz o guia:** `pecas.json` deve guardar `pontosDeEncaixe` **sem** o prefixo `ponto_` (ex.: `["ram"]`), e o validador faz o mapeamento `ponto_` + id.
- **O que o código faz:** Todo o ecossistema VIRTUHAR3D (`pecas.json`, `m00`, `m01`, `rules/src/engine.ts:195` e `validate-assets.ts:352-358`) já usa **com** o prefixo `ponto_` literalmente (`"ponto_ram1"`, `"ponto_soquete"`, `"ponto_24pinos"`).
- **Impacto:** Remover o prefixo `ponto_` de `pecas.json` quebraria `rules/src/engine.ts` (cuja alteração é proibida pela seção 1.4/11.6) e todos os testes unitários/E2E do VIRTUHAR3D.
- **Opções:** A) Manter o prefixo `ponto_` tanto no GLB quanto em `pecas.json` (aderente ao código existente e ao Doc. 12 original). B) Alterar `/rules`, `pecas.json`, missões e `validate-assets.ts` para remover o prefixo.
- **Recomendação:** **Opção A** (zero impacto em `/rules` e testes existentes).
- **Status:** decidida (delegado ao agente por prof-raimundo em 25/11/2026 — adotada recomendação)

---

### D-14 — Encaixe de RAM: `ponto_ram` único vs. `ponto_ram1`/`ponto_ram2` (conflito com D-02)
- **Onde:** `virtuhar3d/content/data/pecas.json` (linhas 48–65, 167, 188), `virtuhar3d/scripts/validate-assets.ts` (linhas 352–358), `virtuhar3d/rules/src/engine.ts` (linha 195); Guia seções 3 (`D-02`), 6.4 e 6.7.
- **O que diz o guia:** A placa-mãe tem 4 slots (`ponto_ram1..4`) e a peça RAM tem um único empty `ponto_ram` no GLB.
- **O que o código faz:** `placa-mae-lga1151` declara `slotsRam: 2` (`ponto_ram1`, `ponto_ram2`); `ram-ddr4-8gb` e `ram-ddr3-4gb` declaram `"pontosDeEncaixe": ["ponto_ram1", "ponto_ram2"]`; `validate-assets.ts:352-358` falha se qualquer item de `pontosDeEncaixe` não existir como nó `ponto_*` no GLB da peça; e `engine.ts:195` valida `peca.pontosDeEncaixe.includes(ponto)`.
- **Impacto:** Um GLB de RAM contendo apenas `ponto_ram` falharia em `npm run validate:assets` na linha 354 do script atual.
- **Opções:** A) Manter `ponto_ram` único no GLB da RAM e atualizar apenas `scripts/validate-assets.ts` para reconhecer casamento por prefixo (`ponto_ram` satisfaz `ponto_ram1..4`), mantendo `pecas.json` compatível com `/rules`. B) Incluir `ponto_ram` + aliases `ponto_ram1`/`ponto_ram2` no GLB da RAM (na mesma origem `(0,0,0)`).
- **Recomendação:** **Opção A** (geometria limpa com 1 ponto de contato real e compatibilidade total com `/rules`).
- **Status:** decidida (delegado ao agente por prof-raimundo em 25/11/2026 — adotada recomendação)

---

### D-15 — IDs de peças, nomes de pontos e variantes faltantes (`cooler-b`, `fonte-b`)
- **Onde:** `virtuhar3d/content/data/pecas.json` (linhas 4–322), `virtuhar3d/content/data/missoes/m00-tutorial-esd.json`, `m01-bancada-post.json`, `virtuhar3d/web/src/three/BancadaScene.tsx` (linhas 45–59); Guia seção 6.
- **O que diz o guia:** IDs curtos (`bancada`, `monitor`, `placa-mae-a`, `cpu-a`, `cpu-b`, `cooler-a`, `cooler-b`, `ram-a`, `ram-b`, `fonte-a`, `fonte-b`, `cabo-24pinos`, `cabo-eps`, `cabo-video`, `pulseira`, `seringa-pasta`) e pontos `ponto_video`, `ponto_entrada_video`, `ponto_pwr_sw_1`, `ponto_pwr_sw_2`, `ponto_ponta`, `ponto_bico`.
- **O que o código faz:** Usa IDs descritivos (`bancada-esd`, `monitor-virtual`, `placa-mae-lga1151`, `cpu-lga1151-i3`, `cpu-am4-ryzen`, `cooler-lga1151`, `ram-ddr4-8gb`, `ram-ddr3-4gb`, `fonte-500w`, `cabo-atx-24p`, `cabo-eps-8p`, `cabo-video-hdmi`, `pulseira-esd`, `pasta-termica`, `chave-fenda`) e pontos `ponto_hdmi_placa`, `ponto_hdmi_monitor`, `ponto_f_panel_power`. Ainda não possui `cooler-b` nem `fonte-b` cadastrados em `pecas.json`.
- **Impacto:** Gerar arquivos com IDs diferentes dos declarados em `pecas.json` impediria o carregamento e a validação automática em `validate-assets.ts:344`.
- **Opções:** A) Usar os IDs e nomes de pontos reais de `pecas.json` no manifesto do gerador, cadastrando as novas variantes (`cooler-am4-torre`, `fonte-120w-compacta`, `pasta-gota`) seguindo a mesma convenção descritiva. B) Renomear todo o catálogo e missões do VIRTUHAR3D para os IDs curtos do Guia.
- **Recomendação:** **Opção A** (preserva 100% dos testes e missões M00/M01 já verificados no VIRTUHAR3D).
- **Status:** decidida (delegado ao agente por prof-raimundo em 25/11/2026 — adotada recomendação)

---

### D-16 — Diretório final dos GLBs: `/content/modelos/` vs. `/public/modelos/`
- **Onde:** `virtuhar3d/scripts/validate-assets.ts` (linha 270), `virtuhar3d/web/src/three/BancadaScene.tsx` (linha 284), `virtuhar3d/infra/nginx/conf.d/virtuhar3d.conf` (linhas 25–30), `virtuhar3d/docker-compose.yml` (linhas 61–62); Guia seções 8.1, 8.2 e 8.6.
- **O que diz o guia:** Copiar os GLBs finais para `/content/modelos/<tipo>/`.
- **O que o código faz:** Tanto o Vite (que copia `public/` para `dist/`) quanto o Nginx (`root /usr/share/nginx/html`, `location ~* ^/(assets|modelos)/`) quanto `validate-assets.ts` (`path.join(rootDir, 'public', 'modelos')`) esperam os arquivos em **`public/modelos/<tipo>/<id>.glb`**.
- **Impacto:** Colocar os arquivos em `/content/modelos/` faria com que não fossem servidos pelo Vite/Nginx nem encontrados por `npm run validate:assets`.
- **Opções:** A) Usar `public/modelos/<tipo>/<id>.glb` como destino final oficial. B) Alterar Nginx, Docker Compose, Vite e `validate-assets.ts` para servir `/content/modelos/`.
- **Recomendação:** **Opção A**.
- **Status:** decidida (delegado ao agente por prof-raimundo em 25/11/2026 — adotada recomendação)

---

### D-17 — Divergências de campos no Schema Zod (`content/src/schemas.ts`)
- **Onde:** `virtuhar3d/content/src/schemas.ts` (linhas 8–17, 72–84, 119–125); Guia seções 6.4, 6.9, 8.3 e 14.1.
- **O que diz o guia:** `schemaVersion: 1` (inteiro), `licenca.endereco`, `placa_mae.atributos.saidaVideo: ["HDMI"]`, `conectoresEnergia: ["24 pinos", "EPS 8"]`, `cabo.atributos: { conector, comprimentoM }`.
- **O que o código faz:** `schemaVersion` é string SemVer (`"1.0.0"`), `licenca` usa `url` (opcional), `saidaVideo` é `boolean`, `conectoresEnergia` usa enum `['ATX_24P', 'EPS_4P', 'EPS_8P']`, e `PecaCaboSchema` usa `{ categoria, interface }`.
- **Impacto:** Um fragmento de `pecas.json` gerado no formato do Apêndice 14.1 falharia em `npm run validate:content`.
- **Opções:** A) Gerar fragmentos de `pecas.json` estritamente aderentes ao `content/src/schemas.ts` vigente. B) Alterar os schemas Zod e migrar os JSONs existentes.
- **Recomendação:** **Opção A**.
- **Status:** decidida (delegado ao agente por prof-raimundo em 25/11/2026 — adotada recomendação)

---

### D-18 — Pacotes Node de pós-processamento (`@gltf-transform/*`, `sharp`, `gltf-validator`) ausentes
- **Onde:** `virtuhar3d/package.json` (linhas 32–75); Guia seções 8.5 e 9 (`AC-02`, `AC-04`).
- **O que diz o guia:** Pós-processamento em Node com `@gltf-transform/core`, `@gltf-transform/extensions`, `@gltf-transform/functions`, `meshoptimizer` e `sharp`, além de validação com `gltf-validator`.
- **O que o código faz:** `meshoptimizer@^1.3.0` já está instalado em `virtuhar3d/package.json:49`, mas `@gltf-transform/*`, `sharp` e `gltf-validator` ainda não estão listados. Em contrapartida, no `mak3d` (Python `3.14.5`), Pillow já possui suporte nativo a WebP (`PIL_WEBP_OK`).
- **Impacto:** Sem instalar `@gltf-transform/*` (ou `gltfpack`), o critério `AC-04` (`EXT_meshopt_compression`) não pode ser produzido automaticamente.
- **Opções:** A) Instalar `@gltf-transform/core`, `@gltf-transform/extensions`, `@gltf-transform/functions`, `sharp` e `gltf-validator` como `devDependencies` no VIRTUHAR3D para rodar `npm run assets:build`. B) Gerar WebP diretamente em Python (`Pillow`) no `mak3d` e instalar apenas `@gltf-transform/core`/`functions`/`extensions` no VIRTUHAR3D (sem exigir `sharp` nativo).
- **Recomendação:** **Opção B** (elimina compilação/binário extra do `sharp`, gera WebP reprodutível em Python/Pillow com `EXT_texture_webp` e aplica `dedup` + `prune({ keepLeaves: true })` + `meshopt` via `@gltf-transform` + `meshoptimizer` já presente).
- **Status:** decidida (delegado ao agente por prof-raimundo em 25/11/2026 — adotada recomendação)

---

### D-19 — Cabos rígidos com 2 extremidades (`D-03`) vs. registro por 1 ponto em `/rules`
- **Onde:** `virtuhar3d/rules/src/engine.ts` (linhas 137–162, 757–763), `virtuhar3d/content/data/missoes/m01-bancada-post.json` (linhas 124–142), `virtuhar3d/web/src/three/BancadaScene.tsx` (linhas 524–530); Guia seções 3 (`D-03`) e 6.9.
- **O que diz o guia:** Cabo rígido com dois pontos de extremidade compatíveis com o layout fixo da bancada.
- **O que o código faz:** `/rules` registra o cabo no único ponto de destino (`ponto_24pinos`, `ponto_eps`, `ponto_hdmi_placa`) e `BancadaScene.tsx` o renderiza nessa posição.
- **Impacto:** Nenhum bloqueio em `/rules`, desde que o comprimento e a curva do cabo rígido no `mak3d` sejam derivados das coordenadas exatas entre `ponto_placa_mae` + `ponto_24pinos/eps/hdmi_placa` e `ponto_fonte`/`ponto_monitor` no layout da bancada.
- **Opções:** A) Derivar os vetores dos cabos rígidos diretamente das coordenadas do manifesto da bancada. B) Desenhar o corpo do cabo proceduralmente em tempo de execução no Three.js entre os dois pontos.
- **Recomendação:** **Opção A** para o MVP (mantém `D-03` e 0 lógica extra no `/web`).
- **Status:** decidida (delegado ao agente por prof-raimundo em 25/11/2026 — adotada recomendação)

---

### D-20 — Escala ampliada (~1,5×) no protótipo `hardwareModels.ts` vs. escala real 1:1 (metros)
- **Onde:** `virtuhar3d/web/src/three/hardwareModels.ts` (linhas 140–194, 393), `virtuhar3d/web/src/three/BancadaScene.tsx` (linhas 45–59); Guia seções 4.2 e 6.
- **O que diz o guia:** Todos os assets em escala real 1:1 em metros (placa-mãe ATX = `0,305 × 0,0016 × 0,244 m`; RAM = `0,13335 m`).
- **O que o código faz:** As geometrias provisórias de `hardwareModels.ts` usam dimensões ampliadas (~1,5×, ex.: placa-mãe `0,46 × 0,38 m`, RAM `0,195 m`) com coordenadas fixas correspondentes em `SNAP_POINTS_WORLD`.
- **Impacto:** Ao substituir as primitivas provisórias por GLBs em escala real 1:1, as coordenadas de encaixe da placa-mãe na `BancadaScene.tsx` devem ser lidas dinamicamente dos empties `ponto_*` do GLB (`extractSnapPoints`), e não do mapa fixo ampliado.
- **Opções:** A) Gerar todos os GLBs em escala real 1:1 (conforme Doc. 12 e AC-11) e usar `extractSnapPoints()` no inspetor/bancada para posicionamento exato. B) Escalar os GLBs fora da escala real para casar com `SNAP_POINTS_WORLD`.
- **Recomendação:** **Opção A** (cumpre AC-11, AC-12 e o Doc. 12).
- **Status:** decidida (delegado ao agente por prof-raimundo em 25/11/2026 — adotada recomendação)

---

### D-21 — Ausência de `ponto_f_panel_reset` e pontos V1 em `placa-mae-lga1151.pontosDeEncaixe`
- **Onde:** `mak3d/exemplos/virtuhar3d_mvp.yaml`, `virtuhar3d/content/data/pecas.json`, `virtuhar3d/web/src/three/BancadaScene.tsx` e `virtuhar3d/e2e/virtuhar3d.e2e.spec.ts:168`.
- **Divergência:** O simulador VIRTUHAR3D utiliza o pino distrator `ponto_f_panel_reset` (RN-09 / `pino_painel_incorreto`) e os conectores `ponto_sata1`/`ponto_sata2`/`ponto_m2` na placa-mãe, mas `ponto_f_panel_reset` não existia no GLB da placa-mãe e os pontos SATA/M.2 não constavam em `pecas.json`.
- **Resolução:** Incluído `ponto_f_panel_reset` no bloco F_PANEL (`[0.11292, 0.0056, 0.104]`) da `placa-mae-lga1151` no `mak3d` e sincronizada a lista completa de 13 `pontosDeEncaixe` entre `mak3d` e `virtuhar3d/content/data/pecas.json`.
- **Status:** resolvida em 26/11/2026 (100% alinhado)

---

### D-22 — Desalinhamento milimétrico dos cabos rígidos MVP (`cabo-atx-24p`, `cabo-eps-8p`, `cabo-video-hdmi`)
- **Onde:** `mak3d/exemplos/virtuhar3d_mvp.yaml` (linhas 459, 499, 539) vs. coordenadas reais de `bancada-esd`, `placa-mae-lga1151`, `fonte-500w` e `monitor-virtual`.
- **Divergência:** As extremidades finais dos cabos rígidos tinham desvios de 32 mm a 171 mm em relação aos vetores reais entre as portas da placa-mãe e os conectores da fonte/monitor na bancada 1:1.
- **Resolução:** Recalculados os 3 pontos finais com precisão `<= 0,5 mm` e adicionada asserção matemática permanente em `mak3d/tests/test_virtuhar3d_v1.py` (`test_d21_d22_alinhamento_exato_cabos_e_reset_sw`).
- **Status:** resolvida em 26/11/2026 (100% alinhado)

---

### D-23 — Apoio `ponto_gabinete` ausente na `bancada-esd` para a missão V1 M02
- **Onde:** `mak3d/exemplos/virtuhar3d_mvp.yaml` e `virtuhar3d/content/data/missoes/m02-montagem-gabinete.json`.
- **Divergência:** A missão M02 posiciona `gabinete-atx` em `ponto_gabinete` sobre a bancada ESD, mas `bancada-esd.glb` só possuía `ponto_placa_mae`.
- **Resolução:** Adicionado `ponto_gabinete: [-0.12, 0.800, 0.06]` em `bancada-esd` no `mak3d` e em `pecas.json`.
- **Status:** resolvida em 26/11/2026 (100% alinhado)

---

### D-24 — Divergência de licença, `alturaMm` do cooler box e tipo numérico de `consumoW` em `pecas.json`
- **Onde:** `virtuhar3d/content/data/pecas.json` vs. `mak3d/core/virtuhar3d/pecas_json_gen.py` e `exemplos/virtuhar3d_mvp.yaml`.
- **Divergência:** `placa-mae-lga1151` ainda listava licença legada `CC-BY` ("Adaptação Blender") apesar de o GLB real ser CC0 gerado pelo `mak3d`; `cooler-lga1151` declarava `alturaMm: 70` com geometria real de `65 mm`; e `pecas_json_gen.py` serializava `consumoW` como `float` (`35.0`).
- **Resolução:** Unificado `consumoW` inteiro em `pecas_json_gen.py`, alinhado `alturaMm: 65` com a geometria real de `0,065 m` e sincronizado `virtuhar3d/content/data/pecas.json` diretamente com a saída normativa CC0 do `mak3d` (`3.5.0`).
- **Status:** resolvida em 26/11/2026 (100% alinhado)

---

### D-25 — Cobertura completa dos 9 assets V1 (M02 — Gabinete) no `mak3d` e bug de `estadoInicial.pecasInstaladas` no validador
- **Onde:** `mak3d/core/virtuhar3d/lote_v1.py`, `mak3d/exemplos/virtuhar3d_v1.yaml` e `virtuhar3d/scripts/validate-assets.ts:403`.
- **Divergência:** O `mak3d` cobria apenas os 16 assets do MVP enquanto o `virtuhar3d` já demanda 9 novos assets V1 (M02); além disso, `validate-assets.ts` lia `estadoInicial?.instaladas` em vez de `estadoInicial?.pecasInstaladas` (ignorando peças pré-instaladas no orçamento da missão) e não validava `AC-04` (Draco proibido) nem `AC-13` (escala `1,1,1`).
- **Resolução:** Implementado o `lote_v1.py` completo (9 geradores normativos WebP/CC0/metros/animáveis) no `mak3d`, pós-processados todos os 25 GLBs via `npm run assets:build` (Meshopt + `gltf-validator` 0 erros), corrigido `validate-assets.ts` (incluindo `pecasInstaladas`, soma real de triângulos, `AC-04` e `AC-13`) e atualizado o `AssetInspector.tsx` para ler dinamicamente todo o catálogo de 24 peças + `pasta-gota`.
- **Status:** resolvida em 26/11/2026 (100% alinhado)
