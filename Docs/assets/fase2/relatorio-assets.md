# Relatório de Validação de Assets — VIRTUHAR3D

- **Manifesto:** `exemplos\virtuhar3d_mvp.yaml`
- **Assets auditados:** `16` | **Aprovados:** `16` | **Reprovados:** `0`

| ID | Triângulos | Tamanho | Textura WebP | Materiais | Caixa (mm) | Pontos | Status |
| :--- | ---: | ---: | :---: | ---: | :---: | ---: | :---: |
| `placa-mae-lga1151` | 1,188 / 15,000 | 29.1 KiB | 1024×1024px | 1/1 | 305.0×44.0×244.0 | 12 | **APROVADO** |
| `ram-ddr4-8gb` | 96 / 2,000 | 8.0 KiB | 512×512px | 1/1 | 7.5×31.2×133.3 | 1 | **APROVADO** |
| `ram-ddr3-4gb` | 156 / 2,000 | 8.8 KiB | 512×512px | 1/1 | 4.0×31.2×133.3 | 1 | **APROVADO** |
| `cpu-lga1151-i3` | 56 / 1,000 | 25.4 KiB | 512×512px | 1/1 | 37.5×4.0×37.5 | 1 | **APROVADO** |
| `cpu-am4-ryzen` | 28 / 1,000 | 25.0 KiB | 512×512px | 1/1 | 40.0×4.5×40.0 | 1 | **APROVADO** |
| `cooler-lga1151` | 776 / 8,000 | 16.3 KiB | 512×512px | 1/1 | 99.5×65.0×123.0 | 2 | **APROVADO** |
| `pasta-termica` | 228 / 2,000 | 5.2 KiB | 256×256px | 1/1 | 22.0×100.0×16.0 | 1 | **APROVADO** |
| `pasta-gota` | 80 / 200 | 3.3 KiB | 256×256px | 1/1 | 4.0×1.8×4.0 | 0 | **APROVADO** |
| `fonte-500w` | 320 / 5,000 | 13.0 KiB | 512×512px | 1/1 | 150.9×86.0×148.0 | 5 | **APROVADO** |
| `cabo-atx-24p` | 708 / 3,000 | 9.0 KiB | 256×256px | 1/1 | 231.0×67.4×144.0 | 2 | **APROVADO** |
| `cabo-eps-8p` | 304 / 3,000 | 5.5 KiB | 256×256px | 1/1 | 367.7×78.8×191.0 | 2 | **APROVADO** |
| `cabo-video-hdmi` | 304 / 3,000 | 5.5 KiB | 256×256px | 1/1 | 258.0×200.1×282.0 | 2 | **APROVADO** |
| `bancada-esd` | 132 / 2,000 | 9.1 KiB | 512×512px | 2/2 | 1200.0×801.0×700.0 | 4 | **APROVADO** |
| `monitor-virtual` | 96 / 3,000 | 6.9 KiB | 512×512px | 2/2 | 560.0×420.0×180.0 | 1 | **APROVADO** |
| `pulseira-esd` | 516 / 2,000 | 7.7 KiB | 256×256px | 1/1 | 308.0×28.0×78.0 | 1 | **APROVADO** |
| `chave-fenda` | 172 / 2,000 | 4.6 KiB | 256×256px | 1/1 | 25.0×200.0×24.4 | 1 | **APROVADO** |

## Detalhamento por Critério de Aceite

### `placa-mae-lga1151` (`sha256: 8d97ee78c8ffa611...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=29848 B, real=29848 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 1188 triângulos (máx. 15000). |
| AC-06 | OK | 29.1 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (1024x1024px). Limite=1024px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='placa-mae-lga1151', pontos=['ponto_24pinos', 'ponto_cpu_fan', 'ponto_eps', 'ponto_f_panel_power', 'ponto_hdmi_placa', 'ponto_m2', 'ponto_pcie1', 'ponto_ram1', 'ponto_ram2', 'ponto_sata1', 'ponto_sata2', 'ponto_soquete'] (esperados=['ponto_24pinos', 'ponto_cpu_fan', 'ponto_eps', 'ponto_f_panel_power', 'ponto_hdmi_placa', 'ponto_m2', 'ponto_pcie1', 'ponto_ram1', 'ponto_ram2', 'ponto_sata1', 'ponto_sata2', 'ponto_soquete']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=305.00×44.00×244.00 mm (tol ±5%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 1188 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `ram-ddr4-8gb` (`sha256: 938de2ba181c177c...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=8204 B, real=8204 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 96 triângulos (máx. 2000). |
| AC-06 | OK | 8.0 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (512x512px). Limite=512px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='ram-ddr4-8gb', pontos=['ponto_ram'] (esperados=['ponto_ram']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=7.50×31.25×133.35 mm (tol ±2%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 96 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `ram-ddr3-4gb` (`sha256: a6e64262f5d43d0a...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=8960 B, real=8960 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 156 triângulos (máx. 2000). |
| AC-06 | OK | 8.8 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (512x512px). Limite=512px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='ram-ddr3-4gb', pontos=['ponto_ram'] (esperados=['ponto_ram']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=4.00×31.25×133.35 mm (tol ±2%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 156 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `cpu-lga1151-i3` (`sha256: 98378d5d1dcdc639...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=26052 B, real=26052 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 56 triângulos (máx. 1000). |
| AC-06 | OK | 25.4 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (512x512px). Limite=512px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='cpu-lga1151-i3', pontos=['ponto_soquete'] (esperados=['ponto_soquete']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=37.50×4.00×37.50 mm (tol ±3%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 56 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `cpu-am4-ryzen` (`sha256: 5ed6a9b96ce7db90...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=25636 B, real=25636 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 28 triângulos (máx. 1000). |
| AC-06 | OK | 25.0 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (512x512px). Limite=512px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='cpu-am4-ryzen', pontos=['ponto_soquete'] (esperados=['ponto_soquete']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=40.00×4.50×40.00 mm (tol ±3%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 28 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `cooler-lga1151` (`sha256: e6cd33a6fbfc4da3...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=16712 B, real=16712 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 776 triângulos (máx. 8000). |
| AC-06 | OK | 16.3 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (512x512px). Limite=512px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='cooler-lga1151', pontos=['ponto_cpu_fan', 'ponto_soquete'] (esperados=['ponto_cpu_fan', 'ponto_soquete']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=99.50×65.00×123.00 mm (tol ±8%). |
| AC-12 | OK | min.y = -0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 776 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `pasta-termica` (`sha256: 10380a8fc1696e99...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=5336 B, real=5336 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 228 triângulos (máx. 2000). |
| AC-06 | OK | 5.2 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (256x256px). Limite=256px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='pasta-termica', pontos=['ponto_soquete'] (esperados=['ponto_soquete']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=22.00×100.00×16.00 mm (tol ±5%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 228 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `pasta-gota` (`sha256: 545a993b54551794...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=3392 B, real=3392 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 80 triângulos (máx. 200). |
| AC-06 | OK | 3.3 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (256x256px). Limite=256px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='pasta-gota', pontos=[] (esperados=[]). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=4.00×1.80×4.00 mm (tol ±10%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 80 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=True, pecasJson completo=True. |

### `fonte-500w` (`sha256: ce017c81250f4424...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=13360 B, real=13360 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 320 triângulos (máx. 5000). |
| AC-06 | OK | 13.0 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (512x512px). Limite=512px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='fonte-500w', pontos=['ponto_fonte', 'ponto_saida_24pinos', 'ponto_saida_eps', 'ponto_saida_pcie', 'ponto_saida_sata'] (esperados=['ponto_fonte', 'ponto_saida_24pinos', 'ponto_saida_eps', 'ponto_saida_pcie', 'ponto_saida_sata']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=150.90×86.00×148.00 mm (tol ±5%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 320 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `cabo-atx-24p` (`sha256: c75b7d9ebacc2d21...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=9176 B, real=9176 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 708 triângulos (máx. 3000). |
| AC-06 | OK | 9.0 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (256x256px). Limite=256px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='cabo-atx-24p', pontos=['ponto_24pinos', 'ponto_saida_24pinos'] (esperados=['ponto_24pinos', 'ponto_saida_24pinos']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=231.00×67.37×144.00 mm (tol ±8%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 708 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `cabo-eps-8p` (`sha256: db7a29e347463209...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=5600 B, real=5600 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 304 triângulos (máx. 3000). |
| AC-06 | OK | 5.5 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (256x256px). Limite=256px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='cabo-eps-8p', pontos=['ponto_eps', 'ponto_saida_eps'] (esperados=['ponto_eps', 'ponto_saida_eps']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=367.75×78.75×191.00 mm (tol ±8%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 304 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `cabo-video-hdmi` (`sha256: d7af2bcb13c6566f...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=5596 B, real=5596 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 304 triângulos (máx. 3000). |
| AC-06 | OK | 5.5 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (256x256px). Limite=256px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='cabo-video-hdmi', pontos=['ponto_hdmi_monitor', 'ponto_hdmi_placa'] (esperados=['ponto_hdmi_monitor', 'ponto_hdmi_placa']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=258.00×200.09×282.00 mm (tol ±8%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 304 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `bancada-esd` (`sha256: 22e37141ce84b695...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=9268 B, real=9268 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 132 triângulos (máx. 2000). |
| AC-06 | OK | 9.1 KiB (máx. 1536 KiB). |
| AC-07 | OK | 2 textura(s) WebP (512x512px). Limite=512px. |
| AC-08 | OK | 2 material(is) (máx. 2). |
| AC-09 | OK | Raiz='bancada-esd', pontos=['ponto_aterramento', 'ponto_fonte', 'ponto_monitor', 'ponto_placa_mae'] (esperados=['ponto_aterramento', 'ponto_fonte', 'ponto_monitor', 'ponto_placa_mae']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=1200.00×801.00×700.00 mm (tol ±3%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 132 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `monitor-virtual` (`sha256: 62081f4bec72c535...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=7072 B, real=7072 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 96 triângulos (máx. 3000). |
| AC-06 | OK | 6.9 KiB (máx. 1536 KiB). |
| AC-07 | OK | 2 textura(s) WebP (512x512px). Limite=512px. |
| AC-08 | OK | 2 material(is) (máx. 2). |
| AC-09 | OK | Raiz='monitor-virtual', pontos=['ponto_hdmi_monitor'] (esperados=['ponto_hdmi_monitor']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=560.00×420.00×180.00 mm (tol ±4%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 96 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `pulseira-esd` (`sha256: 5fc2d34c9ed0dc10...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=7840 B, real=7840 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 516 triângulos (máx. 2000). |
| AC-06 | OK | 7.7 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (256x256px). Limite=256px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='pulseira-esd', pontos=['ponto_aterramento'] (esperados=['ponto_aterramento']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=308.02×28.00×78.04 mm (tol ±8%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 516 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

### `chave-fenda` (`sha256: f0c4dddb972aaeeb...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=4668 B, real=4668 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 172 triângulos (máx. 2000). |
| AC-06 | OK | 4.6 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (256x256px). Limite=256px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='chave-fenda', pontos=['ponto_f_panel_power'] (esperados=['ponto_f_panel_power']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=25.00×200.00×24.37 mm (tol ±5%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 172 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, auxiliar=False, pecasJson completo=True. |

