# Guia de Produção de Assets 3D — VIRTUHAR3D (via mak3d Studio)

| Campo | Valor |
| --- | --- |
| **Versão do documento** | 1.0 |
| **Data** | 25/11/2026 |
| **Projeto consumidor** | VIRTUHAR3D (monorepo `/web`, `/server`, `/rules`, `/content`, `/docs`, `/infra`) |
| **Projeto produtor** | mak3d Studio (`v2.5.0`, Python, `C:\DevProjetcs\mak3d`) |
| **Base normativa** | `especificacao-completa.md`, Documentos 7 (regras), 11 (modelo de dados), 12 (guia de assets) e 14 (testes) |
| **Público** | Desenvolvedor e agente de IA da IDE, que podem ler o código dos dois projetos |
| **Escopo desta versão** | Assets do **MVP**, incluindo as **variantes de incompatibilidade** (seção 6). V1 em prévia (seção 13) |

---

## 0. Como usar este documento

1. Este documento é o **contrato** entre o que o VIRTUHAR3D precisa e o que o mak3d deve produzir. Quando houver conflito entre este texto e o código, **pare e registre a divergência** (seção 11.5). Não resolva em silêncio.
2. Nenhum item é considerado **concluído** sem que o critério de aceite executável correspondente (seção 9) passe, com a saída do comando anexada ao relatório.
3. Os valores marcados como **referência** (dimensões típicas, posições) podem ser ajustados com justificativa. Os valores marcados como **normativos** (nomes, unidades, eixos, limites, presença de pontos de encaixe) não podem.
4. Siga a ordem da seção 11: **descoberta, fatia vertical, lotes**. Não gere os 17 assets de uma vez.

---

## 1. Objetivo e escopo

### 1.1 Objetivo

Produzir, a partir do mak3d, o **kit de modelos GLB do MVP do VIRTUHAR3D**, prontos para uso pelo motor de regras (`/rules`) e pela bancada 3D (`/web`), sem retrabalho manual e sem dependência de modelos de terceiros.

### 1.2 Por que gerar proceduralmente em vez de baixar modelos

| Risco da especificação (Doc. 12, seção 5) | Como a geração procedural resolve |
| --- | --- |
| Licença incerta (GrabCAD, Sketchfab) | Obra própria, declarada **CC0** com autoria do projeto |
| Logotipos e marcas nas texturas | Texturas geradas por código, só com serigrafia genérica |
| Escala e origem inconsistentes | Dimensões vêm do manifesto, em metros |
| Pontos de encaixe sem precisão | Gerados junto com a geometria, nos nomes exatos de `pecas.json` |
| Topologia pesada | Orçamento de triângulos é parâmetro do gerador |
| Reprodutibilidade | Mesmo manifesto, mesmo GLB (verificável por hash) |

Modelos de IA imagem-para-3D **não** são adequados aqui: não garantem escala real, encaixes nem controle de triângulos.

### 1.3 Dentro do escopo

- Gerador de assets no mak3d, dirigido por manifesto YAML.
- Pós-processamento (WebP, Meshopt) e validação automática.
- Fragmento de `pecas.json` gerado a partir do manifesto (campos técnicos; textos pedagógicos ficam com o professor).
- Visualizador de inspeção de assets (seção 10), caso o `/web` ainda não tenha um.

### 1.4 Fora do escopo

- Assets da V1 em diante (gabinete, GPU, armazenamento, parafusos, cabos SATA e do painel frontal): apenas previstos na seção 13.
- Animações complexas (apenas rotação de nós pivotados pelo motor, seção 4.6).
- Física, simulação de cabos flexíveis, deformação.
- Alterar o motor de regras, o servidor ou o banco de dados.
- Novas funcionalidades de plataforma no mak3d (plugins, API, novos endpoints), exceto o necessário para este guia.

---

## 2. Princípios

1. **Evidência executável.** "Pronto" significa que os testes passam, não que o agente declarou.
2. **Fatia vertical antes de escala.** Um asset de ponta a ponta, carregado no VIRTUHAR3D, antes dos demais.
3. **Fonte única de verdade.** O manifesto YAML descreve cada asset. Gerador, validador e fragmento de `pecas.json` leem dele.
4. **Não reescrever o que existe.** O mak3d já tem catálogo paramétrico (RAM DDR4, placa-mãe ATX, fonte ATX, cooler), `MountPoint`, exportador e validador. Reaproveitar e estender.
5. **Distinguir por forma, não só por cor** (Doc. 12, seção 7). Variantes incompatíveis devem ser visualmente distintas na geometria.
6. **Compatibilidade retroativa.** Os testes existentes do mak3d (31+) continuam passando.

---

## 3. Registro de divergências e decisões

A leitura da especificação revelou pontos ambíguos ou inconsistentes. Cada um tem uma **decisão padrão adotada neste guia**. Se o responsável pelo projeto discordar, altere aqui antes de iniciar a execução.

| ID | Divergência / lacuna | Decisão padrão adotada |
| --- | --- | --- |
| **D-01** | Doc. 12 diz que os nomes dos empties devem ser **idênticos** aos de `pontosDeEncaixe`, mas o exemplo do Doc. 11 lista `"soquete"` (sem prefixo), e o Doc. 12 exige empties com prefixo `ponto_`. | Nó no GLB: `ponto_<id>`. `pecas.json`: `<id>` sem prefixo. O validador mapeia `ponto_` + id. **Corrigir a redação do Doc. 12** para refletir isso. |
| **D-02** | Pente de memória é um modelo único reaproveitado em 4 slots (`ponto_ram1`, `ponto_ram2`...), mas a peça só pode ter um ponto de contato. | Placa-mãe: `ponto_ram1..4`. Peça RAM: um único `ponto_ram`. O motor casa `ponto_<base>` da peça com `ponto_<base><n>` da placa. **Confirmar com `/rules`.** |
| **D-03** | Cabos de energia são rígidos (GLB estático), mas conectam dois pontos a distâncias variáveis. | Cabo rígido de comprimento fixo, com **duas extremidades**, cada uma com um ponto. A bancada do MVP tem posições fixas para fonte e placa-mãe, compatíveis com o comprimento. Alternativa (a avaliar no M1): GLB só com as "cabeças" dos conectores e o corpo do cabo desenhado em tempo de execução. |
| **D-04** | Cooler e CPU compartilham o mesmo local (`soquete`) no exemplo de passo do Doc. 11, mas ficam em alturas diferentes. | A placa-mãe tem `ponto_soquete` (plano de assentamento da CPU). A CPU instalada tem altura padronizada `CPU_ALTURA_INSTALADA = 0,004 m`. O `ponto_soquete` do cooler fica **0,004 m abaixo** da base do cooler. Constante única, definida no manifesto. |
| **D-05** | O Doc. 12 lista **uma peça por tipo**, mas as regras RN-01, RN-02, RN-04, RN-05 e RN-06 exigem peças incompatíveis para o aluno errar. | O MVP inclui **variantes de incompatibilidade** (seção 6). Total: 17 arquivos GLB + 1 auxiliar. |
| **D-06** | "Cabos de energia (24 pinos e EPS)" têm 3.000 triângulos no total (Doc. 12). | Dois arquivos, `cabo-24pinos` (até 2.000) e `cabo-eps` (até 1.000). |
| **D-07** | "Um material por peça", mas o monitor precisa trocar o conteúdo da tela (POST/BIOS). | Monitor: **2 materiais** (`monitor_corpo`, `monitor_tela`). `monitor_tela` com UV 0–1 cobrindo toda a área útil, para troca de textura em tempo de execução. Demais peças: 1 material (máx. 3 com justificativa). |
| **D-08** | "Cabo de vídeo" sem tipo. | **HDMI**, com saída `HDMI` na placa-mãe e entrada `HDMI` no monitor. |
| **D-09** | A etapa "pasta térmica (gota central)" não tem asset. | Asset auxiliar `pasta-gota` (até 200 triângulos), instanciado pelo motor na CPU. |
| **D-10** | A etapa 7 exige "fonte com a chave desligada", mas não há objeto interativo. | A fonte tem o nó `interruptor` com pivô de rotação (seção 4.6). |
| **D-11** | Os consumos de `consumoW` e as potências das fontes não estão definidos. | Valores propostos na seção 6, **a validar com o professor** (RN-05 usa margem de 20%). |
| **D-12** | Limite de 100 mil triângulos por cena vs. soma das variantes. | O validador de **missão** soma `pecasDisponiveis` + `estadoInicial` (seção 7.3). Missões da V1 não devem listar todas as variantes de uma vez. |

---

## 4. Contrato técnico do asset (normativo)

### 4.1 Formato

| Item | Regra |
| --- | --- |
| Arquivo | glTF 2.0 binário (`.glb`), arquivo único |
| Compressão de geometria | `EXT_meshopt_compression` (sem Draco) |
| Texturas | WebP (`EXT_texture_webp`), no máximo 1024×1024 px; peças pequenas 512×512 ou menos |
| Tamanho | Até 1,5 MB por peça; até 30 MB por missão |
| Triângulos | Limite por asset na seção 6 |
| Animações | Nenhuma no arquivo |
| Câmeras e luzes | Nenhuma no arquivo |
| Cenas | Uma cena, um nó raiz com o `id` da peça |

> **Atenção ao carregador.** O arquivo exigirá `EXT_meshopt_compression` e `EXT_texture_webp`. Confirmar no `/web` que o carregador (three.js `GLTFLoader` / `useGLTF` do drei) tem o decodificador Meshopt habilitado. O inspetor (seção 10) deve falhar de forma explícita se não tiver.

### 4.2 Unidades, eixos e origem

| Item | Regra |
| --- | --- |
| Unidade | **Metros**, escala real (placa-mãe ATX = 0,305 × 0,244 m) |
| Eixos | Y para cima; a **frente** da peça aponta para **+Z**; sistema destro (padrão glTF) |
| Origem da peça | No **centro do ponto de contato principal** (por exemplo, centro da face inferior de uma peça apoiada, ou centro dos contatos dourados da RAM) |
| Escala dos nós | Todos os nós com escala `(1, 1, 1)`; geometria "assada" em metros |
| Pivô de nós animáveis | No centro de rotação (seção 4.6) |

> **Conversão mak3d:** o mak3d trabalha em cm/mm (exportação STL em mm, pós-processamento em cm). A conversão para **metros** deve ocorrer **uma vez**, na camada de exportação do perfil VIRTUHAR3D, e não espalhada pelo código das peças.

### 4.3 Materiais e texturas

- Preferência: **1 material por peça**, com `baseColorTexture` (atlas) e, quando necessário, `metallicRoughnessTexture` empacotada. Máximo de 3 materiais, com justificativa no manifesto.
- Sem transparência complexa. Exceção prevista: vidro do V1 (fora do escopo).
- Nomes: `tipo_material`, por exemplo `placa_mae_pcb`, `ram_dissipador`.
- Texturas geradas por código (Pillow/NumPy): trilhas do PCB, serigrafia genérica, etiqueta da fonte. **Texto permitido**: genérico (`PWR_SW`, `DDR4`, `500W`, `CPU_FAN`). **Proibido**: logotipos, nomes de fabricantes, nomes de produtos registrados.
- Iluminação "assada" (AO/sombra de contato) é **desejável**, não bloqueante na primeira entrega. Primeiro entregar limpo e correto; refinar depois.

### 4.4 Nomenclatura

| Item | Regra | Exemplo |
| --- | --- | --- |
| Arquivo | `tipo-identificador.glb`, minúsculas, hífen, sem acentos | `cpu-a.glb`, `ram-b.glb` |
| Pasta | uma por tipo | `modelos/cpu/`, `modelos/ram/` |
| Identificador | igual ao `id` em `pecas.json` | `cooler-b` |
| Nós internos | minúsculas, sem espaços, `_` como separador | `ventoinha`, `dissipador`, `interruptor` |
| Materiais | `tipo_material` | `fonte_corpo` |
| Empties | `ponto_<id>` | `ponto_soquete`, `ponto_ram1` |

### 4.5 Reprodutibilidade

O mesmo manifesto e a mesma versão do gerador devem produzir o mesmo GLB (mesmo hash após pós-processamento). Se houver aleatoriedade, usar semente fixa registrada no manifesto.

### 4.6 Nós animáveis

O motor pode girar nós nomeados. O gerador deve criar esses nós **com o pivô no centro de rotação** e eixo de giro documentado:

| Nó | Peça | Eixo de giro | Uso |
| --- | --- | --- | --- |
| `ventoinha` | cooler-a, cooler-b, fonte-a, fonte-b | Y local do nó | Girar quando o sistema liga |
| `interruptor` | fonte-a, fonte-b | X local do nó | Posições ligado/desligado (RN do Doc. 7, etapa 7) |

---

## 5. Pontos de encaixe

### 5.1 Convenção do ponto (normativa)

Cada ponto é um **nó vazio** (sem geometria) com o seguinte referencial local:

| Eixo | Significado |
| --- | --- |
| **+Y** | Direção em que a peça **sai** do encaixe (como pedido no Doc. 12) |
| **+Z** | Direção da **referência de orientação** (pino 1, triângulo dourado, chanfro, lado do entalhe) |
| **+X** | Completa o sistema destro |

**Regra de acoplamento:** quando uma peça está encaixada, o referencial do ponto da peça **coincide** com o referencial do ponto correspondente na placa/fonte (posição, +Y e +Z). Os dois lados apontam para fora do encaixe, então os eixos ficam iguais, não opostos.

**Regra de nomes:** o nome do ponto na peça é igual ao nome do ponto onde ela encaixa. Exceção: soquetes numerados (D-02).

### 5.2 Mapeamento `MountPoint` (mak3d) para empties glTF

> **Tarefa de descoberta.** O README do mak3d informa que existe `core/mount_points.py` com encaixe hierárquico. Este guia **não assume** o formato interno. O agente deve documentar, na fase 0, como o `MountPoint` é representado hoje (posição, orientação, nome, hierarquia) e se o exportador atual o inclui no GLB.

O resultado esperado, qualquer que seja a implementação:

| `MountPoint` (mak3d) | Empty no GLB |
| --- | --- |
| Nome | `ponto_<id>` |
| Posição (cm) | Translação em **metros** |
| Orientação | Rotação (quaternion) conforme 5.1 |
| Pai | Nó raiz da peça (todos os pontos são filhos diretos do raiz, em hierarquia plana) |

### 5.3 Preservação dos empties na otimização

`@gltf-transform` pode remover **nós vazios** (por exemplo, no passo `prune`, que descarta folhas sem conteúdo por padrão) e **achatar** hierarquias (`flatten`). Isso apagaria os pontos de encaixe.

- Não usar um comando de otimização "tudo em um" sem verificar a configuração.
- Montar o pipeline com passos explícitos e **manter folhas** (por exemplo, opção `keepLeaves` do `prune`), ou marcar os pontos com `extras` e reinseri-los.
- O critério **AC-09** (seção 9) falha se algum `ponto_*` previsto no manifesto não sobreviver ao pós-processamento.

---

## 6. Catálogo do MVP (fichas dos assets)

**Legenda.** *Normativo* = não alterar sem registrar divergência. *Referência* = valor típico, ajustável com justificativa. As dimensões são `X × Y × Z` (eixos do próprio asset, na pose de uso, ver 4.2) em metros. Y inclui todos os elementos visíveis.

### 6.0 Visão geral

| # | id | Tipo | Papel pedagógico | Tris (máx.) |
| --- | --- | --- | --- | ---: |
| 1 | `bancada` | cena | Bancada com tapete antiestático | 2.000 |
| 2 | `monitor` | cena | Monitor virtual (tela do POST) | 3.000 |
| 3 | `placa-mae-a` | placa_mae | LGA1151, DDR4, ATX | 15.000 |
| 4 | `cpu-a` | cpu | LGA1151 (compatível) | 1.000 |
| 5 | `cpu-b` | cpu | AM4 (**incompatível**, RN-01) | 1.000 |
| 6 | `cooler-a` | cooler | Padrão, LGA1151 (compatível) | 8.000 |
| 7 | `cooler-b` | cooler | Torre, AM4 (**incompatível**, RN-04) | 8.000 |
| 8 | `ram-a` | ram | DDR4 (compatível) | 2.000 |
| 9 | `ram-b` | ram | DDR3 (**incompatível**, RN-02) | 2.000 |
| 10 | `fonte-a` | fonte | ATX 500 W completa | 5.000 |
| 11 | `fonte-b` | fonte | Compacta 120 W, sem EPS (**RN-05/RN-06**) | 5.000 |
| 12 | `cabo-24pinos` | cabo | Energia da placa-mãe | 2.000 |
| 13 | `cabo-eps` | cabo | Energia da CPU (4+4) | 1.000 |
| 14 | `cabo-video` | cabo | HDMI placa-mãe → monitor | 1.000 |
| 15 | `pulseira` | ferramenta | Pulseira antiestática (RN-11) | 2.000 |
| 16 | `chave-fenda` | ferramenta | Jump nos pinos de Power | 2.000 |
| 17 | `seringa-pasta` | ferramenta | Pasta térmica | 1.000 |
| aux | `pasta-gota` | auxiliar | Gota instanciada pelo motor na CPU (D-09) | 200 |

**Cenários de erro cobertos pelas variantes:**

| Regra | Como o aluno erra |
| --- | --- |
| RN-01 | Tenta encaixar `cpu-b` (AM4) na placa-mãe LGA1151 |
| RN-02 | Tenta encaixar `ram-b` (DDR3) em placa DDR4 |
| RN-04 | Tenta instalar `cooler-b` (só AM4) sobre soquete LGA1151 |
| RN-05 | Liga com `fonte-b` (120 W) e peças que somam acima da margem |
| RN-06 | Tenta ligar o EPS com `fonte-b`, que não tem saída EPS |
| RN-09 | Tenta o `cabo-eps` em `ponto_24pinos` (conectores de formato diferente) |

### 6.1 Distinção visual obrigatória entre variantes (acessibilidade)

| Par | Diferença por **forma** (obrigatória) | Diferença por cor (complementar) |
| --- | --- | --- |
| `cpu-a` / `cpu-b` | `cpu-a`: contatos planos (LGA) na face inferior. `cpu-b`: **pinos** na face inferior (textura de grade de pinos), canto chanfrado, tampa com cantos cortados | Marcação diferente na tampa |
| `cooler-a` / `cooler-b` | `cooler-a`: baixo, ventoinha em cima do dissipador. `cooler-b`: **torre** alta com ventoinha lateral | Paleta diferente |
| `ram-a` / `ram-b` | `ram-a`: com **dissipador** (heat spreader). `ram-b`: PCB nua com chips visíveis. **Posição do entalhe diferente** | Cor do PCB e do dissipador |
| `fonte-a` / `fonte-b` | `fonte-a`: caixa ATX com grade grande e vários cabos/saídas. `fonte-b`: caixa compacta menor, **menos saídas** | Cor do corpo |

> **Entalhe da RAM:** a posição do entalhe (key) de DDR3 e de DDR4 é diferente e faz parte da lição. O agente deve conferir as medidas em datasheet JEDEC ou em pente real e **registrar as medidas usadas** no manifesto. Não inventar.

### 6.2 `bancada`

| Campo | Valor |
| --- | --- |
| Tris máx. | 2.000 |
| Dimensões (referência) | Tampo 1,40 × 0,03 × 0,70; altura até o chão 0,76 m; tapete 0,90 × 0,004 × 0,50 |
| Origem (normativa) | Centro da **face superior do tapete** (Y = 0 é a superfície de trabalho) |
| Materiais | `bancada_madeira`, `bancada_tapete` (justificado: 2) |

| Ponto | Papel | +Y | +Z |
| --- | --- | --- | --- |
| `ponto_aterramento` | Botão de aterramento do tapete, onde a pulseira é presa (RN-11) | Para fora do botão | Para a borda do tapete |
| `ponto_placa_mae` | Marcador de posicionamento da placa-mãe (cena) | Para cima | Lado do painel de E/S |
| `ponto_fonte` | Marcador de posicionamento da fonte | Para cima | Face dos cabos |
| `ponto_monitor` | Marcador de posicionamento do monitor | Para cima | Frente do monitor |

*Os três marcadores de posição existem para viabilizar D-03 (layout fixo). Pertencem ao manifesto da cena, não ao `pecas.json`.*

### 6.3 `monitor`

| Campo | Valor |
| --- | --- |
| Tris máx. | 3.000 |
| Dimensões (referência) | 0,56 × 0,42 × 0,18 (24", 16:9); área útil da tela 0,531 × 0,299 |
| Origem | Centro da face inferior da base |
| Materiais (D-07) | `monitor_corpo`, `monitor_tela` (UV 0–1 cobrindo toda a área útil; proporção 16:9) |
| Nó especial | `tela` (malha da tela, para troca de textura pelo motor) |

| Ponto | Papel | +Y | +Z |
| --- | --- | --- | --- |
| `ponto_entrada_video` | Entrada HDMI na traseira | Para fora da porta (para trás) | Lado do chanfro do conector |

`textoAlternativo` (proposta): *Monitor widescreen sobre base, com a tela voltada para o aluno.*

### 6.4 `placa-mae-a` (ATX, LGA1151, DDR4)

| Campo | Valor |
| --- | --- |
| Tris máx. | 15.000 |
| Dimensões (normativas no PCB) | PCB 0,305 × 0,0016 × 0,244; altura total até ~0,045 m (região do painel de E/S) |
| Origem | Centro da face inferior do PCB |
| Material | 1 (`placa_mae_pcb`), atlas com PCB, serigrafia, dourado, prata, preto |
| `consumoW` (D-11) | 35 |
| `sensivelESD` | `true` |

**Elementos visuais obrigatórios** (valores de referência; presença é normativa):

- Soquete LGA com alavanca e placa de carga. **Furos de fixação do cooler em quadrado de 0,075 m** centrados no soquete.
- 4 slots DIMM (≈ 0,135 m de comprimento), com trava, cores distintas para o par recomendado de dual-channel.
- 1 slot PCIe x16 e 2 slots PCIe x1.
- 2 conectores SATA, 1 slot M.2.
- Conector de 24 pinos (2×12, com trava), conector EPS 2×4 e header `CPU_FAN` (4 pinos), todos com serigrafia genérica.
- Header do painel frontal 2×5 (9 vias) com serigrafia `PWR_SW` nos dois pinos de Power. O espaçamento entre pinos é 2,54 mm.
- Painel de E/S com porta HDMI, USB e áudio (formas simplificadas), dissipadores de VRM e do chipset, bateria de botão.

**Pontos de encaixe:**

| Ponto | Papel | +Y | +Z (orientação) | Fase |
| --- | --- | --- | --- | --- |
| `ponto_soquete` | Plano de assentamento da CPU | Para cima | Canto do **triângulo dourado** (pino 1) | MVP |
| `ponto_ram1`, `ponto_ram2` | Par recomendado de dual-channel | Para cima | Extremidade do pino 1 | MVP |
| `ponto_ram3`, `ponto_ram4` | Outro par | Para cima | Extremidade do pino 1 | MVP |
| `ponto_24pinos` | Conector de energia da placa | Para cima | Lado da trava | MVP |
| `ponto_eps` | Conector de energia da CPU | Para cima | Lado da trava | MVP |
| `ponto_cpu_fan` | Header da ventoinha do cooler | Para cima | Lado da trava | MVP |
| `ponto_pwr_sw_1`, `ponto_pwr_sw_2` | Pinos de Power (jump) | Para cima | Lado do pino 1 do header | MVP |
| `ponto_video` | Porta HDMI | Para fora da porta | Lado do chanfro | MVP |
| `ponto_pcie1` | Slot PCIe x16 | Para cima | Lado da trava | Reservado V1 |
| `ponto_sata1`, `ponto_sata2` | Conectores SATA | Para fora do conector | Lado da chave em L | Reservado V1 |
| `ponto_m2` | Slot M.2 | Para cima (inclinado conforme o padrão) | Lado da chave | Reservado V1 |
| `ponto_painel_frontal` | Header 2×5 completo | Para cima | Pino 1 | Reservado V1 |

*Os pontos "Reservado V1" devem existir no modelo agora, para não regenerar a placa depois.*

**Atributos para `pecas.json` (Doc. 11):**

```json
"atributos": {
  "soquete": "LGA1151",
  "formato": "ATX",
  "tipoRam": "DDR4",
  "slotsRam": 4,
  "slotsPcie": 3,
  "interfacesArmazenamento": ["SATA", "M.2"],
  "saidaVideo": ["HDMI"],
  "conectoresEnergia": ["24 pinos", "EPS 8"]
}
```

`textoAlternativo` (proposta): *Placa-mãe retangular verde com soquete central, quatro slots de memória à direita, conectores de energia e pinos do painel frontal no canto inferior.*

### 6.5 CPUs

#### `cpu-a` (LGA1151, compatível)

| Campo | Valor |
| --- | --- |
| Tris máx. | 1.000 |
| Dimensões (referência) | 0,0375 × 0,0033 × 0,0375 (**altura efetiva instalada padronizada: 0,004 m**, D-04) |
| Origem | Centro da face inferior (contatos) |
| `consumoW` | 65 |
| Detalhes obrigatórios | **Triângulo dourado** em um canto (topo e base), dois entalhes laterais, contatos dourados na face inferior |

| Ponto | +Y | +Z |
| --- | --- | --- |
| `ponto_soquete` | Para cima (saída do soquete) | Canto do triângulo dourado |

`atributos`: `{ "soquete": "LGA1151" }`.
`textoAlternativo`: *Processador quadrado com contatos dourados na face inferior e um triângulo dourado em um dos cantos.*

#### `cpu-b` (AM4, incompatível)

Mesma estrutura de `cpu-a`, com: dimensões 0,040 × 0,0045 × 0,040; **pinos** na face inferior representados por **textura** (não por geometria, para respeitar 1.000 triângulos); canto chanfrado; `atributos`: `{ "soquete": "AM4" }`; `consumoW`: 65.

### 6.6 Coolers

#### `cooler-a` (padrão, LGA1151)

| Campo | Valor |
| --- | --- |
| Tris máx. | 8.000 |
| Dimensões (referência) | 0,095 × 0,065 × 0,095 |
| Origem | Centro da base de contato (placa de cobre) |
| `consumoW` | 3 |
| Nós | `dissipador`, `ventoinha` (pivô no centro, giro em Y) |
| `atributos` | `{ "soquetesCompativeis": ["LGA1151"], "alturaMm": 65, "potenciaTermicaW": 65 }` |

| Ponto | Papel | +Y | +Z |
| --- | --- | --- | --- |
| `ponto_soquete` | Assenta sobre a CPU. **Posicionado 0,004 m abaixo da base** (D-04) | Para cima | Alinhado ao +Z do soquete |
| `ponto_cpu_fan` | Plugue do cabo da ventoinha (cabo curto e rígido) | Para fora do plugue | Lado da trava |

#### `cooler-b` (torre, AM4)

Mesma estrutura, com: dimensões 0,140 × 0,155 × 0,095; torre com aletas e ventoinha lateral; `atributos`: `{ "soquetesCompativeis": ["AM4"], "alturaMm": 155, "potenciaTermicaW": 150 }`; `consumoW`: 3. A altura de 155 mm será usada na V1 (RN-04, folga no gabinete).

### 6.7 Memórias

#### `ram-a` (DDR4, compatível)

| Campo | Valor |
| --- | --- |
| Tris máx. | 2.000 |
| Dimensões (referência) | 0,0075 × 0,0312 × 0,13335 (X × Y × Z: espessura, altura, **comprimento ao longo de Z**, na direção do pino 1; comprimento e altura padronizados) |
| Origem | Centro da borda inferior dos contatos dourados |
| `consumoW` | 3 |
| Detalhes obrigatórios | **Dissipador** (heat spreader), 288 contatos (por textura), entalhe na posição DDR4, bordas laterais para as travas |

| Ponto | +Y | +Z |
| --- | --- | --- |
| `ponto_ram` (D-02) | Para cima (para fora do slot) | Extremidade do pino 1 |

`atributos`: `{ "tipo": "DDR4", "capacidadeGB": 8 }`. `sensivelESD`: `true`.
`textoAlternativo`: *Pente de memória estreito com dissipador, contatos dourados na borda inferior e um entalhe deslocado do centro.*

#### `ram-b` (DDR3, incompatível)

Mesma estrutura de `ram-a`, com: **sem dissipador** (PCB nua, 8 chips pretos visíveis); 240 contatos (por textura); entalhe na posição DDR3; `atributos`: `{ "tipo": "DDR3", "capacidadeGB": 4 }`.

### 6.8 Fontes

#### `fonte-a` (ATX, 500 W)

| Campo | Valor |
| --- | --- |
| Tris máx. | 5.000 |
| Dimensões (referência) | 0,150 × 0,086 × 0,140 (formato ATX) |
| Origem | Centro da face inferior |
| Nós | `ventoinha` (pivô, giro em Y), `interruptor` (pivô, giro em X; D-10) |
| Etiqueta | Textura genérica: `500W`, selo genérico, sem marca |

| Ponto | Papel | +Y | +Z |
| --- | --- | --- | --- |
| `ponto_saida_24pinos` | Saída modular de 24 pinos | Para fora da face de cabos | Lado da trava |
| `ponto_saida_eps` | Saída EPS | Para fora da face de cabos | Lado da trava |
| `ponto_saida_pcie` | Saída PCIe 6+2 | Para fora da face de cabos | Lado da trava |
| `ponto_saida_sata` | Saída SATA | Para fora da face de cabos | Lado da chave em L |

*As saídas PCIe e SATA já existem no modelo (reservadas para a V1).*

`atributos`: `{ "potenciaW": 500, "conectores": ["24 pinos", "EPS 4+4", "PCIe 6+2", "SATA"] }`. `consumoW`: 0.

#### `fonte-b` (compacta, 120 W, sem EPS)

Mesma estrutura, mas: formato compacto (0,125 × 0,0635 × 0,100); **sem** `ponto_saida_eps` e sem `ponto_saida_pcie` (as saídas ausentes devem ser **visíveis** na face de cabos); `atributos`: `{ "potenciaW": 120, "conectores": ["24 pinos", "SATA"] }`.

> **Aritmética de RN-05 com os valores propostos (D-11):** placa 35 + CPU 65 + 2 × RAM 3 + cooler 3 = 109 W. Com margem de 20%: **130,8 W**. `fonte-a` (500 W) aprova. `fonte-b` (120 W) reprova. **Confirmar valores com o professor.**

### 6.9 Cabos

Todos os cabos são **rígidos, de comprimento fixo** (D-03), com curva suave e duas extremidades. A origem fica no centro do conector do lado da **placa-mãe** (ou monitor).

| id | Tris máx. | Comprimento (ref.) | Ponto na extremidade da placa/monitor | Ponto na extremidade da fonte |
| --- | ---: | --- | --- | --- |
| `cabo-24pinos` | 2.000 | ≈ 0,30 m | `ponto_24pinos` | `ponto_saida_24pinos` |
| `cabo-eps` | 1.000 | ≈ 0,45 m | `ponto_eps` | `ponto_saida_eps` |
| `cabo-video` | 1.000 | ≈ 0,40 m | `ponto_video` | `ponto_entrada_video` (no monitor) |

- **Forma do conector diferente por tipo** (RN-09): o conector de 24 pinos é largo (2×12), o EPS é menor (4+4, dividido) e o HDMI tem formato trapezoidal. Diferença de **geometria**, não só de cor.
- Orientação: em cada extremidade, +Y é a direção em que o conector **sai** do encaixe e +Z aponta para a trava/chanfro (chave de orientação).
- `atributos` de cabo **não estão definidos no Doc. 11**. Proposta: `{ "conector": "24 pinos", "comprimentoM": 0.30 }`. Confirmar com `/rules`.
- `consumoW`: 0.

### 6.10 Ferramentas

#### `pulseira`

| Campo | Valor |
| --- | --- |
| Tris máx. | 2.000 |
| Dimensões (referência) | Pulseira em repouso, ≈ 0,30 × 0,03 × 0,08 (cabo espiralado, banda e garra) |
| Origem | Centro da garra (clipe) |
| Ponto | `ponto_aterramento` (garra), +Y para fora do clipe, +Z para a abertura |

#### `chave-fenda`

| Campo | Valor |
| --- | --- |
| Tris máx. | 2.000 |
| Dimensões (referência) | Comprimento 0,20 m, cabo Ø 0,025 m, ponta de fenda com 0,006 m de largura |
| Origem | **Ponta** (contato principal) |
| Ponto | `ponto_ponta`: +Y ao longo da haste, da ponta para o cabo; +Z na direção do corte da fenda |

A ponta deve tocar **simultaneamente** `ponto_pwr_sw_1` e `ponto_pwr_sw_2` quando bem posicionada (distância de 2,54 mm entre os pinos).

#### `seringa-pasta`

| Campo | Valor |
| --- | --- |
| Tris máx. | 1.000 |
| Dimensões (referência) | Comprimento 0,10 m, diâmetro 0,014 m, êmbolo e tampa |
| Origem | Ponta do bico |
| Ponto | `ponto_bico`: +Y do bico para o corpo; +Z na direção da graduação |

#### Auxiliar `pasta-gota` (D-09)

Calota achatada de ≈ 0,004 m de diâmetro, até 200 triângulos, 1 material. Origem no centro da face inferior; sem pontos de encaixe. Fora do `pecas.json` (instanciada pelo motor).

---

## 7. Orçamentos

### 7.1 Por arquivo

Limite rígido de **1,5 MB**. Meta de projeto: **≤ 0,5 MB** por peça no MVP (espaço para crescer). Texturas ≤ 1024 px (peças pequenas ≤ 512 px).

### 7.2 Cena do MVP no pior caso (todas as variantes presentes)

| Item | Triângulos |
| --- | ---: |
| Bancada + monitor | 5.000 |
| Placa-mãe | 15.000 |
| CPUs (`cpu-a`, `cpu-b`) | 2.000 |
| Coolers (`cooler-a`, `cooler-b`) | 16.000 |
| RAM (`ram-a` ×2 e `ram-b` ×2, instâncias contam) | 8.000 |
| Fontes (`fonte-a`, `fonte-b`) | 10.000 |
| Cabos (24 pinos, EPS, vídeo) | 4.000 |
| Ferramentas (pulseira, chave, seringa) | 5.000 |
| Auxiliar (`pasta-gota`) | 200 |
| **Total** | **65.200** |

Dentro da meta de 100.000. O pior caso é conservador: os triângulos contam **por instância visível**.

### 7.3 Cena da V1 e validação por missão (D-12)

O Doc. 12 estima 47.000 (MVP) + 48.000 (V1 adicional) = **95.000**, **sem** variantes. Somar as variantes do MVP estoura a meta de 100.000. Regras:

1. O validador de missão soma os triângulos de `pecasDisponiveis` + `estadoInicial` de cada `missoes/*.json`.
2. Falha se passar de 100.000 ou se o total de arquivos passar de 30 MB.
3. Missões da V1 **não devem** listar todas as variantes de um tipo.

---

## 8. Pipeline de produção

### 8.1 Visão geral

```text
manifesto YAML ──► [mak3d / Python] gera GLB bruto (metros, Y-up, ponto_*, texturas)
                         │
                         ▼
              [Node / gltf-transform] WebP + Meshopt (preservando ponto_*)
                         │
                         ▼
              [Validador] AC-01..AC-22 ──► relatorio-assets.json / .md
                         │
                         ▼
        [Gerador de fragmento] pecas.json (campos técnicos + licença CC0)
                         │
                         ▼
              /content/modelos/<tipo>/<id>.glb  ──► inspetor (seção 10) ──► VIRTUHAR3D
```

### 8.2 Etapas

| # | Etapa | Onde | Observação |
| --- | --- | --- | --- |
| 1 | Ler o manifesto e validar o esquema | mak3d | Falhar cedo em campo ausente |
| 2 | Gerar geometria paramétrica (reaproveitando `core/pecas/` quando existir) | mak3d | Em **cm**/mm internamente, se for o padrão atual |
| 3 | Converter para **metros** e reposicionar a origem | mak3d (camada de exportação do perfil) | Uma única vez (4.2) |
| 4 | Criar empties `ponto_*` com pose conforme 5.1 | mak3d | A partir dos `MountPoint` |
| 5 | Gerar texturas (atlas) e UVs | mak3d (Pillow/NumPy) | Seguir 4.3 |
| 6 | Exportar GLB bruto | mak3d | Garantir que nós vazios saiam no arquivo |
| 7 | Pós-processar: deduplicar, WebP, Meshopt | Node (`@gltf-transform`) | Manter os empties (5.3) |
| 8 | Validar (glTF Validator + critérios próprios) | Node/Python | AC-01..AC-22 |
| 9 | Gerar relatório e fragmento de `pecas.json` | Python ou Node | Licença e texto alternativo |
| 10 | Copiar para `/content/modelos/<tipo>/` | script | Somente se tudo passou |

### 8.3 Manifesto (esquema proposto)

Arquivo sugerido: `content/assets/manifesto-assets.yaml` (no VIRTUHAR3D) ou `exemplos/virtuhar3d_mvp.yaml` (no mak3d). **A localização final deve ser decidida na fase 0**, preferindo uma única fonte de verdade lida pelos dois lados.

```yaml
schemaVersion: 1
gerador:
  versaoMinima: "2.5.0"
  semente: 20261125
constantes:
  CPU_ALTURA_INSTALADA_M: 0.004        # D-04
licencaPadrao:
  tipo: CC0
  autor: "Projeto VIRTUHAR3D"
  origem: "Geração procedural com mak3d Studio"
  endereco: "<URL do repositório>"

assets:
  - id: ram-a
    tipo: ram
    arquivo: modelos/ram/ram-a.glb
    fase: MVP
    triangulosMax: 2000
    tamanhoMaxBytes: 1572864
    texturaMaxPx: 512
    materiaisMax: 1
    solido: false
    origem: "centro da borda inferior dos contatos dourados"
    caixaEsperadaM:                    # X, Y, Z na pose de uso
      x: 0.0075
      y: 0.0312
      z: 0.13335
      tolerancia: 0.02                 # 2% (dimensões padronizadas JEDEC)
    pontos:
      - nome: ponto_ram                # D-02
        posicaoM: [0.0, 0.0, 0.0]
        y: [0, 1, 0]                   # sai do slot
        z: [0, 0, 1]                   # extremidade do pino 1
    nosAnimaveis: []
    pecasJson:
      nome: "Memória DDR4 8 GB"
      sensivelESD: true
      consumoW: 3
      atributos: { tipo: DDR4, capacidadeGB: 8 }
      textoAlternativo: "Pente de memória estreito com dissipador, contatos dourados na borda inferior e um entalhe deslocado do centro."
      descricao: "<texto pedagógico, preenchido pelo professor>"
    medidasConferidas:                 # fontes de números não triviais
      - item: "posição do entalhe DDR4"
        fonte: "<datasheet JEDEC ou medição em pente real>"
```

O campo `medidasConferidas` existe para impedir **números inventados** (por exemplo, a posição do entalhe). Quem preencher deve citar a fonte, ou marcar `estimado: true`.

### 8.4 Comandos sugeridos (adaptar ao CLI existente)

O mak3d usa `typer` (`cli.py`). O novo comando deve seguir o estilo dos existentes (`hardware`, `pc-build`, `batch`). Nomes sugeridos:

```powershell
# gerar (Python, no mak3d)
python cli.py virtuhar3d gerar exemplos/virtuhar3d_mvp.yaml --saida build/glb_bruto

# pós-processar e validar (Node, no VIRTUHAR3D)
npm run assets:build        # pós-processamento (WebP + Meshopt)
npm run validate:assets     # já existente; estender com AC-01..AC-19
```

### 8.5 Esqueleto do pós-processamento (referência)

```js
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, textureCompress, meshopt } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';

await MeshoptEncoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({
    'meshopt.encoder': MeshoptEncoder,
    'meshopt.decoder': MeshoptDecoder,
  });

const doc = await io.read(entrada);
await doc.transform(
  dedup(),
  prune({ keepLeaves: true }),                       // preserva os ponto_* (5.3)
  textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [1024, 1024] }),
  meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
);
await io.write(saida, doc);
```

> Confirmar na fase 0 as versões instaladas e as opções reais de cada função. Não usar `optimize` sem inspecionar o que ele remove (5.3).

### 8.6 Ambiente

- mak3d: Python `3.14.5` (Windows x64). Verificar se **Pillow, NumPy, trimesh e demais dependências têm *wheels* para essa versão** antes de adicionar qualquer biblioteca.
- VIRTUHAR3D: Node 22+.
- A pasta de saída do mak3d (`saida_glb/`) **não** é o destino final. O destino é `/content/modelos/<tipo>/`, e somente após a validação passar.

---

## 9. Critérios de aceite executáveis

Cada critério deve virar **um teste automatizado** (ou um item explícito de checklist manual, quando marcado). O relatório de cada asset lista `AC-xx: passou/falhou` com os valores medidos.

| ID | Critério | Como verificar | Limite |
| --- | --- | --- | --- |
| AC-01 | Nome de arquivo e pasta | Regex `^[a-z0-9]+(-[a-z0-9]+)*\.glb$`; pasta = tipo | Exato |
| AC-02 | glTF válido | `gltf-validator` | 0 erros (avisos registrados) |
| AC-03 | Carrega no carregador real | Carregar com `GLTFLoader` + Meshopt (script ou inspetor) | Sem exceção |
| AC-04 | Extensões e conteúdo | Ler JSON do GLB | Tem `EXT_meshopt_compression` e `EXT_texture_webp`; **sem** Draco, animações, câmeras ou luzes |
| AC-05 | Triângulos | Contar triângulos por instância | ≤ `triangulosMax` |
| AC-06 | Tamanho do arquivo | Tamanho em bytes | ≤ 1.572.864 (1,5 MB) |
| AC-07 | Texturas | Formato e dimensões | Todas WebP, ≤ `texturaMaxPx` (e ≤ 1024) |
| AC-08 | Materiais | Contagem | ≤ `materiaisMax` (padrão 1; ver D-07) |
| AC-09 | Pontos de encaixe | Conjunto de empties `ponto_*` do GLB **pós-processado** | Igual ao manifesto (nem falta nem sobra) |
| AC-10 | Pose dos pontos | Posição e eixos +Y/+Z | ≤ 0,5 mm e ≤ 1° do manifesto |
| AC-11 | Escala real | Caixa delimitadora vs. `caixaEsperadaM` | Dentro de `tolerancia` (padrão 5%; normativos 1–2%) |
| AC-12 | Origem e eixos | Origem no ponto de contato; peças apoiadas com `bbox.min.y ≥ −1 mm` | ≤ 1 mm |
| AC-13 | Transformações | Escala dos nós = (1,1,1); valores finitos | Exato |
| AC-14 | Qualidade de malha | Sem NaN, normais unitárias, sem triângulos degenerados; **fechada (*watertight*)** somente se `solido: true` | Exato |
| AC-15 | Conteúdo proibido | Lista de textos usados nas texturas (verificação automática) **+ revisão visual** (manual) | Sem marcas, nomes de fabricantes ou logotipos |
| AC-16 | Nós animáveis | `ventoinha`, `interruptor`, `seletor_tensao`, `botao_power` e EZ Debug LEDs (`led_cpu`, `led_dram`, `led_vga`, `led_boot`) presentes onde previsto, pivô no centro | ≤ 1 mm |
| AC-17 | Consistência com `pecas.json` | `id`, `modelo3d` existe, `pontosDeEncaixe` ↔ empties (regra D-01), `licenca` CC0 com autor, `textoAlternativo` não vazio | Exato |
| AC-18 | Reprodutibilidade | Gerar duas vezes e comparar hash | Idêntico |
| AC-19 | Orçamento de missão | Soma por missão (7.3) | ≤ 100.000 triângulos e ≤ 30 MB |
| AC-20 | Regressão do mak3d | `python -m unittest discover -s tests -v` | Todos passam |
| AC-21 | Desempenho (**manual**, M1) | Cena do pior caso (7.2) na máquina de teste (GT 710 ou equivalente) | ≥ 30 FPS; registrar hardware e medição |
| AC-22 | Integração (**manual + teste**) | Encaixar a peça no ponto da placa no inspetor | Pose final dentro de ≤ 1 mm e ≤ 1° |

**Relatório por execução:** `relatorio-assets.json` (máquina) e `relatorio-assets.md` (humano), com uma linha por asset e coluna por critério (valor medido, limite, status).

---

## 10. Inspetor de assets

Ferramenta de desenvolvimento (rota `/dev/assets` ou página separada no `/web`; **fora do build de produção**). Se o `/web` já tiver algo equivalente, estender em vez de criar.

| Função | Para quê |
| --- | --- |
| Carregar GLB com Meshopt/WebP | Detectar problemas de carregador cedo (AC-03) |
| Eixos, grade em metros, caixa delimitadora com dimensões em mm | Conferir escala e origem (AC-11, AC-12) |
| Empties como setas (+Y verde, +Z azul) com o nome | Conferir pose (AC-10) |
| Contador de triângulos, lista de materiais e texturas | AC-05, AC-07, AC-08 |
| Alternar *wireframe* | Inspeção visual |
| **Teste de encaixe**: alinhar o `ponto_X` da peça ao `ponto_X` da placa | AC-22 e confirmação de D-01, D-02 e D-04 |
| Girar `ventoinha` e `interruptor` | AC-16 |
| Ligar/desligar tela do monitor com uma textura de teste | D-07 |

---

## 11. Plano de execução para o agente

### 11.1 Fase 0 — Descoberta (somente leitura)

**Regra:** nenhum arquivo de código ou conteúdo é alterado. O único produto é um relatório.

**Perguntas sobre o mak3d** (ler `core/`, `core/pecas/`, `core/mount_points.py`, `core/exportador.py`, `core/validador.py`, `core/plugins.py`, `cli.py`, `tests/`):

1. Como o `MountPoint` é representado (posição, orientação, nome, hierarquia)? O exportador atual o inclui no GLB como nós?
2. Quais são as unidades internas e onde ocorrem as conversões (cm, mm)?
3. Quais peças existentes são reaproveitáveis (RAM DDR4, placa-mãe ATX, fonte ATX, cooler)? Quantos triângulos produzem hoje e com quais parâmetros?
4. Como o GLB é escrito (biblioteca)? Suporta nós vazios, `extras`, vários materiais, texturas e UVs?
5. O que o `validador.py` valida e o que pode ser reaproveitado?
6. Qual é o melhor ponto para plugar o perfil VIRTUHAR3D (plugin, `core/perfis/`, comando novo na CLI)?
7. As dependências necessárias têm *wheels* para Python `3.14.5` no Windows?
8. Quantos testes existem e quanto tempo levam?

**Perguntas sobre o VIRTUHAR3D** (ler `/web`, `/content`, `/rules`, `/docs`, scripts `validate:*`):

1. O que `npm run validate:assets` verifica hoje? Onde está o código?
2. Qual é o esquema Zod de `pecas.json` (campos `licenca`, `pontosDeEncaixe`, `atributos` de cabo)?
3. O carregador three.js/R3F tem decodificador Meshopt e suporte a `EXT_texture_webp`?
4. Existe cena de bancada ou visualizador? Como o encaixe usa os pontos (D-01, D-02, D-04)?
5. Onde os GLB ficam e como são servidos (`/content/modelos`, nginx)?
6. Qual é a convenção de unidades e eixos no `/web` hoje?
7. Há suporte para cabos rígidos de duas extremidades (D-03)?

**Entregável:** `docs/assets/RELATORIO_DESCOBERTA.md` com:

- respostas às perguntas acima, com **caminho do arquivo e linha** de cada afirmação;
- tabela de **lacunas** (requisito deste guia × estado atual do código);
- novas divergências (D-13 em diante) e riscos;
- plano proposto e estimativa;
- decisões que precisam de resposta humana.

**Ao terminar: parar e aguardar aprovação.** Não iniciar a fase 1.

### 11.2 Fase 1 — Fatia vertical: placa-mãe (mínima) + RAM

Objetivo: provar o pipeline inteiro e as convenções (D-01, D-02, D-04, eixos, origem) com o menor conjunto possível.

Escopo:

- `placa-mae-a` em versão **mínima**: PCB, 4 slots DIMM, `ponto_ram1..4` e `ponto_soquete` (a placa completa vem no lote A).
- `ram-a` (DDR4) e `ram-b` (DDR3).

Passos:

1. Criar o manifesto com esses três assets.
2. Implementar gerador e exportação (metros, Y-up, empties, atlas de textura).
3. Implementar o pós-processamento (WebP + Meshopt) preservando os empties.
4. Implementar o validador (AC-01 a AC-14, AC-17, AC-18) e o relatório.
5. Implementar ou estender o inspetor (seção 10).
6. Carregar no VIRTUHAR3D e fazer o **teste de encaixe** (AC-22): `ram-a` em `ponto_ram1`, e a regra RN-02 rejeitando `ram-b`.
7. Rodar a regressão do mak3d (AC-20).

**Critérios de saída:** todos os AC aplicáveis verdes, com saída anexada; captura de tela do inspetor; relatório com tempo de geração, tamanho e triângulos.

**Pontos de vigilância:**

- A pose dos pontos da placa na fatia mínima vira **contrato**. Criar um teste de regressão (*golden*) para que a placa completa (lote A) **não** altere `ponto_ram1..4` e `ponto_soquete`.
- A posição do entalhe da RAM precisa ter fonte registrada (`medidasConferidas`).

**Ao terminar: parar e aguardar revisão humana.**

### 11.3 Fase 2 — Lotes

Somente após a aprovação da fatia vertical. Cada lote termina com validador verde, relatório e *commit* atômico.

| Lote | Assets | Observações |
| --- | --- | --- |
| A | `placa-mae-a` completa | Mais difícil (15.000 tris). Mantém a pose dos pontos da fatia. Inclui pontos "Reservado V1" |
| B | `cpu-a`, `cpu-b`, `cooler-a`, `cooler-b`, `seringa-pasta`, `pasta-gota` | Testar D-04 (cooler sobre CPU) no inspetor |
| C | `fonte-a`, `fonte-b`, `cabo-24pinos`, `cabo-eps`, `cabo-video` | Testar D-03 (comprimento dos cabos vs. layout), D-10 (`interruptor`) |
| D | `bancada`, `monitor`, `pulseira`, `chave-fenda` | Testar D-07 (tela) e o *jump* com `ponto_pwr_sw_1/2` e `ponto_ponta` |

### 11.4 Fase 3 — Integração e fechamento

1. Gerar o fragmento de `pecas.json` e validá-lo contra o esquema Zod (`npm run validate:content`).
2. Estender `validate:assets` com o validador de missão (AC-19).
3. Medir o desempenho no pior caso (AC-21) e registrar o hardware usado.
4. Alimentar a tela de créditos com os dados de licença.
5. Atualizar a documentação: corrigir o Doc. 12 (D-01 e demais decisões aprovadas) e acrescentar a seção de variantes (D-05).
6. Atualizar o README do mak3d **somente com o que foi comprovado** pelos critérios de aceite.

### 11.5 Registro de divergências (modelo)

Sempre que o código e este guia (ou a especificação) divergirem, criar uma entrada em `docs/assets/DIVERGENCIAS.md`:

```markdown
### D-NN — título curto
- **Onde:** arquivo/linha (código) e seção (documento)
- **O que diz o guia:** ...
- **O que o código faz:** ...
- **Impacto:** ...
- **Opções:** A) ... B) ...
- **Recomendação:** ...
- **Status:** aberta | decidida (quem, quando)
```

### 11.6 Regras de conduta do agente

**Fazer:**

- Ler antes de escrever. Citar caminho e linha.
- *Commits* pequenos e atômicos, mensagem descritiva.
- Rodar os testes existentes antes e depois de cada mudança.
- Anexar a **saída real** dos comandos de validação ao relatório.
- Atualizar o manifesto como fonte única. Nada de valores duplicados em código.
- Registrar divergências em vez de contorná-las.
- Marcar `estimado: true` em qualquer medida não conferida em fonte.

**Não fazer:**

- Baixar ou incorporar modelos de terceiros.
- Alterar o motor de regras (`/rules`), o servidor ou o banco de dados.
- Adicionar funcionalidades de plataforma ao mak3d (novos endpoints, plugins genéricos, abas na UI).
- Remover ou renomear peças e APIs existentes do mak3d.
- Inventar medidas (por exemplo, o entalhe da RAM) sem fonte.
- Declarar um item como concluído, ou atualizar `PLANO_EVOLUCAO`/README com "concluído", sem critério de aceite verde.
- Gerar todos os assets de uma vez antes da aprovação da fatia vertical.
- Usar um comando de otimização que remova os empties sem verificar AC-09.

### 11.7 Definição de pronto de um asset

- [ ] Está no manifesto, com fontes das medidas conferidas.
- [ ] Gerado de forma reproduzível (AC-18).
- [ ] AC-01 a AC-17 verdes no GLB **pós-processado**.
- [ ] Revisão visual feita no inspetor (marcas, forma distintiva, texto alternativo coerente).
- [ ] Encaixe testado (AC-22) para peças com pontos.
- [ ] Fragmento de `pecas.json` válido pelo esquema Zod.
- [ ] Testes do mak3d passando (AC-20).
- [ ] Relatório anexado e *commit* feito.

---

## 12. Licenças e créditos

| Item | Regra |
| --- | --- |
| Modelos | Obra original gerada por código, declarada **CC0** |
| Autoria | `Projeto VIRTUHAR3D` (ajustar conforme a decisão da escola/autor) |
| Origem | `Geração procedural com mak3d Studio <versão>` |
| Endereço | URL do repositório |
| Texturas | Geradas por código. Sem imagens de terceiros e sem marcas |
| Registro | Campo `licenca` de cada peça em `pecas.json`; alimenta a tela de créditos |
| Bibliotecas usadas na geração | Conferir a licença de cada dependência nova (Pillow, NumPy, trimesh, `@gltf-transform`, `meshoptimizer`, `sharp`) e registrar em arquivo de avisos de terceiros |

```json
"licenca": {
  "tipo": "CC0",
  "autor": "Projeto VIRTUHAR3D",
  "origem": "Geração procedural com mak3d Studio",
  "endereco": "<URL do repositório>"
}
```

> Se a escola ou o autor preferir CC-BY (atribuição), alterar `tipo` e a tela de créditos. O Doc. 12 aceita as duas.

---

## 13. Prévia da V1 (fora do escopo desta entrega)

Serve para decisões já tomadas hoje não bloquearem a V1.

| Asset | Tris (Doc. 12) | Pontos previstos | Reuso no mak3d |
| --- | ---: | --- | --- |
| Gabinete com painel lateral removível | 25.000 | `ponto_espelho`, `ponto_espacador1..n`, `ponto_fonte`, `ponto_painel_lateral` | Gabinete Mid-Tower/mATX existente |
| Armazenamento (SSD, HD) | 4.000 | `ponto_sata`, `ponto_m2` | HD 3.5"/2.5" e SSD NVMe existentes |
| Placa de vídeo | 12.000 | `ponto_pcie1`, `ponto_energia_pcie` | GPU Dual/Triple Fan existente |
| Espaçadores, parafusos, espelho traseiro | 3.000 | `ponto_parafuso_n` | Novo |
| Cabos SATA e painel frontal | 4.000 | `ponto_sata`, `ponto_painel_frontal` | Novo |

**Decisões que a V1 vai exigir:**

- RN-04: `cooler-b` (155 mm) contra a altura máxima do gabinete.
- Vidro temperado do mak3d usa transparência. O Doc. 12 pede **sem transparência complexa**. Decidir se o gabinete do VIRTUHAR3D terá painel opaco ou transparência simples.
- Orçamento de cena com variantes (D-12).

---

## 14. Apêndices

### 14.1 Exemplo de fragmento de `pecas.json` gerado

```json
{
  "schemaVersion": 1,
  "pecas": [
    {
      "id": "ram-a",
      "tipo": "ram",
      "nome": "Memória DDR4 8 GB",
      "modelo3d": "modelos/ram/ram-a.glb",
      "pontosDeEncaixe": ["ram"],
      "sensivelESD": true,
      "consumoW": 3,
      "atributos": { "tipo": "DDR4", "capacidadeGB": 8 },
      "descricao": "<preenchido pelo professor>",
      "textoAlternativo": "Pente de memória estreito com dissipador, contatos dourados na borda inferior e um entalhe deslocado do centro.",
      "licenca": {
        "tipo": "CC0",
        "autor": "Projeto VIRTUHAR3D",
        "origem": "Geração procedural com mak3d Studio",
        "endereco": "<URL do repositório>"
      }
    }
  ]
}
```

*Observe a regra D-01: `pontosDeEncaixe` sem o prefixo; o empty no GLB é `ponto_ram`. Os campos `descricao` e os textos pedagógicos ficam sob responsabilidade do professor.*

### 14.2 Modelo de relatório por asset

```markdown
## ram-a  —  APROVADO | REPROVADO
| AC | Medido | Limite | Status |
| --- | --- | --- | --- |
| AC-05 Triângulos | 1.640 | ≤ 2.000 | ✔ |
| AC-06 Tamanho | 212 KB | ≤ 1,5 MB | ✔ |
| AC-09 Pontos | ponto_ram | ponto_ram | ✔ |
| AC-11 Caixa (m) | 0,0076 × 0,0311 × 0,1334 | 0,0075 × 0,0312 × 0,13335 ±2% | ✔ |
| ... | | | |
Hash (execução 1 / 2): a1b2… / a1b2… ✔
Medidas sem fonte (estimado): nenhuma
```

### 14.3 Tabela rápida de pontos por asset (MVP)

| Asset | Pontos |
| --- | --- |
| `bancada` | `ponto_aterramento`, `ponto_placa_mae`, `ponto_fonte`, `ponto_monitor` |
| `monitor` | `ponto_entrada_video` |
| `placa-mae-a` | `ponto_soquete`, `ponto_ram1..4`, `ponto_24pinos`, `ponto_eps`, `ponto_cpu_fan`, `ponto_pwr_sw_1`, `ponto_pwr_sw_2`, `ponto_video`, *(reservados V1)* `ponto_pcie1`, `ponto_sata1`, `ponto_sata2`, `ponto_m2`, `ponto_painel_frontal` |
| `cpu-a`, `cpu-b` | `ponto_soquete` |
| `cooler-a`, `cooler-b` | `ponto_soquete` (0,004 m abaixo da base), `ponto_cpu_fan` |
| `ram-a`, `ram-b` | `ponto_ram` |
| `fonte-a` | `ponto_saida_24pinos`, `ponto_saida_eps`, `ponto_saida_pcie`, `ponto_saida_sata` |
| `fonte-b` | `ponto_saida_24pinos`, `ponto_saida_sata` |
| `cabo-24pinos` | `ponto_24pinos`, `ponto_saida_24pinos` |
| `cabo-eps` | `ponto_eps`, `ponto_saida_eps` |
| `cabo-video` | `ponto_video`, `ponto_entrada_video` |
| `pulseira` | `ponto_aterramento` |
| `chave-fenda` | `ponto_ponta` |
| `seringa-pasta` | `ponto_bico` |
| `pasta-gota` | (nenhum) |

### 14.4 Questões que exigem resposta humana antes da fase 1

1. Confirmar ou ajustar as decisões **D-01 a D-12** (seção 3), em especial D-03 (cabos rígidos vs. corpo em tempo de execução) e D-11 (consumos e potências das fontes).
2. Autoria e tipo de licença (CC0 com autor `Projeto VIRTUHAR3D`, ou CC-BY).
3. Local do manifesto (mak3d, VIRTUHAR3D ou ambos) e do destino dos GLB.
4. Máquina de referência para o teste de desempenho (AC-21).
