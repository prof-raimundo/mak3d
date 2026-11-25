# Relatório de Validação de Assets — VIRTUHAR3D

- **Manifesto:** `exemplos\virtuhar3d_mvp.yaml`
- **Assets auditados:** `3` | **Aprovados:** `3` | **Reprovados:** `0`

| ID | Triângulos | Tamanho | Textura WebP | Materiais | Caixa (mm) | Pontos | Status |
| :--- | ---: | ---: | :---: | ---: | :---: | ---: | :---: |
| `placa-mae-lga1151` | 288 / 15,000 | 17.8 KiB | 1024×1024px | 1/1 | 305.0×19.6×244.0 | 9 | **APROVADO** |
| `ram-ddr4-8gb` | 96 / 2,000 | 8.0 KiB | 512×512px | 1/1 | 7.5×31.2×133.3 | 1 | **APROVADO** |
| `ram-ddr3-4gb` | 156 / 2,000 | 8.8 KiB | 512×512px | 1/1 | 4.0×31.2×133.3 | 1 | **APROVADO** |

## Detalhamento por Critério de Aceite

### `placa-mae-lga1151` (`sha256: 3335277eec83f63e...`)

| Critério | Resultado | Detalhe |
| :---: | :---: | :--- |
| AC-01 | OK | GLB v2, tamanho declarado=18204 B, real=18204 B. |
| AC-04 | OK | extensionsUsed=['EXT_meshopt_compression', 'EXT_texture_webp'], meshopt_exigido=True, extras=[]. |
| AC-05 | OK | 288 triângulos (máx. 15000). |
| AC-06 | OK | 17.8 KiB (máx. 1536 KiB). |
| AC-07 | OK | 1 textura(s) WebP (1024x1024px). Limite=1024px. |
| AC-08 | OK | 1 material(is) (máx. 1). |
| AC-09 | OK | Raiz='placa-mae-lga1151', pontos=['ponto_24pinos', 'ponto_cpu_fan', 'ponto_eps', 'ponto_f_panel_power', 'ponto_hdmi_placa', 'ponto_pcie1', 'ponto_ram1', 'ponto_ram2', 'ponto_soquete'] (esperados=['ponto_24pinos', 'ponto_cpu_fan', 'ponto_eps', 'ponto_f_panel_power', 'ponto_hdmi_placa', 'ponto_pcie1', 'ponto_ram1', 'ponto_ram2', 'ponto_soquete']). |
| AC-10 | OK | Todos os pontos dentro de <= 0,5 mm e <= 1°. |
| AC-11 | OK | Caixa=305.00×19.60×244.00 mm (tol ±5%). |
| AC-12 | OK | min.y = 0.000 mm (>= -1,0 mm). |
| AC-13 | OK | Escala (1,1,1) e transformações finitas em todos os nós. |
| AC-14 | OK | Malha Meshopt com 288 triângulos e bounds finitos. |
| AC-15 | OK | Nenhuma marca registrada encontrada. |
| AC-16 | OK | Todos os nós animáveis presentes. |
| AC-17 | OK | Licença=CC0, pecasJson completo=True. |

### `ram-ddr4-8gb` (`sha256: 7e465db439fd4e46...`)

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
| AC-17 | OK | Licença=CC0, pecasJson completo=True. |

### `ram-ddr3-4gb` (`sha256: f00e97a8b9f8600c...`)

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
| AC-17 | OK | Licença=CC0, pecasJson completo=True. |

