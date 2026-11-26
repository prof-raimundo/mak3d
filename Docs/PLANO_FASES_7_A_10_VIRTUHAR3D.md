# Plano das Próximas Fases — Integração `mak3d Studio` × `VIRTUHAR3D` (Fases 7 a 10)

**Projeto Alvo Integrado:** `C:\DevProjetcs\virtuhar3d` (`v0.3.0`)  
**Motor Gerador:** `C:\DevProjetcs\mak3d` (`v2.5.0` -> `v4.0.0`)  
**Data:** 25 de Novembro de 2026

---

## 1. Contexto e Objetivo

O **VIRTUHAR3D** (Laboratório Virtual 3D Educacional de Montagem e Manutenção de Computadores) já conta com arquitetura web completa (`React`/`Three.js`/`R3F`, `Fastify`/`PostgreSQL`, motor de regras `/rules`, schemas Zod em `/content` e validador estrito em `scripts/validate-assets.ts`), mas atualmente dispõe apenas de `public/modelos/teste/cpu-teste.glb` e utiliza geometrias provisórias inline em `web/src/three/hardwareModels.ts`.

As **Fases 7 a 10** evoluem o **mak3d Studio** para operar como a **Fábrica Oficial de Assets 3D (CC0)** do VIRTUHAR3D, gerando modelos `.glb` em conformidade integral com o **Documento 12** e aprovados diretamente no portão `npm run validate:assets`.

---

## 2. Contrato Técnico de Assets do VIRTUHAR3D

1. **Unidade e Orientação:** Metros (`1:1`, fator `x0.01` a partir de `cm`), eixo `Y` para cima (`Y-up`) e origem `(0, 0, 0)` no ponto de contato principal.
2. **Pontos de Encaixe (`ponto_*`):** Nós vazios (Empties) nomeados exatamente conforme `pontosDeEncaixe` em `content/data/pecas.json`, com eixo `+Y` no sentido de extração.
3. **Texturas:** Estritamente `image/webp` com dimensão máxima `<= 1024×1024 px` (`<= 512×512 px` em peças pequenas).
4. **Orçamentos:** `<= 1,5 MB` por `.glb`, `<= 30 MB` por missão, `<= 100.000` triângulos visíveis por cena e limites por categoria (`cpu <= 1k`, `ram/bancada/ferramenta <= 2k`, `monitor/cabo <= 3k`, `armazenamento <= 4k`, `fonte <= 5k`, `cooler <= 8k`, `gpu <= 12k`, `placa_mae <= 15k`, `gabinete <= 25k`).
5. **Compressão e Performance:** glTF 2.0 binário (`.glb`) com compressão opcional **Meshopt**, materiais simples (poucos draw calls) visando `>= 30 FPS` em Core i3 5ª gen + 4 GB RAM + NVIDIA GT 710.
6. **Licenciamento e Acessibilidade:** Licença `CC0` (autoria própria sem marcas registradas) + metadados `textoAlternativo` compatíveis com Zod (`CatalogoPecasSchema`).

---

## 3. Roadmap das Fases 7 a 10 (alinhado ao `GUIA_PRODUCAO_ASSETS_VIRTUHAR3D.md`)

| Fase | Subetapa no Guia | Versão | Status | Foco Principal | Principais Entregas |
| :---: | :--- | :---: | :---: | :--- | :--- |
| **Fase 7.0** | **Guia §11.1 — Fase 0 (Descoberta)** | `v2.5.0` | **Concluída** | Descoberta somente leitura | `Docs/assets/RELATORIO_DESCOBERTA.md` e `Docs/assets/DIVERGENCIAS.md` (`D-13` a `D-20`, todas decididas por delegação) com evidências arquivo:linha e medições de triângulos. |
| **Fase 7.1** | **Guia §11.2 — Fase 1 (Fatia Vertical)** | `v3.0.0` | **Concluída** | Perfil Exportador + Fatia Vertical | Manifesto `exemplos/virtuhar3d_mvp.yaml`, `core/virtuhar3d/` (exportador metros/Y-up/WebP, geradores `placa-mae-lga1151`, `ram-ddr4-8gb`, `ram-ddr3-4gb`, validador `AC-01`..`AC-18`, fragmento Zod), CLI `virtuhar3d`, Meshopt + `gltf-validator` (`0 erros`, `0 avisos`) em `virtuhar3d/scripts/build-assets.mjs`, inspetor dev-only `/dev/assets` (`AC-22`) e evidências em `Docs/assets/fase1/`. |
| **Fase 8** | **Guia §11.3 — Fase 2 (Lotes A–D)** | `v3.2.0` | **Concluída** | Pacote MVP VIRTUHAR3D (15 peças + `pasta-gota`) | **Lote A:** `placa-mae-lga1151` completa (`1.188` tris + pontos V1 `ponto_sata1/2`, `ponto_m2`); **Lote B:** `cpu-lga1151-i3`, `cpu-am4-ryzen`, `cooler-lga1151` (`ventoinha`, D-04 `-4 mm`), `pasta-termica`, `pasta-gota` (`80` tris); **Lote C:** `fonte-500w` (`ventoinha`/`interruptor`), `cabo-atx-24p`, `cabo-eps-8p`, `cabo-video-hdmi`; **Lote D:** `bancada-esd`, `monitor-virtual` (`tela` D-07), `pulseira-esd`, `chave-fenda`. Total: `5.160` tris e `182,3 KiB` Meshopt+WebP (`Docs/assets/fase2/`). |
| **Fase 8.5** | **Guia §11.4 — Fase 3 (Fechamento MVP)** | `v3.3.0` | **Planejada** | Integração, `pecas.json` e Benchmark | Fragmento `pecas.json` validado via Zod, extensão de `validate:assets` (AC-19), benchmark GT 710 (AC-21) e atualização do Doc. 12. |
| **Fase 9** | **Guia §13 — Prévia V1** | `v3.5.0` | **Planejada** | Pacote V1 (Montagem no Gabinete) | Gabinete painel removível (`<= 25k`), SSD/HD (`<= 4k`), GPU (`<= 12k`), espaçadores/espelho/cabos SATA e F_PANEL, sincronizador Zod + thumbnails WebP. |
| **Fase 10** | **Evolução V4/V5** | `v4.0.0` | **Planejada** | Defeitos V5 + Foto do Lab -> Asset | Variantes com defeitos físicos (`capacitor_estufado`, `pino_torto`, `contato_oxidado`, `pasta_ressecada`), equipamentos de reparo e fluxo `Foto Real -> Depth/360° -> Asset VIRTUHAR3D`. |

---

## 4. Evidências Executáveis — Fase 7.1 (Fatia Vertical Concluída)

* **Assets publicados em `C:\DevProjetcs\virtuhar3d\public\modelos\`** (Meshopt `EXT_meshopt_compression` + `EXT_texture_webp`, `gltf-validator`: `0 erros, 0 avisos`):
  * `modelos/placa_mae/placa-mae-lga1151.glb`: `288 / 15.000` triângulos, `17,8 KiB`, `1024×1024 WebP`, `305,0 × 19,6 × 244,0 mm`, `9` nós `ponto_*`.
  * `modelos/ram/ram-ddr4-8gb.glb`: `96 / 2.000` triângulos, `8,0 KiB`, `512×512 WebP`, `7,5 × 31,25 × 133,35 mm`, entalhe JEDEC MO-309 (`64,60 mm` do Pino 1).
  * `modelos/ram/ram-ddr3-4gb.glb`: `156 / 2.000` triângulos, `8,8 KiB`, `512×512 WebP`, `4,0 × 31,25 × 133,35 mm`, PCB verde nua + 8 chips DRAM, entalhe JEDEC MO-269 (`54,68 mm` do Pino 1).
* **Portões verificados:** `mak3d` (`47/47` testes OK, `AC-01`..`AC-18` + `AC-20`), `virtuhar3d` (`assets:build`, `validate:assets`, `validate:content`, `CatalogoPecasSchema.parse`, `typecheck`, `vitest 41/41` incluindo `AC-22`, `vite build` com `AssetInspector` 100% fora do bundle de produção).
* **Relatórios:** `Docs/assets/fase1/relatorio-assets.md`, `Docs/assets/fase1/relatorio-assets.json` e `Docs/assets/fase1/pecas_fragmento.json`.

---

## 5. Evidências Executáveis — Fase 8 / Guia §11.3 (Pacote MVP Lotes A–D Concluído)

* **16 assets publicados em `C:\DevProjetcs\virtuhar3d\public\modelos\`** (todas as 15 peças de `content/data/pecas.json` + auxiliar `pasta-gota`, Meshopt `EXT_meshopt_compression` + `EXT_texture_webp`, `gltf-validator`: **0 erros, 0 avisos** em todos os 16 GLBs):
  * **Total combinado:** `5.160` triângulos (vs. limite `100.000` por cena) e `182,3 KiB` pós-Meshopt (vs. limite `30 MB` por missão).
  * **Lote A:** `placa-mae-lga1151` (`1.188` tris, `29,1 KiB`, `12` pontos incluindo V1 `ponto_sata1`, `ponto_sata2`, `ponto_m2`, poses *golden* preservadas).
  * **Lote B:** `cpu-lga1151-i3` (`56` tris), `cpu-am4-ryzen` (`28` tris), `cooler-lga1151` (`776` tris, `dissipador` + `ventoinha`, `ponto_soquete` a `-4 mm` D-04), `pasta-termica` (`228` tris), `pasta-gota` (`80` tris, D-09).
  * **Lote C:** `fonte-500w` (`320` tris, `ventoinha` + `interruptor` D-10), `cabo-atx-24p` (`708` tris), `cabo-eps-8p` (`304` tris), `cabo-video-hdmi` (`304` tris).
  * **Lote D:** `bancada-esd` (`132` tris, 2 materiais), `monitor-virtual` (`96` tris, nó `tela` + 2 materiais D-07), `pulseira-esd` (`516` tris), `chave-fenda` (`172` tris).
* **Portões verificados:** `mak3d` (`48/48` testes OK, `AC-01`..`AC-18` + `AC-20`), `virtuhar3d` (`assets:build`, `CatalogoPecasSchema.parse` 15 peças, `validate:assets` 17 GLBs / `5.172` tris, `validate:content`, `typecheck`, `eslint`, `vitest 42/42` e `vite build`).
* **Relatórios:** `Docs/assets/fase2/relatorio-assets.md`, `Docs/assets/fase2/relatorio-assets.json` e `Docs/assets/fase2/pecas_fragmento.json`.
