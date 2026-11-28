# Simulador de cache — UNIVALI

Avaliação prática de Organização de Computadores.

**Autores:** Murilo Dressel Obregão, Pedro L. Pereira e Paulo Torres

Simulador de cache em Python 3, sem dependências externas. Todos os parâmetros
são passados na linha de comando; nenhuma configuração exige editar o código.

O enunciado completo está em [`docs/ATIVIDADE.pdf`](docs/ATIVIDADE.pdf). O
funcionamento interno do simulador (divisão do endereço, LRU, políticas de
escrita e classificação das faltas, com exemplos dos gabaritos) está em
[`docs/funcionamento.md`](docs/funcionamento.md). O relatório é
[`docs/relatorio/relatorio.md`](docs/relatorio/relatorio.md).

## Início rápido

Requer apenas Python 3 (testado com 3.13) e git. Na raiz do projeto:

```sh
python3 calibrar.py                 # 1. C1–C4 idênticos aos gabaritos
python3 -m unittest discover        # 2. 60 testes
python3 experimentos.py --repetir   # 3. 36 casos de E1–E6 e do desafio
python3 tabelas.py                  # 4. tabelas a partir dos resultados
python3 montar_relatorio.py         # 5. relatório com tabelas e comandos
python3 auditar.py                  # 6. tudo de novo num clone limpo, comparado
```

## Estrutura do repositório

```
simulador.py              linha de comando do simulador
parametros.py             validação, conjuntos, bits e divisão do endereço
traco.py                  leitura e validação do arquivo de traço
simulacao.py              laço principal e montagem do resumo
cache.py                  vias, LRU, write-back/write-through e classificador de faltas
formatacao.py             texto da saída no formato dos gabaritos

calibrar.py               calibração C1–C4 com comparação byte a byte
experimentos.py           runner dos 33 casos de E1–E6 e dos 3 do desafio
tabelas.py                tabelas Markdown a partir de resumos.json
montar_relatorio.py       relatório = template + tabelas + apêndice de comandos
verificar_desafio.py      confere as três condições do desafio
consultar_acessos.py      mostra acessos específicos de uma saída, para citar
mapa_conjuntos.py         mostra quais blocos caem em cada conjunto
auditar.py                auditoria de reprodutibilidade num clone limpo

docs/ATIVIDADE.pdf        enunciado oficial
docs/LEIAME.txt           instruções que vieram com os traços
docs/funcionamento.md     como o simulador funciona por dentro
docs/calibracao/          traços C1–C4 e gabaritos *_esperado.txt
docs/experimentos/        traços E1–E6 (sem resposta)
docs/desafio/             traço do desafio
docs/relatorio/           folha de previsões, template e relatório gerado

resultados/experimentos/  <caso>/saida.txt, <caso>/resumo.json, resumos.json,
                          comandos.txt e o traço modificado do E3 em tracos/
resultados/tabelas/       tabelas.md
resultados/calibracao/    respostas da calibração (gerado, fora do git)

tests/                    testes de contrato, semântica, calibração e ferramentas
```

Os nomes dos casos seguem `<experimento>_<variável>`: `E1_bloco_16`,
`E3_vias_04`, `E3_vias_01_modificado`, `E5_laco_80_vias_02`, `E6_copia_WB`,
`DESAFIO_vias_04`. A lista completa está em `resultados/experimentos/comandos.txt`.

## Uso

```sh
python3 simulador.py \
  --traco docs/calibracao/C1_mapeamento_direto.txt \
  --capacidade 128 \
  --bloco 16 \
  --vias 1 \
  --escrita WB
```

- `--capacidade`: bytes de dados da cache (potência de 2).
- `--bloco`: tamanho do bloco em bytes (potência de 2, mínimo 4).
- `--vias`: vias por conjunto (potência de 2, no máximo o número de blocos).
- `--escrita`: `WB` (write-back) ou `WT` (write-through), sem diferenciar
  maiúsculas de minúsculas.

A saída traz uma linha por acesso (rótulo, índice, offset, acerto ou falta,
tipo da falta, bloco expulso e writeback) e um resumo. Parâmetros impossíveis e
traços malformados terminam com código de saída diferente de zero e mensagem
com a linha do erro.

## Calibração obrigatória

Antes de executar qualquer experimento, rode na raiz do projeto:

```sh
python3 calibrar.py
```

O comando usa somente Python 3 e a biblioteca padrão. Executa C1 (128 B,
bloco 16 B, 1 via, WB), C2 (64 B, bloco 16 B, 2 vias, WB), C3 (64 B,
bloco 16 B, 1 via, WB e WT) e C4 (64 B, bloco 16 B, 1 via, WB).
Nenhum traço de experimento é executado.

As quatro respostas ficam em `resultados/calibracao/*_obtido.txt`. O C3 reúne
WB e WT em um arquivo: após a saída WB, acrescenta uma linha em branco,
70 sinais de igual e outra linha em branco antes da saída WT.

Cada resposta é comparada byte a byte com seu gabarito em `docs/calibracao/`,
incluindo espaços e quebras de linha. Sucesso termina com código 0; qualquer
divergência ou erro termina com código 1. Uma divergência mostra o diff e a
posição do primeiro byte diferente. Os outros casos continuam sendo verificados.
Os arquivos de resposta são sobrescritos a cada execução; os gabaritos são
apenas lidos. Só prossiga para os experimentos quando os quatro forem aprovados.

## Experimentos, tabelas e relatório

```sh
python3 experimentos.py --repetir   # 33 casos de E1–E6 + 3 do desafio, cada um 2x
python3 tabelas.py                  # resultados/tabelas/tabelas.md a partir dos JSON
python3 montar_relatorio.py         # docs/relatorio/relatorio.md com as tabelas e o apêndice
python3 verificar_desafio.py        # confere as três condições do desafio
python3 auditar.py                  # reproduz tudo num clone limpo e compara com o repositório
```

As saídas brutas ficam em `resultados/experimentos/<caso>/saida.txt`, os resumos em
`resultados/experimentos/<caso>/resumo.json` e os comandos exatos em
`resultados/experimentos/comandos.txt`. A tabela do E2 traz a coluna derivada
"Bytes lidos por byte usado": bytes lidos da memória ÷ (acessos × 4 B).

O runner se recusa a executar se `docs/relatorio/folha-de-previsoes.md` não
estiver versionada no git ou se a calibração falhar. O traço modificado do E3
(segundo vetor em +128 B) é gerado pelo runner em
`resultados/experimentos/tracos/`, sem alterar o traço oficial.

### Editando o relatório

O texto do relatório fica em `docs/relatorio/relatorio.template.md`. As tabelas
entram nos marcadores `{{TABELA_...}}` e o apêndice de comandos em
`{{APENDICE_COMANDOS}}`. Depois de editar o template, rode
`python3 montar_relatorio.py`. Não edite `docs/relatorio/relatorio.md` à mão:
a próxima geração sobrescreve a edição e a auditoria acusa a diferença.

## Auditoria de reprodutibilidade

```sh
python3 auditar.py            # audita o commit atual (HEAD)
python3 auditar.py --manter   # mantém o clone temporário para inspeção
```

Audita só o que está commitado. O script clona o repositório num diretório
temporário, apaga `resultados/` e `docs/relatorio/relatorio.md` e refaz tudo. Depois confere:

1. calibração C1–C4 com diff vazio, no início e de novo no fim;
2. os 36 casos executados duas vezes com saída idêntica, com saída bruta, JSON
   e comando registrados;
3. saídas, JSON, comandos, tabelas e relatório regenerados idênticos aos
   versionados (qualquer número editado à mão aparece como diferença);
4. as tabelas do relatório iguais às geradas dos JSON;
5. o apêndice com os comandos exatos de calibração, dos 36 casos e da geração;
6. os três autores no README, no `simulador.py` e no relatório;
7. Previsão, Medição, Justificativa e Conciliação, nessa ordem, em E1–E6 e no
   desafio;
8. a folha de previsões commitada antes do primeiro commit com resultados;
9. o desafio aprovado e a suíte de testes passando.

Termina com código 0 só se todos os itens passarem. Avisos (como uma tag citada
que não existe) não reprovam, mas aparecem na saída.

## Demonstração na defesa

Os quatro traços de calibração são executados na frente do professor. Roteiro
sugerido, da raiz do projeto:

```sh
python3 calibrar.py                                   # 4/4 idênticos byte a byte

# C1 por dentro: divisão do endereço e expulsão no mesmo índice
python3 simulador.py --traco docs/calibracao/C1_mapeamento_direto.txt \
  --capacidade 128 --bloco 16 --vias 1 --escrita WB

# C2: o acesso 4 expulsa 0x10000020 (LRU); FIFO expulsaria 0x10000000
python3 simulador.py --traco docs/calibracao/C2_associativa_LRU.txt \
  --capacidade 64 --bloco 16 --vias 2 --escrita WB

# C3 nas duas políticas: mesmos acertos, tráfego de escrita diferente
python3 simulador.py --traco docs/calibracao/C3_escrita.txt \
  --capacidade 64 --bloco 16 --vias 1 --escrita WB
python3 simulador.py --traco docs/calibracao/C3_escrita.txt \
  --capacidade 64 --bloco 16 --vias 1 --escrita WT

# C4: conflito no acesso 3, capacidade nos acessos 8 e 9
python3 simulador.py --traco docs/calibracao/C4_classificacao.txt \
  --capacidade 64 --bloco 16 --vias 1 --escrita WB

# Parâmetro impossível é recusado (mais vias do que blocos)
python3 simulador.py --traco docs/calibracao/C1_mapeamento_direto.txt \
  --capacidade 128 --bloco 16 --vias 16 --escrita WB

# Desafio e um experimento qualquer, com acessos citados no relatório
python3 verificar_desafio.py
python3 consultar_acessos.py E2_bloco_16 2 9 18 25
python3 mapa_conjuntos.py --caso E2_bloco_16 --disputados
```

O que cada regra faz no código, com o acesso do gabarito que a comprova, está
em [`docs/funcionamento.md`](docs/funcionamento.md).

## Ferramentas de análise

Ajudam a escrever as justificativas citando a saída por acesso. Só leem arquivos;
não executam o simulador nem alteram os resultados.

Consulta por número — imprime o cabeçalho da configuração e apenas os acessos
pedidos de um caso (números soltos, intervalos `81-84` ou listas `2,9`):

```sh
python3 consultar_acessos.py E2_bloco_16 2 9 18 25
python3 consultar_acessos.py E5_laco_80_vias_01 81-84 145 --resumo
```

Mapa de conjuntos — para uma configuração, lista quais blocos e endereços do
traço caem em cada conjunto e em quais acessos, destacando conjuntos com mais
blocos distintos do que vias:

```sh
python3 mapa_conjuntos.py --caso E2_bloco_16 --disputados
python3 mapa_conjuntos.py --traco docs/experimentos/E5_laco_80.txt \
  --capacidade 256 --bloco 16 --vias 2 --conjunto 0
```

Mais blocos do que vias é condição necessária para falta de conflito, mas não
suficiente; confirme na saída por acesso com `consultar_acessos.py`.

## Testes

Execute também a suíte de contrato, semântica e determinismo:

```sh
python3 -m unittest discover -v
```

Os testes atravessam a fronteira do processo e comparam byte a byte a saída do
simulador com os quatro gabaritos de `docs/calibracao/`.

A associatividade usa LRU por conjunto: acertos e preenchimentos renovam o uso
da via, e a substituição escolhe a via menos recentemente usada. Os testes de
semântica verificam a vítima e o acerto no acesso 5 do C2 (que distingue LRU de
FIFO), a independência dos conjuntos e configurações de 2 a 16 vias:

```sh
python3 -m unittest tests.test_associatividade_lru -v
```

As duas políticas de escrita usam write-allocate: uma escrita que falta lê o
bloco inteiro. Em WB, a escrita marca o bloco como modificado; sua expulsão
grava o bloco inteiro e aparece como `(writeback)` na saída. O resumo separa
esses writebacks da descarga final, que percorre conjuntos e vias em ordem.
Em WT, cada escrita envia 4 bytes à memória e nenhum bloco fica modificado.
A política altera o tráfego de escrita, mantendo os mesmos acertos e faltas.

Os testes de semântica cobrem alocação em escrita, bit de modificação, expulsão
durante o traço e descarga final em múltiplos conjuntos e vias. O teste de ouro
do C3 compara as saídas de WB e WT byte a byte com as duas seções do gabarito:

```sh
python3 -m unittest tests.test_politicas_escrita tests.test_calibracao_c2_c4 -v
```

A classificação usa uma cache auxiliar totalmente associativa LRU, com a mesma
capacidade e o mesmo bloco da cache configurada. Ela recebe todos os acessos,
inclusive os acertos, e não aparece na saída. O primeiro acesso a um bloco é
compulsório; nas demais faltas, um acerto na auxiliar indica conflito e uma
falta nela indica capacidade.

Os testes verificam a atualização do LRU auxiliar tanto nos acertos da cache
configurada quanto nas faltas que acertam na auxiliar, a classificação por bloco,
os acessos 8 e 9 do C4 e a soma dos contadores:

```sh
python3 -m unittest tests.test_classificacao_faltas tests.test_calibracao_c2_c4 -v
```
