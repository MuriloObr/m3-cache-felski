## E1 — varredura

| Bloco (B) | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. | Bytes lidos |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 0 | 0,00% | 128 | 0 | 0 | 512 |
| 8 | 64 | 50,00% | 64 | 0 | 0 | 512 |
| 16 | 96 | 75,00% | 32 | 0 | 0 | 512 |
| 32 | 112 | 87,50% | 16 | 0 | 0 | 512 |
| 64 | 120 | 93,75% | 8 | 0 | 0 | 512 |

## E2 — registros

| Bloco (B) | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. | Bytes lidos | Bytes lidos por byte usado |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 48 | 75,00% | 16 | 0 | 0 | 64 | 0,25 |
| 8 | 48 | 75,00% | 16 | 0 | 0 | 128 | 0,50 |
| 16 | 24 | 37,50% | 16 | 24 | 0 | 640 | 2,50 |
| 32 | 0 | 0,00% | 16 | 0 | 48 | 2048 | 8,00 |
| 64 | 0 | 0,00% | 16 | 0 | 48 | 4096 | 16,00 |

## E3 — dois vetores

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0,00% | 16 | 48 | 0 |
| 2 | 48 | 75,00% | 16 | 0 | 0 |
| 4 | 48 | 75,00% | 16 | 0 | 0 |
| 16 | 48 | 75,00% | 16 | 0 | 0 |
| 1 (2º vetor +128 B) | 48 | 75,00% | 16 | 0 | 0 |

## E4 — varredura

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 96 | 75,00% | 32 | 0 | 0 |
| 2 | 96 | 75,00% | 32 | 0 | 0 |
| 4 | 96 | 75,00% | 32 | 0 | 0 |
| 16 | 96 | 75,00% | 32 | 0 | 0 |

## E5 — laço de 80 palavras

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 204 | 85,00% | 20 | 0 | 16 |
| 2 | 196 | 81,67% | 20 | 0 | 24 |
| 4 | 180 | 75,00% | 20 | 0 | 40 |
| 16 | 180 | 75,00% | 20 | 0 | 40 |

## E5 — laço de 60 palavras

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 165 | 91,67% | 15 | 0 | 0 |
| 2 | 165 | 91,67% | 15 | 0 | 0 |
| 4 | 165 | 91,67% | 15 | 0 | 0 |
| 16 | 165 | 91,67% | 15 | 0 | 0 |

## E6 — acumulador

| Política | Acertos | Taxa | Compuls. | Conflito | Capac. | Bytes lidos | Escritas | Bytes escritos | Writebacks | Descarga final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| WT | 99 | 99,00% | 1 | 0 | 0 | 16 | 50 | 200 | 0 | 0 |
| WB | 99 | 99,00% | 1 | 0 | 0 | 16 | 1 | 16 | 0 | 1 |

## E6 — cópia

| Política | Acertos | Taxa | Compuls. | Conflito | Capac. | Bytes lidos | Escritas | Bytes escritos | Writebacks | Descarga final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| WT | 96 | 75,00% | 32 | 0 | 0 | 512 | 64 | 256 | 0 | 0 |
| WB | 96 | 75,00% | 32 | 0 | 0 | 512 | 16 | 256 | 8 | 8 |

## E6 — escritas esparsas

| Política | Acertos | Taxa | Compuls. | Conflito | Capac. | Bytes lidos | Escritas | Bytes escritos | Writebacks | Descarga final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| WT | 0 | 0,00% | 32 | 0 | 0 | 512 | 32 | 128 | 0 | 0 |
| WB | 0 | 0,00% | 32 | 0 | 0 | 512 | 32 | 512 | 16 | 16 |

## Desafio

| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0,00% | 4 | 36 | 0 |
| 2 | 0 | 0,00% | 4 | 36 | 0 |
| 4 | 36 | 90,00% | 4 | 0 | 0 |
