# Folha de previsões — E1–E6 e desafio

**Disciplina:** Organização de Computadores — UNIVALI
**Professor:** Thiago Felski Pereira, M.Sc.
**Integrantes:** Murilo Obregão, Pedro L. Pereira, Paulo Torres
**Data de preenchimento:** 28/11/2026
**Versão:** 1 — congelada antes de qualquer execução de experimento (tag `previsoes-v1`)

> **Declaração.** Esta folha foi preenchida a partir do enunciado (`docs/ATIVIDADE.pdf`) e da
> descrição dos traços, sem executar nenhum traço de experimento. Nenhum número medido do
> simulador aparece aqui. As taxas abaixo são expectativas; a conciliação do relatório compara
> estas previsões com a medição.

## E1 — Tamanho do bloco numa varredura

Traço: `E1_varredura.txt` — 128 palavras lidas uma vez. Fixo: 256 B, 1 via, WB.

| Bloco (B) | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|
| Taxa prevista | 0% | 50% | 75% | 87,5% | 93,75% |

**Por quê.** A varredura usa cada palavra uma única vez: o primeiro acesso a cada bloco é
compulsório e os demais acertos vêm das palavras vizinhas já trazidas. Com B bytes por bloco,
cada bloco cobre B/4 palavras, então a taxa é `1 − (512/B)/128 = 1 − 4/B`. Blocos maiores não
aumentam os bytes lidos (512 B no total), porque todo byte trazido é usado; apenas reduzem o
número de faltas.

## E2 — Tamanho do bloco com dados espalhados

Traço: `E2_registros.txt` — 16 registros de 72 B; lê o 1º campo, 4 passadas. Fixo: 256 B, 1 via, WB.

| Bloco (B) | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|
| Taxa prevista | 75% | 75% | 25% | 0% | 0% |

**Por quê.** O laço lê só o primeiro campo de cada registro, com salto de 72 B; palavras vizinhas
não são usadas. Com 4 e 8 B, os 16 blocos acessados cabem na cache (64 e 32 conjuntos) e só há
compulsórias: 75%. Com 16 B, quatro pares de registros caem no mesmo conjunto e se expulsam a cada
passada: 25%, com 32 faltas de conflito. Com 32 e 64 B, os 16 blocos distintos superam a capacidade
(8 e 4 blocos), então todas as passadas falham: 0%, com faltas de capacidade. Os bytes lidos por
byte útil sobem de 0,25 e 0,5 para 3, 8 e 16.

## E3 — Associatividade contra conflito

Traço: `E3_dois_vetores.txt` — dois vetores de 32 palavras; o 2º em +256 B. Fixo: 256 B, bloco 16 B, WB.

| Vias | 1 | 2 | 4 | 16 |
|---|---:|---:|---:|---:|
| Taxa prevista | 0% | 75% | 75% | 75% |

Variante do enunciado (2º vetor em +128 B, 1 via): **75%**.

**Por quê.** Com 1 via (16 conjuntos), o segundo vetor começa 256 B = 16 blocos depois, então cada
bloco do vetor 2 cai no mesmo conjunto do bloco correspondente do vetor 1; o acesso alternado
expulsa um ao outro: 0%, com 48 faltas de conflito. Com 2 vias (8 conjuntos), cada conjunto guarda
exatamente o par; com 4 e 16 vias os 16 blocos também cabem: 75%, só compulsórias. Deslocando o
segundo vetor para +128 B (8 blocos), os blocos passam a ocupar os conjuntos 8–15 e, com 1 via,
todos os 16 blocos cabem: 75%.

## E4 — Associatividade numa varredura

Traço: `E1_varredura.txt`. Fixo: 256 B, bloco 16 B, WB.

| Vias | 1 | 2 | 4 | 16 |
|---|---:|---:|---:|---:|
| Taxa prevista | 75% | 75% | 75% | 75% |

**Por quê.** A varredura consome as quatro palavras de um bloco antes de passar ao próximo; como não
há reutilização de um bloco depois que ele sai, a associatividade não evita nenhuma falta. Todas as
configurações devem ter as mesmas 32 compulsórias e 75% de acerto, sem faltas de conflito nem de
capacidade.

## E5 — Laços de 80 e de 60 palavras

Traços: `E5_laco_80.txt` (320 B) e `E5_laco_60.txt` (240 B), 3 passadas. Fixo: 256 B, bloco 16 B, WB.

| Vias | 1 | 2 | 4 | 16 |
|---|---:|---:|---:|---:|
| 80 palavras | 85% | 81,7% | 75% | 88,3% |
| 60 palavras | 93,75% | 93,75% | 93,75% | 93,75% |

**Por quê.** Com 80 palavras (20 blocos, 4 palavras por bloco) a cache de 16 blocos não comporta o
laço inteiro. O LRU em varredura sequencial expulsa justamente o próximo bloco necessário: com 4
vias, os 4 conjuntos têm 5 blocos cada e nenhum sobrevive de uma passada para a seguinte (75%). Com
2 vias, 8 blocos sobrevivem (81,7%); com 1 via, 12 blocos ficam em conjuntos exclusivos (85%); com
16 vias, 16 blocos ficam residentes e só 4 faltam por passada (88,3%). Ordem prevista: 16 > 1 > 2 > 4.
Com 60 palavras (15 blocos), o conjunto de trabalho cabe em qualquer associatividade: 93,75%, só 15
compulsórias.

## E6 — Políticas de escrita

Traços: `E6_acumulador.txt`, `E6_copia.txt`, `E6_esparsa.txt`. Fixo: 256 B, bloco 16 B, 2 vias.

| Traço | Acumulador | Cópia | Escritas esparsas |
|---|---|---|---|
| Política que escreve menos bytes | WB | empate | WT |
| Taxa de acerto prevista (WT = WB) | 99% | 75% | 0% |

**Por quê.** Como as duas políticas usam write-allocate, acertos e faltas são idênticos (99% no
acumulador, 75% na cópia e 0% nas escritas esparsas); muda só o tráfego de escrita. Acumulador: um
único bloco reescrito 50 vezes; WB grava 16 B na descarga final contra 50 × 4 B = 200 B do WT.
Cópia: WT grava 64 × 4 B = 256 B; WB grava 8 blocos expulsos + 8 blocos na descarga = 16 × 16 B =
256 B, empate. Escritas esparsas: WT grava 32 × 4 B = 128 B; WB aloca e descarrega os 32 blocos
inteiros (512 B), então WT vence.

## Desafio — Traço próprio

Capacidade 256 B, bloco 16 B.

| Vias | 1 | 2 | 4 |
|---|---:|---:|---:|
| Taxa prevista | 0% | 0% | 90% |

**Por quê.** Quatro blocos separados por 256 B (`0x10000000`, `0x10000100`, `0x10000200`,
`0x10000300`) caem no mesmo conjunto nas três configurações: com 1 via há 16 conjuntos e 256 B = 16
blocos; com 2 vias, 8 conjuntos; com 4 vias, 4 conjuntos. Acessando os quatro em ciclo dez vezes
(40 acessos), 1 e 2 vias têm 1 e 2 vias no conjunto e o LRU expulsa o bloco que será usado em
seguida: 0% de acerto. Com 4 vias, os quatro blocos cabem: 4 compulsórias e 36 acertos, 90%.

## Revisão e responsabilidade

- Integrantes: Murilo Obregão, Pedro L. Pereira, Paulo Torres
- Data da revisão: 28/11/2026
- Conferimos cada previsão acima, corrigimos o que não representava nosso raciocínio e assumimos o
  conteúdo desta folha.
- Nenhum traço de experimento foi executado antes desta versão.
- Assinaturas: ______________________________________________

## Registro de versão

- Versão 1 — 28/11/2026 — tag `previsoes-v1`.
- Esta folha foi versionada antes da primeira execução dos experimentos.
