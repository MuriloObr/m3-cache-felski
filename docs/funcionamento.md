# Como o simulador funciona

Este documento explica o código do simulador por dentro: o que cada módulo faz, como o endereço
é dividido, como a cache decide acerto, falta e vítima, como as políticas de escrita contam o
tráfego e como as faltas são classificadas. Cada seção aponta a função onde a regra está
implementada e um acesso de calibração que a comprova.

Autores: Murilo Dressel Obregão, Pedro L. Pereira e Paulo Torres.

## Caminho de uma execução

```
simulador.py            lê os argumentos da linha de comando
  └─ parametros.py      Configuracao.criar(): valida e calcula conjuntos e bits
  └─ traco.py           ler_traco(): lê e valida o arquivo, numera os acessos
  └─ simulacao.py       simular(): percorre os acessos
       ├─ cache.py      Cache.acessar(): acerto/falta, LRU, vítima, bit D, contadores
       ├─ cache.py      ClassificadorFaltas: cache auxiliar totalmente associativa
       └─ cache.py      Cache.descarregar(): descarga final do write-back
  └─ formatacao.py      formatar_saida(): uma linha por acesso e o resumo
```

| Arquivo | Responsabilidade |
|---|---|
| `simulador.py` | Interface de linha de comando. Erros de parâmetro ou de traço terminam com código 2 e mensagem em `stderr`. |
| `parametros.py` | Validação dos parâmetros, número de conjuntos, largura dos campos e divisão do endereço. |
| `traco.py` | Leitura do traço, comentários, validação de operação, endereço e alinhamento. |
| `simulacao.py` | Laço principal: decompõe o endereço, consulta a cache, classifica a falta e monta o resumo. |
| `cache.py` | Núcleo da cache (vias, LRU, write-back, write-through) e o classificador de faltas. |
| `formatacao.py` | Texto da saída no formato exato dos gabaritos; é o único módulo sensível a espaços. |

O núcleo (`cache.py`, `simulacao.py`) não sabe nada de formatação, e a formatação não toma
nenhuma decisão de cache. Por isso uma mudança de aparência não altera números, e os gabaritos
de calibração funcionam como teste de regressão do núcleo.

## 1. Parâmetros e divisão do endereço

Arquivo: `parametros.py`, classe `Configuracao`.

**Validação** (`Configuracao.criar`). São recusados:

- capacidade, bloco ou vias que não sejam potência de 2;
- bloco menor que 4 bytes (uma palavra);
- capacidade menor que um bloco;
- mais vias do que blocos (`vias > capacidade / bloco`);
- política diferente de `WB` ou `WT` (maiúsculas e minúsculas são aceitas);
- combinações em que índice e offset não deixam bits para o rótulo em 32 bits.

**Campos do endereço.** Com endereços de 32 bits:

```
conjuntos   = capacidade / (bloco × vias)
bits_offset = log2(bloco)
bits_indice = log2(conjuntos)
bits_rotulo = 32 − bits_indice − bits_offset
```

**Divisão** (`decompor`):

```
offset = endereço AND (bloco − 1)
indice = (endereço >> bits_offset) AND (conjuntos − 1)
rotulo = endereço >> (bits_offset + bits_indice)
```

`endereco_do_bloco(rotulo, indice)` faz o caminho inverso e é usado para imprimir o bloco
expulso (`expulsa 0x...`).

**Exemplo (C1: 128 B, bloco 16 B, 1 via).** São 8 conjuntos, então offset = 4 bits, índice =
3 bits e rótulo = 25 bits. Para `0x10000080`: offset = `0x80 AND 0xF` = 0; índice =
`(0x80 >> 4) AND 7` = `8 AND 7` = 0; rótulo = `0x10000080 >> 7` = `0x0200001`. É a linha 5 do
gabarito C1: `rot=0x0200001 idx=0 off=0`, e o bloco cai no mesmo conjunto que `0x10000000`.

## 2. Leitura do traço

Arquivo: `traco.py`, função `ler_traco`.

- Uma linha por acesso: `R` ou `W` (aceita minúscula) e o endereço em hexadecimal.
- Tudo depois de `#` é ignorado; linhas vazias também. A numeração dos acessos conta só as
  linhas com acesso, por isso o "acesso 5" da saída é o quinto acesso, não a quinta linha.
- Recusa operação desconhecida, endereço inválido, endereço fora de 32 bits e endereço não
  alinhado em 4 bytes, sempre informando o número da linha do arquivo.
- Aceita CRLF (arquivos salvos no Windows) e BOM UTF-8.

## 3. A cache: acerto, falta e LRU

Arquivo: `cache.py`, classe `Cache`.

Cada conjunto é uma lista de `Via`. Cada via guarda: bit de validade (`valida`), `rotulo`, bit
de modificação D (`modificada`) e `ultimo_uso`. A cache começa com todas as vias inválidas.

**Acerto** (`_procurar`): existe uma via válida com o mesmo rótulo no conjunto do índice. O
acerto chama `_tocar`, que avança um relógio global e grava o instante em `ultimo_uso`. É isso
que faz um acerto contar como uso no LRU.

**Falta** (`acessar`, ramo de falta):

1. `_escolher_vitima` pega a primeira via inválida; se todas estão válidas, pega a de menor
   `ultimo_uso`, ou seja, a usada há mais tempo (LRU).
2. Se a vítima era válida, o seu endereço de bloco é devolvido como `bloco_expulso`; se além
   disso tinha D = 1, conta um writeback (seção 4).
3. O bloco novo é lido da memória: `blocos_lidos += 1` e `bytes_lidos += bloco`.
4. A via recebe o rótulo novo, D = 0, e é tocada (vira a mais recente).
5. Se o acesso era escrita, aplica a política de escrita sobre a via recém-carregada.

**Por que é LRU e não FIFO (C2: 64 B, bloco 16 B, 2 vias).** Os acessos 1 e 2 carregam
`0x10000000` e `0x10000020` no conjunto 0; o acesso 3 acerta em `0x10000000` e renova o seu uso.
No acesso 4 o LRU expulsa `0x10000020`, e o acesso 5 (`0x10000008`) acerta. Um simulador FIFO
expulsaria `0x10000000` no acesso 4, porque foi o primeiro a entrar, e o acesso 5 faltaria.
O teste `tests/test_associatividade_lru.py` verifica exatamente esse ponto.

## 4. Políticas de escrita

Arquivo: `cache.py`, métodos `_aplicar_escrita`, `_registrar_writeback` e `descarregar`.

As duas políticas usam **write-allocate**: uma escrita que falta passa pelo mesmo ramo de falta
de uma leitura e traz o bloco inteiro. Por isso acertos, faltas e bytes lidos são iguais em WB
e WT para o mesmo traço; muda só o tráfego de escrita.

| | Write-back (`WB`) | Write-through (`WT`) |
|---|---|---|
| Escrita (acerto ou falta) | liga D na via | envia 4 B: `escritas += 1`, `bytes_escritos += 4` |
| Expulsão de bloco com D = 1 | writeback do bloco: `writebacks += 1`, `escritas += 1`, `bytes_escritos += bloco` | nunca acontece (D sempre 0) |
| Fim do traço | `descarregar()` percorre conjuntos e vias em ordem e grava cada bloco com D = 1: `descarga_final += 1` | nada |

No resumo do WB, `escritas` é a soma de writebacks durante a execução e da descarga final, e as
duas parcelas aparecem separadas: `[writebacks N + descarga final M]`.

**Exemplo (C3, 64 B, bloco 16 B, 1 via).** O gabarito tem as duas saídas no mesmo arquivo,
separadas por uma linha de 70 sinais de igual. Em WB, os acessos 4, 7 e 9 expulsam blocos
modificados e mostram `(writeback)`; o resumo fecha em 4 escritas de 16 B = 64 B
(`writebacks 3 + descarga final 1`). Em WT, o mesmo traço tem os mesmos acertos e faltas, mas
fecha em 6 escritas de 4 B = 24 B, uma por `W` do traço, sem nenhum writeback.

## 5. Classificação das faltas

Arquivo: `cache.py`, classe `ClassificadorFaltas`; chamada em `simulacao.simular`.

O classificador é uma segunda cache, **totalmente associativa LRU**, com a mesma capacidade e o
mesmo bloco da cache configurada. Ela guarda:

- `blocos_vistos`: todo bloco já acessado no traço;
- `ordem_lru`: os blocos residentes, do menos para o mais recentemente usado, com no máximo
  `capacidade / bloco` blocos.

Ela recebe **todos** os acessos, na mesma ordem: um acerto da cache configurada chama
`registrar_acerto` (só atualiza o LRU auxiliar) e uma falta chama `classificar`, que decide o
tipo **antes** de atualizar:

| Situação | Tipo |
|---|---|
| bloco nunca visto no traço | compulsória |
| já visto e presente na cache totalmente associativa | conflito |
| já visto e ausente também na totalmente associativa | capacidade |

O bloco é identificado pelo endereço do bloco (`endereço − offset`), que não depende do número
de conjuntos. A auxiliar precisa receber também os acertos: se não recebesse, a ordem do LRU
dela ficaria diferente da real e algumas faltas de conflito seriam contadas como capacidade.

**Exemplo (C4: 64 B, bloco 16 B, 1 via, 4 blocos).**

- Acesso 3 (`0x10000000`): o bloco foi expulso no acesso 2 por `0x10000040` (mesmo índice 0),
  mas ainda está na auxiliar, que tem 4 blocos e só viu 2. É **conflito**.
- Acesso 8 (`0x10000040`): depois dos acessos 4–7 a auxiliar guarda `0x10000010`, `0x10000020`,
  `0x10000030` e `0x10000050`; `0x10000040` saiu dela por LRU. Faltaria até numa cache
  totalmente associativa do mesmo tamanho: **capacidade**.
- Acesso 9 (`0x10000010`): mesmo raciocínio, também **capacidade**.

## 6. Saída

Arquivo: `formatacao.py`, função `formatar_saida`.

```
CONFIGURACAO  capacidade=256 B  bloco=16 B  vias=1  conjuntos=16  escrita=WB
CAMPOS        rotulo=24 bits  indice=4 bits  offset=4 bits

   9  R 0x10000240  rot=0x100002  idx=4   off=0   FALTA  compulsoria expulsa 0x10000040
  17  R 0x10000000  rot=0x100000  idx=0   off=0   ACERTO

acessos ............. 64
acertos ............. 24
faltas .............. 40  (compulsorias 16, conflito 24, capacidade 0)
taxa de acerto ...... 37.50%
blocos lidos da mem.  40  (640 B)
escritas na memoria  0  (0 B)  [writebacks 0 + descarga final 0]
```

Cada linha de acesso traz: número, operação, endereço, rótulo, índice, offset, `ACERTO` ou
`FALTA` com o tipo e, quando há, o bloco expulso e `(writeback)`. O resumo traz todos os campos
pedidos no enunciado. O formato reproduz byte a byte os quatro gabaritos de `docs/calibracao/`.

## 7. Do simulador ao relatório

```
calibrar.py ──> experimentos.py ──> tabelas.py ──> montar_relatorio.py
  C1–C4         36 casos            tabelas.md      relatorio.md
  4/4 iguais    saida.txt           (dos JSON)      (template + tabelas
                resumo.json                          + apêndice de comandos)
                comandos.txt
```

| Script | O que faz |
|---|---|
| `calibrar.py` | Roda C1, C2, C3 (WB e WT) e C4 e compara byte a byte com os gabaritos. Mostra o diff e o primeiro byte diferente quando falha. |
| `experimentos.py` | Confere que a folha de previsões está versionada no git, roda a calibração, gera o traço modificado do E3 e executa os 33 casos de E1–E6 e os 3 do desafio. Com `--repetir`, executa cada caso duas vezes e falha se as saídas diferirem. |
| `tabelas.py` | Gera as tabelas em Markdown a partir de `resumos.json`. Nenhum número é digitado à mão. |
| `montar_relatorio.py` | Injeta as tabelas e o apêndice de comandos em `relatorio.template.md` e grava `relatorio.md`. |
| `verificar_desafio.py` | Confere as três condições do desafio e termina com código diferente de zero se alguma falhar. |
| `consultar_acessos.py` | Mostra acessos específicos da saída de um caso, para citar nas justificativas. |
| `mapa_conjuntos.py` | Mostra quais blocos e endereços caem em cada conjunto numa configuração. |
| `auditar.py` | Clona o commit atual num diretório temporário, apaga os resultados e refaz tudo; confere que o regenerado é idêntico ao versionado. |

**Onde editar o relatório.** O texto fica em `docs/relatorio/relatorio.template.md`; as tabelas
entram nos marcadores `{{TABELA_...}}` e o apêndice em `{{APENDICE_COMANDOS}}`. Depois de
editar o template, rode `python3 montar_relatorio.py`. Não edite `relatorio.md` diretamente: a
próxima geração apaga a edição, e a auditoria acusa a diferença.

## 8. Testes

`python3 -m unittest discover -v` roda 60 testes. Os testes executam o simulador como processo
separado, do mesmo jeito que o professor vai executar.

| Arquivo | O que cobre |
|---|---|
| `test_parametros.py` | Parâmetros impossíveis recusados com código de erro e mensagem. |
| `test_traco.py` | Comentários, CRLF, linhas inválidas e erro com número da linha. |
| `test_mapeamento_direto.py` | Divisão do endereço, bit de validade, expulsão no mesmo índice e determinismo. |
| `test_associatividade_lru.py` | Vítima LRU, acerto no acesso 5 do C2 (distingue de FIFO), independência dos conjuntos, 2 a 16 vias. |
| `test_politicas_escrita.py` | Write-allocate, bit D, writeback na expulsão, descarga final em vários conjuntos, contagem do WT. |
| `test_classificacao_faltas.py` | LRU auxiliar atualizado em acertos e faltas, acessos 8 e 9 do C4, soma dos contadores. |
| `test_calibracao_c1.py`, `test_calibracao_c2_c4.py` | Testes de ouro: saída idêntica byte a byte aos gabaritos C1–C4. |
| `test_comando_calibracao.py` | Comando `calibrar.py`: sucesso, divergência com diff, erros, independência do diretório atual. |
| `test_ferramentas_analise.py` | Consulta por número, mapa de conjuntos, coluna derivada do E2 e tabelas iguais às versionadas. |
