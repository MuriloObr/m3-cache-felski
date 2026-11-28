# Relatório de experimentos — Simulador de cache

**Disciplina:** Organização de Computadores — UNIVALI
**Professor:** Thiago Felski Pereira, M.Sc.
**Integrantes:** Murilo Obregão, Pedro L. Pereira, Paulo Torres
**Data:** 28/11/2026
**Simulador:** `simulador.py` (Python 3, apenas biblioteca padrão)
**Folha de previsões:** `docs/relatorio/folha-de-previsoes.md` — commit `4c02be0`, tag `previsoes-v1`

> **Rascunho assistido.** As tabelas de medição são geradas a partir de
> `resultados/experimentos/resumos.json` por `tabelas.py`; nenhum número das tabelas foi transcrito
> à mão. O grupo revisa, corrige e assume a análise. A folha de previsões foi versionada antes da
> primeira execução dos experimentos.

## Como reproduzir

```sh
python3 calibrar.py                 # C1–C4, 4/4 idênticos byte a byte
python3 experimentos.py --repetir   # 33 casos de E1–E6 + 3 do desafio, cada um 2x
python3 tabelas.py                  # tabelas Markdown a partir dos JSON
python3 montar_relatorio.py         # este relatório, com as tabelas injetadas
python3 verificar_desafio.py        # confere as três condições do desafio
python3 auditar.py                  # reproduz tudo num clone limpo e compara
```

Para citar a saída por acesso nas justificativas:

```sh
python3 consultar_acessos.py E2_bloco_16 2 9 18 25     # acessos pedidos, com cabeçalho
python3 mapa_conjuntos.py --caso E2_bloco_16 --disputados  # blocos por conjunto
```

As saídas brutas por acesso ficam em `resultados/experimentos/<caso>/saida.txt`, os resumos em
`resultados/experimentos/<caso>/resumo.json` e os comandos exatos em
`resultados/experimentos/comandos.txt`.

## E1 — Tamanho do bloco numa varredura

### Previsão

| Bloco (B) | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|
| Taxa prevista | 0% | 50% | 75% | 87,5% | 93,75% |

Varredura sem reutilização: o primeiro acesso a cada bloco é compulsório e os demais acertos vêm
das palavras vizinhas. A taxa esperada é `1 − 4/B`; os bytes lidos devem ficar constantes em 512 B,
porque todo byte trazido é usado.

### Medição

| Bloco (B) | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. | Bytes lidos |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 0 | 0,00% | 128 | 0 | 0 | 512 |
| 8 | 64 | 50,00% | 64 | 0 | 0 | 512 |
| 16 | 96 | 75,00% | 32 | 0 | 0 | 512 |
| 32 | 112 | 87,50% | 16 | 0 | 0 | 512 |
| 64 | 120 | 93,75% | 8 | 0 | 0 | 512 |

### Justificativa

1. **Taxa em função das palavras por bloco.** Com B bytes por bloco, cada bloco cobre B/4
   palavras e contribui com uma falta e B/4 − 1 acertos; a taxa é `1 − 4/B`. A tabela confirma
   os cinco valores. Exemplo com B=16: o acesso 1 falta e os acessos 2–4 acertam; o acesso 5 falta
   no bloco seguinte (saída `E1_bloco_16`).
2. **Tipos de falta.** Só faltas compulsórias. Cada bloco é tocado uma vez e nunca é reutilizado
   depois de sair; os resumos das cinco configurações têm `conflito 0, capacidade 0`. Não há
   conflito porque cada bloco é consumido por inteiro antes de outro bloco disputar o mesmo
   conjunto; não há capacidade porque não há reuso.
3. **Bytes lidos.** Ficam em 512 B nas cinco configurações: cada bloco é buscado uma vez e todos
   os seus bytes são usados. O bloco maior reduz o número de buscas (128 → 8) e de faltas, mas não
   o tráfego total. O simulador não mede latência; em tráfego, o custo é o mesmo. O bloco maior
   troca mais buscas por buscas maiores; o benefício é a taxa de acerto.

### Conciliação

Previsão e medição coincidem nas cinco configurações (0%, 50%, 75%, 87,5%, 93,75%) e nos 512 B
constantes. Sem divergência.

## E2 — Tamanho do bloco com dados espalhados

### Previsão

| Bloco (B) | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|
| Taxa prevista | 75% | 75% | 25% | 0% | 0% |

O laço lê só o primeiro campo de cada registro, com salto de 72 B. Com 4 e 8 B os 16 blocos cabem
e só há compulsórias; com 16 B quatro pares de registros disputam o mesmo conjunto; com 32 e 64 B
os 16 blocos distintos superam a capacidade.

### Medição

| Bloco (B) | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. | Bytes lidos | Bytes lidos por byte usado |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 48 | 75,00% | 16 | 0 | 0 | 64 | 0,25 |
| 8 | 48 | 75,00% | 16 | 0 | 0 | 128 | 0,50 |
| 16 | 24 | 37,50% | 16 | 24 | 0 | 640 | 2,50 |
| 32 | 0 | 0,00% | 16 | 0 | 48 | 2048 | 8,00 |
| 64 | 0 | 0,00% | 16 | 0 | 48 | 4096 | 16,00 |

### Justificativa

1. **Comparação com o E1.** No E1 o acesso é contíguo e todas as palavras são usadas: bloco maior
   traz vizinhos úteis. No E2 o acesso salta 72 B e usa 4 B a cada 72 B: bloco maior traz dados
   não usados e aumenta o número de blocos distintos que disputam os mesmos conjuntos. O que
   decide o efeito do bloco é a localidade espacial/reuso, não o tamanho do bloco em si. Por isso
   a taxa do E2 cai enquanto a do E1 sobe.
2. **Registros que disputam o mesmo índice (bloco 16 B).** Os pares são:
   - índice 4: acessos 2 (`0x10000048`) e 9 (`0x10000240`); o acesso 9 expulsa `0x10000040`.
   - índice 13: acessos 4 (`0x100000D8`) e 11 (`0x100002D0`); o acesso 11 expulsa `0x100000D0`.
   - índice 6: acessos 6 (`0x10000168`) e 13 (`0x10000360`); o acesso 13 expulsa `0x10000160`.
   - índice 15: acessos 8 (`0x100001F8`) e 15 (`0x100003F0`); o acesso 15 expulsa `0x100001F0`.

   Na passada seguinte a disputa se repete: o acesso 18 (`0x10000048`) expulsa `0x10000240` e o
   acesso 25 (`0x10000240`) expulsa `0x10000040`. São 24 faltas de conflito: 8 por passada nas
   passadas 2, 3 e 4.
3. **Bytes lidos por byte útil.** O programa lê 64 acessos × 4 B = 256 B úteis. Os bytes lidos
   são 64 (B=4), 128 (B=8), 640 (B=16), 2048 (B=32) e 4096 (B=64); as razões são 0,25, 0,5, 2,5,
   8 e 16. O salto em B=16 e B=32/64 vem de refazer a busca do mesmo bloco em todas as passadas.
4. **Tipos de falta.** B=4 e B=8: 16 compulsórias, 0 conflito, 0 capacidade (os 16 blocos cabem).
   B=16: 16 compulsórias + 24 conflito (quatro pares de índices). B=32 e B=64: 16 compulsórias +
   48 capacidade (16 blocos distintos não cabem em 8 e 4 blocos; toda passada refaz). A mudança
   de conflito para capacidade ocorre porque a capacidade total cai abaixo do conjunto de trabalho.

### Conciliação

Previsão 75/75/25/0/0; medição 75/75/37,5/0/0. A divergência está só no bloco 16 B. O raciocínio
dos quatro pares e das 8 faltas por passada estava certo, mas eu multipliquei por 2 passadas
restantes em vez de 3 (o traço tem 4 passadas: uma de aquecimento e três). Daí 24 acertos (37,5%)
e não 16 (25%); consequentemente, 24 faltas de conflito e 640 B (razão 2,5), não 32 e razão 3. O
resto da previsão (75/75/0/0 e a explicação conflito vs. capacidade) se confirmou.

## E3 — Associatividade contra conflito

### Previsão

| Vias | 1 | 2 | 4 | 16 |
|---|---:|---:|---:|---:|
| Taxa prevista | 0% | 75% | 75% | 75% |

Variante do enunciado (2º vetor em +128 B, 1 via): 75%.

### Medição

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0,00% | 16 | 48 | 0 |
| 2 | 48 | 75,00% | 16 | 0 | 0 |
| 4 | 48 | 75,00% | 16 | 0 | 0 |
| 16 | 48 | 75,00% | 16 | 0 | 0 |
| 1 (2º vetor +128 B) | 48 | 75,00% | 16 | 0 | 0 |

### Justificativa

1. **Mapeamento direto.** Os dois vetores somam 256 B = capacidade. Com 1 via e 16 conjuntos, o
   segundo vetor começa 256 B = 16 blocos depois, então o bloco `k` do vetor 2 cai no mesmo
   conjunto do bloco `k` do vetor 1. O acesso alternado expulsa um ao outro: o acesso 2
   (`0x10000100`, índice 0) expulsa `0x10000000`; o acesso 3 (`0x10000004`, índice 0) expulsa
   `0x10000100`; e assim por diante. Resultado: 0 acertos, 16 compulsórias + 48 conflito.
2. **2, 4 e 16 vias.** Com 2 vias (8 conjuntos), cada conjunto guarda o par `v1[k]`/`v2[k]`: os
   acessos 1–2 são compulsórios e os acessos 3–4 já acertam. Com 4 vias (4 conjuntos), cada
   conjunto guarda quatro blocos (dois de cada vetor) e também cabe. Com 16 vias (totalmente
   associativa), os 16 blocos cabem. Nos três casos: 16 compulsórias, 0 conflito, 75%.
3. **Traço modificado.** Deslocando o segundo vetor para +128 B (`0x10000080`), ele passa a
   ocupar os blocos 8–15 e os conjuntos 8–15; o vetor 1 fica nos conjuntos 0–7. Com 1 via, os 16
   blocos cabem sem disputa: o acesso 2 (`0x10000080`, índice 8) é compulsório, o acesso 3
   (`0x10000004`, índice 0) acerta e o acesso 4 (`0x10000084`, índice 8) acerta. Resultado: 75%,
   16 compulsórias, 0 conflito. O traço foi gerado por `experimentos.py` em
   `resultados/experimentos/tracos/E3_dois_vetores_128.txt`, sem alterar o traço oficial.

### Conciliação

Previsão e medição coincidem (0/75/75/75 e 75% na variante). Sem divergência.

## E4 — Associatividade numa varredura

### Previsão

| Vias | 1 | 2 | 4 | 16 |
|---|---:|---:|---:|---:|
| Taxa prevista | 75% | 75% | 75% | 75% |

### Medição

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 96 | 75,00% | 32 | 0 | 0 |
| 2 | 96 | 75,00% | 32 | 0 | 0 |
| 4 | 96 | 75,00% | 32 | 0 | 0 |
| 16 | 96 | 75,00% | 32 | 0 | 0 |

### Justificativa

1. **Classificação.** A tabela mostra 32 compulsórias, 0 conflito e 0 capacidade em todas as
   vias. Cada bloco é lido por inteiro (quatro palavras) antes de o próximo bloco entrar; quando
   o bloco 16 (`0x10000100`, acesso 65) expulsa o bloco 0, o bloco 0 já foi consumido nos acessos
   1–4 e não volta. Por isso a expulsão não gera falta de conflito. Exemplo: acessos 1–4 (bloco
   0) e 65–68 (bloco 16, com o 65 expulsando `0x10000000` e os 66–68 acertando).
2. **O que a associatividade elimina.** Ela elimina faltas de conflito: no E3, 1 via tem 48
   conflitos e 2, 4 e 16 vias têm 0. Não elimina compulsórias (E1 e E4 têm sempre 32) nem
   capacidade (E2 com 32/64 B tem 48 capacidade; E5 de 80 palavras mantém capacidade em todas as
   vias). Ou seja: associatividade resolve conflito, não resolve conjunto de trabalho maior que a
   cache nem o primeiro acesso.

### Conciliação

Previsão e medição coincidem (75% em todas, 32 compulsórias). Sem divergência.

## E5 — Laços de 80 e de 60 palavras

### Previsão

| Vias | 1 | 2 | 4 | 16 |
|---|---:|---:|---:|---:|
| 80 palavras | 85% | 81,7% | 75% | 88,3% |
| 60 palavras | 93,75% | 93,75% | 93,75% | 93,75% |

### Medição

**Laço de 80 palavras (320 B, 20 blocos, 3 passadas):**

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 204 | 85,00% | 20 | 0 | 16 |
| 2 | 196 | 81,67% | 20 | 0 | 24 |
| 4 | 180 | 75,00% | 20 | 0 | 40 |
| 16 | 180 | 75,00% | 20 | 0 | 40 |

**Laço de 60 palavras (240 B, 15 blocos, 3 passadas):**

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 165 | 91,67% | 15 | 0 | 0 |
| 2 | 165 | 91,67% | 15 | 0 | 0 |
| 4 | 165 | 91,67% | 15 | 0 | 0 |
| 16 | 165 | 91,67% | 15 | 0 | 0 |

### Justificativa

1. **Ordem no laço de 80 palavras.** A ordem medida é 1 via (85%) > 2 vias (81,67%) > 4 vias =
   16 vias (75%). O laço tem 20 blocos e a cache 16. O LRU sequencial expulsa o bloco usado há
   mais tempo, que é justamente o próximo a ser lido:
   - **1 via:** 16 conjuntos; os blocos 0–15 ocupam conjuntos distintos e os blocos 16–19
     dividem os conjuntos 0–3. Sobrevivem 12 blocos (4–15). No acesso 81 (bloco 0) há falta que
     expulsa `0x10000100` (bloco 16); no acesso 97 (bloco 4) há acerto; no acesso 145 (bloco 16)
     há falta que expulsa `0x10000000` (bloco 0). São 8 faltas por passada depois da primeira.
   - **2 vias:** 8 conjuntos; os conjuntos 4–7 têm dois blocos e sobrevivem (8 blocos); os
     conjuntos 0–3 têm três blocos e se expulsam. O acesso 97 (bloco 4) acerta; o acesso 113
     (bloco 8) falta e expulsa `0x10000100` (bloco 16). São 12 faltas por passada.
   - **4 vias:** 4 conjuntos com 5 blocos cada; o LRU expulsa o próximo bloco necessário. O
     acesso 81 (bloco 0) falta e expulsa `0x10000040` (bloco 4); o acesso 97 (bloco 4) falta e
     expulsa `0x10000080` (bloco 8). Todas as 20 faltam em cada passada.
   - **16 vias:** totalmente associativa, mas 20 blocos > 16; o mesmo padrão do LRU sequencial.
     O acesso 81 falta e expulsa `0x10000040`; o acesso 97 falta e expulsa `0x10000080`. Também
     20 faltas por passada. Por isso 4 e 16 vias empatam em 75%.
2. **Por que 1 via se saiu assim.** Ao fim da 1ª passada, os conjuntos 0–3 guardam os blocos
   16–19 e os conjuntos 4–15 guardam os blocos 4–15. Na 2ª passada, os acessos 81, 85, 89 e 93
   (blocos 0–3) faltam e expulsam os blocos 16–19; os acessos 97–144 (blocos 4–15) acertam; os
   acessos 145, 149, 153 e 157 (blocos 16–19) faltam e expulsam os blocos 0–3. Sobrevivem,
   portanto, os 12 blocos 4–15; os blocos 0–3 e 16–19 se revezam. Isso explica as 16 faltas de
   capacidade (8 por passada × 2 passadas) e os 85%.
3. **Laço de 60 palavras.** Os 15 blocos cabem em 16 blocos em qualquer associatividade. Só há 15
   compulsórias; o acesso 61 (início da 2ª passada) e o acesso 121 (início da 3ª) já acertam. São
   165 acertos em 180 acessos = 91,67%.
4. **Mais vias ou conjunto de trabalho menor?** Reduzir o conjunto de trabalho é mais eficaz: 60
   palavras com 1 via dá 91,67%, enquanto 80 palavras com 16 vias fica em 75% (e com 1 via, 85%).
   Aumentar vias não resolve quando o conjunto de trabalho excede a capacidade; no limite, o LRU
   sequencial pode até piorar (1 via 85% > 2 vias 81,67% > 4 vias 75%). Melhorar a localidade ou
   reduzir o laço muda o patamar; acrescentar vias, sozinho, não.

### Conciliação

- **80 palavras:** previsão 85/81,7/75/88,3; medição 85/81,67/75/75. Acertamos 1, 2 e 4 vias;
  erramos 16 vias. Eu supus que a cache totalmente associativa de 16 blocos manteria 16 blocos
  residentes e só faltaria 4 vezes por passada. Com 20 blocos em ciclo e LRU, cada falta expulsa
  o bloco que será pedido em seguida, então as 20 faltam em todas as passadas — o mesmo fenômeno
  do LRU sequencial.
- **60 palavras:** previsão 93,75%; medição 91,67%. Erro aritmético: 60 palavras × 3 passadas =
  180 acessos, não 240; 15 faltas em 180 dão 91,67%. A conclusão qualitativa (cabe inteiro, só
  compulsórias) estava certa.

## E6 — Políticas de escrita

### Previsão

| Traço | Acumulador | Cópia | Escritas esparsas |
|---|---|---|---|
| Política que escreve menos bytes | WB | empate | WT |
| Taxa de acerto prevista (WT = WB) | 99% | 75% | 0% |

### Medição

**Acumulador:**

| Política | Acertos | Taxa | Compuls. | Conflito | Capac. | Bytes lidos | Escritas | Bytes escritos | Writebacks | Descarga final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| WT | 99 | 99,00% | 1 | 0 | 0 | 16 | 50 | 200 | 0 | 0 |
| WB | 99 | 99,00% | 1 | 0 | 0 | 16 | 1 | 16 | 0 | 1 |

**Cópia:**

| Política | Acertos | Taxa | Compuls. | Conflito | Capac. | Bytes lidos | Escritas | Bytes escritos | Writebacks | Descarga final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| WT | 96 | 75,00% | 32 | 0 | 0 | 512 | 64 | 256 | 0 | 0 |
| WB | 96 | 75,00% | 32 | 0 | 0 | 512 | 16 | 256 | 8 | 8 |

**Escritas esparsas:**

| Política | Acertos | Taxa | Compuls. | Conflito | Capac. | Bytes lidos | Escritas | Bytes escritos | Writebacks | Descarga final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| WT | 0 | 0,00% | 32 | 0 | 0 | 512 | 32 | 128 | 0 | 0 |
| WB | 0 | 0,00% | 32 | 0 | 0 | 512 | 32 | 512 | 16 | 16 |

### Justificativa

1. **A taxa de acerto muda?** Não. As duas políticas usam write-allocate, então uma escrita que
   falta busca o bloco e a escolha de vítima/LRU é a mesma. Os resumos mostram os mesmos 99%
   (acumulador), 75% (cópia) e 0% (esparsa), com as mesmas faltas: 1, 32 e 32 compulsórias.
2. **Escritas e bytes por traço.**
   - **Acumulador:** WT faz 50 escritas de 4 B = 200 B; WB faz 1 escrita de 16 B na descarga final
     (0 writebacks durante o traço). WB escreve menos (16 B < 200 B).
   - **Cópia:** WT faz 64 escritas de 4 B = 256 B; WB faz 8 writebacks + 8 blocos na descarga =
     16 escritas de 16 B = 256 B. Empate em bytes; WB faz menos operações de escrita (16 < 64).
   - **Esparsa:** WT faz 32 escritas de 4 B = 128 B; WB faz 16 writebacks + 16 blocos na descarga
     = 32 escritas de 16 B = 512 B. WT escreve menos (128 B < 512 B).
   Os writebacks aparecem, por exemplo, no acesso 66 da cópia (`W 0x10000480` expulsa
   `0x10000400` com writeback) e no acesso 17 da esparsa (`W 0x10000100` expulsa `0x10000000`
   com writeback).
3. **O que decide a política vencedora.** O número de escritas por bloco antes de ele sair. WT
   paga 4 B por escrita; WB paga 16 B por bloco descarregado. Com blocos de 16 B, o ponto de
   equilíbrio é 4 escritas por bloco: acumulador (50 escritas/bloco) → WB; esparsa (1
   escrita/bloco) → WT; cópia (4 escritas/bloco, com todos os blocos acabando descarregados) →
   empate em bytes.
4. **Escritas esparsas e write-allocate.** O programa escreve 32 × 4 B = 128 B, mas a cache lê
   512 B (32 blocos × 16 B) por causa do write-allocate. A relação é 4:1: para cada 4 B
   escritos, a cache traz 16 B. Sem write-allocate, uma escrita que falta não buscaria o bloco:
   os 512 B de leitura desapareceriam. No WB, a escrita parcial exigiria ler-modificar-escrever
   ou máscaras de byte, o que está fora do escopo do enunciado; no WT, a palavra seria enviada
   direto à memória.

### Conciliação

Previsão e medição coincidem: WB no acumulador, empate na cópia, WT na esparsa; taxas 99/75/0
nas duas políticas. A única nuance é que o empate da cópia é em bytes (256 = 256), mas o WB faz
menos operações (16 vs. 64); a previsão já dizia "empate" em bytes e a medição confirma.

## Desafio — Traço próprio

### Previsão

| Vias | 1 | 2 | 4 |
|---|---:|---:|---:|
| Taxa prevista | 0% | 0% | 90% |

### Medição

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0,00% | 4 | 36 | 0 |
| 2 | 0 | 0,00% | 4 | 36 | 0 |
| 4 | 36 | 90,00% | 4 | 0 | 0 |

### Justificativa

O traço `docs/desafio/traco_desafio.txt` usa quatro blocos separados por 256 B (`0x10000000`,
`0x10000100`, `0x10000200`, `0x10000300`), acessados em ciclo 10 vezes (40 acessos). Nas três
configurações os quatro blocos caem no conjunto 0: com 1 via há 16 conjuntos e 256 B = 16 blocos;
com 2 vias, 8 conjuntos; com 4 vias, 4 conjuntos.

- **1 via:** o acesso 2 expulsa `0x10000000`, o 3 expulsa `0x10000100`, o 4 expulsa `0x10000200`
  e o 5 expulsa `0x10000300`; a cada acesso falta. 4 compulsórias + 36 conflito = 0%.
- **2 vias:** os acessos 1–2 preenchem as duas vias; o 3 expulsa `0x10000000`, o 4 expulsa
  `0x10000100`, o 5 expulsa `0x10000200` e assim por diante. O LRU expulsa sempre o bloco que
  será pedido em seguida. 4 compulsórias + 36 conflito = 0%.
- **4 vias:** os acessos 1–4 são compulsórios e preenchem as quatro vias; os acessos 5–40
  acertam. 4 compulsórias, 0 conflito, 36 acertos = 90%.

As condições do enunciado são atendidas: 1 e 2 vias têm a mesma taxa (0% ≤ 10%) e 4 vias tem
90% ≥ 70%. O comando `python3 verificar_desafio.py` confere as três condições e termina com
código 0.

### Conciliação

Previsão e medição coincidem (0/0/90). Sem divergência.

## Apêndice — rastreabilidade

- **Calibração:** `python3 calibrar.py` → 4/4 gabaritos idênticos byte a byte.
- **Matriz:** `python3 experimentos.py --repetir` → 36 casos (33 de E1–E6 + 3 do desafio), cada
  um executado duas vezes com saída idêntica.
- **Tabelas:** `python3 tabelas.py` → `resultados/tabelas/tabelas.md`.
- **Relatório:** `python3 montar_relatorio.py` → `docs/relatorio/relatorio.md`.
- **Desafio:** `python3 verificar_desafio.py` → três condições atendidas (código 0).
- **Saídas brutas:** `resultados/experimentos/<caso>/saida.txt`.
- **Resumos:** `resultados/experimentos/<caso>/resumo.json`.
- **Comandos:** `resultados/experimentos/comandos.txt`.
- **Traço do desafio:** `docs/desafio/traco_desafio.txt`.
- **Funcionamento do simulador:** `docs/funcionamento.md` (divisão do endereço, LRU, políticas
  de escrita e classificação das faltas, com os acessos dos gabaritos que comprovam cada regra).
- **Folha de previsões:** `docs/relatorio/folha-de-previsoes.md`, commit `4c02be0`, tag
  `previsoes-v1`.
- **Auditoria:** `python3 auditar.py` → clona o repositório num diretório temporário, apaga os
  resultados gerados, refaz calibração, 36 casos, tabelas e relatório, e confere que nada difere
  do que está versionado.

### Comandos exatos

**Calibração.** `python3 calibrar.py` executa os comandos abaixo e compara cada saída, byte a byte, com `docs/calibracao/<traço>_esperado.txt` (o C3 junta WB e WT num só arquivo de resposta).

```sh
python3 simulador.py --traco docs/calibracao/C1_mapeamento_direto.txt --capacidade 128 --bloco 16 --vias 1 --escrita WB
python3 simulador.py --traco docs/calibracao/C2_associativa_LRU.txt --capacidade 64 --bloco 16 --vias 2 --escrita WB
python3 simulador.py --traco docs/calibracao/C3_escrita.txt --capacidade 64 --bloco 16 --vias 1 --escrita WB
python3 simulador.py --traco docs/calibracao/C3_escrita.txt --capacidade 64 --bloco 16 --vias 1 --escrita WT
python3 simulador.py --traco docs/calibracao/C4_classificacao.txt --capacidade 64 --bloco 16 --vias 1 --escrita WB
```

**Experimentos E1–E6 (33 casos) e desafio (3 casos).** `python3 experimentos.py --repetir` executa cada comando abaixo duas vezes, confere que as saídas são idênticas e grava a saída bruta indicada. O traço modificado do E3 é gerado pelo próprio runner antes da execução.

```sh
# E1
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 4 --vias 1 --escrita WB > resultados/experimentos/E1_bloco_04/saida.txt
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 8 --vias 1 --escrita WB > resultados/experimentos/E1_bloco_08/saida.txt
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 16 --vias 1 --escrita WB > resultados/experimentos/E1_bloco_16/saida.txt
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 32 --vias 1 --escrita WB > resultados/experimentos/E1_bloco_32/saida.txt
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 64 --vias 1 --escrita WB > resultados/experimentos/E1_bloco_64/saida.txt
# E2
python3 simulador.py --traco docs/experimentos/E2_registros.txt --capacidade 256 --bloco 4 --vias 1 --escrita WB > resultados/experimentos/E2_bloco_04/saida.txt
python3 simulador.py --traco docs/experimentos/E2_registros.txt --capacidade 256 --bloco 8 --vias 1 --escrita WB > resultados/experimentos/E2_bloco_08/saida.txt
python3 simulador.py --traco docs/experimentos/E2_registros.txt --capacidade 256 --bloco 16 --vias 1 --escrita WB > resultados/experimentos/E2_bloco_16/saida.txt
python3 simulador.py --traco docs/experimentos/E2_registros.txt --capacidade 256 --bloco 32 --vias 1 --escrita WB > resultados/experimentos/E2_bloco_32/saida.txt
python3 simulador.py --traco docs/experimentos/E2_registros.txt --capacidade 256 --bloco 64 --vias 1 --escrita WB > resultados/experimentos/E2_bloco_64/saida.txt
# E3
python3 simulador.py --traco docs/experimentos/E3_dois_vetores.txt --capacidade 256 --bloco 16 --vias 1 --escrita WB > resultados/experimentos/E3_vias_01/saida.txt
python3 simulador.py --traco docs/experimentos/E3_dois_vetores.txt --capacidade 256 --bloco 16 --vias 2 --escrita WB > resultados/experimentos/E3_vias_02/saida.txt
python3 simulador.py --traco docs/experimentos/E3_dois_vetores.txt --capacidade 256 --bloco 16 --vias 4 --escrita WB > resultados/experimentos/E3_vias_04/saida.txt
python3 simulador.py --traco docs/experimentos/E3_dois_vetores.txt --capacidade 256 --bloco 16 --vias 16 --escrita WB > resultados/experimentos/E3_vias_16/saida.txt
python3 simulador.py --traco resultados/experimentos/tracos/E3_dois_vetores_128.txt --capacidade 256 --bloco 16 --vias 1 --escrita WB > resultados/experimentos/E3_vias_01_modificado/saida.txt
# E4
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 16 --vias 1 --escrita WB > resultados/experimentos/E4_vias_01/saida.txt
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 16 --vias 2 --escrita WB > resultados/experimentos/E4_vias_02/saida.txt
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 16 --vias 4 --escrita WB > resultados/experimentos/E4_vias_04/saida.txt
python3 simulador.py --traco docs/experimentos/E1_varredura.txt --capacidade 256 --bloco 16 --vias 16 --escrita WB > resultados/experimentos/E4_vias_16/saida.txt
# E5
python3 simulador.py --traco docs/experimentos/E5_laco_80.txt --capacidade 256 --bloco 16 --vias 1 --escrita WB > resultados/experimentos/E5_laco_80_vias_01/saida.txt
python3 simulador.py --traco docs/experimentos/E5_laco_80.txt --capacidade 256 --bloco 16 --vias 2 --escrita WB > resultados/experimentos/E5_laco_80_vias_02/saida.txt
python3 simulador.py --traco docs/experimentos/E5_laco_80.txt --capacidade 256 --bloco 16 --vias 4 --escrita WB > resultados/experimentos/E5_laco_80_vias_04/saida.txt
python3 simulador.py --traco docs/experimentos/E5_laco_80.txt --capacidade 256 --bloco 16 --vias 16 --escrita WB > resultados/experimentos/E5_laco_80_vias_16/saida.txt
python3 simulador.py --traco docs/experimentos/E5_laco_60.txt --capacidade 256 --bloco 16 --vias 1 --escrita WB > resultados/experimentos/E5_laco_60_vias_01/saida.txt
python3 simulador.py --traco docs/experimentos/E5_laco_60.txt --capacidade 256 --bloco 16 --vias 2 --escrita WB > resultados/experimentos/E5_laco_60_vias_02/saida.txt
python3 simulador.py --traco docs/experimentos/E5_laco_60.txt --capacidade 256 --bloco 16 --vias 4 --escrita WB > resultados/experimentos/E5_laco_60_vias_04/saida.txt
python3 simulador.py --traco docs/experimentos/E5_laco_60.txt --capacidade 256 --bloco 16 --vias 16 --escrita WB > resultados/experimentos/E5_laco_60_vias_16/saida.txt
# E6
python3 simulador.py --traco docs/experimentos/E6_acumulador.txt --capacidade 256 --bloco 16 --vias 2 --escrita WT > resultados/experimentos/E6_acumulador_WT/saida.txt
python3 simulador.py --traco docs/experimentos/E6_acumulador.txt --capacidade 256 --bloco 16 --vias 2 --escrita WB > resultados/experimentos/E6_acumulador_WB/saida.txt
python3 simulador.py --traco docs/experimentos/E6_copia.txt --capacidade 256 --bloco 16 --vias 2 --escrita WT > resultados/experimentos/E6_copia_WT/saida.txt
python3 simulador.py --traco docs/experimentos/E6_copia.txt --capacidade 256 --bloco 16 --vias 2 --escrita WB > resultados/experimentos/E6_copia_WB/saida.txt
python3 simulador.py --traco docs/experimentos/E6_esparsa.txt --capacidade 256 --bloco 16 --vias 2 --escrita WT > resultados/experimentos/E6_esparsa_WT/saida.txt
python3 simulador.py --traco docs/experimentos/E6_esparsa.txt --capacidade 256 --bloco 16 --vias 2 --escrita WB > resultados/experimentos/E6_esparsa_WB/saida.txt
# DESAFIO
python3 simulador.py --traco docs/desafio/traco_desafio.txt --capacidade 256 --bloco 16 --vias 1 --escrita WB > resultados/experimentos/DESAFIO_vias_01/saida.txt
python3 simulador.py --traco docs/desafio/traco_desafio.txt --capacidade 256 --bloco 16 --vias 2 --escrita WB > resultados/experimentos/DESAFIO_vias_02/saida.txt
python3 simulador.py --traco docs/desafio/traco_desafio.txt --capacidade 256 --bloco 16 --vias 4 --escrita WB > resultados/experimentos/DESAFIO_vias_04/saida.txt
```

**Tabelas, relatório e conferências.**

```sh
python3 tabelas.py            # resultados/tabelas/tabelas.md
python3 montar_relatorio.py   # docs/relatorio/relatorio.md
python3 verificar_desafio.py  # três condições do desafio
python3 -m unittest discover  # contrato, semântica, calibração e ferramentas
python3 auditar.py            # tudo acima num clone limpo, comparado com o repositório
```
