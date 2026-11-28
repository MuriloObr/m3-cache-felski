#!/usr/bin/env python3
"""Mapa de conjuntos: quais blocos e enderecos de um traco caem em cada conjunto.

Para uma configuracao (capacidade, bloco, vias), agrupa os acessos do traco por
indice de conjunto e lista, para cada bloco de memoria, os enderecos tocados e
os numeros dos acessos. Conjuntos com mais blocos distintos do que vias sao
destacados. Nao simula a cache nem altera resultados: e uma leitura estatica
do traco. Mais blocos que vias e condicao necessaria para falta de conflito,
mas nao suficiente (numa varredura sem reuso, por exemplo, nao ha conflito);
confirme sempre na saida por acesso.

Exemplos:
  python3 mapa_conjuntos.py --caso E2_bloco_16 --disputados
  python3 mapa_conjuntos.py --traco docs/experimentos/E5_laco_80.txt \\
      --capacidade 256 --bloco 16 --vias 2

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from parametros import Configuracao, ErroParametros
from traco import ErroTraco, ler_traco


RAIZ = Path(__file__).resolve().parent
SAIDAS = RAIZ / "resultados" / "experimentos"
LIMITE_ENDERECOS = 4


class ErroMapa(ValueError):
    """Caso inexistente ou argumentos incompletos."""


def compactar_numeros(numeros):
    """[1, 2, 3, 7, 9, 10] -> '1-3, 7, 9-10'."""
    partes = []
    inicio = anterior = None
    for numero in numeros:
        if inicio is None:
            inicio = anterior = numero
        elif numero == anterior + 1:
            anterior = numero
        else:
            partes.append(_faixa(inicio, anterior))
            inicio = anterior = numero
    if inicio is not None:
        partes.append(_faixa(inicio, anterior))
    return ", ".join(partes)


def _faixa(inicio, fim):
    return str(inicio) if inicio == fim else f"{inicio}-{fim}"


def descrever_enderecos(enderecos):
    ordenados = sorted(enderecos)
    if len(ordenados) <= LIMITE_ENDERECOS:
        return " ".join(f"0x{valor:08X}" for valor in ordenados)
    return (
        f"0x{ordenados[0]:08X}..0x{ordenados[-1]:08X} "
        f"({len(ordenados)} enderecos)"
    )


def montar_mapa(configuracao, acessos):
    """Retorna {indice: {endereco_do_bloco: {'enderecos', 'acessos'}}}.

    Blocos aparecem na ordem do primeiro acesso dentro de cada conjunto.
    """
    mapa = {indice: {} for indice in range(configuracao.conjuntos)}
    for acesso in acessos:
        rotulo, indice, _ = configuracao.decompor(acesso.endereco)
        bloco = configuracao.endereco_do_bloco(rotulo, indice)
        registro = mapa[indice].setdefault(
            bloco, {"enderecos": set(), "acessos": []}
        )
        registro["enderecos"].add(acesso.endereco)
        registro["acessos"].append(acesso.numero)
    return mapa


def formatar_mapa(configuracao, traco, mapa, apenas_disputados=False,
                  conjunto=None):
    vias = configuracao.vias
    linhas = [
        f"MAPA DE CONJUNTOS  traco={traco}",
        f"CONFIGURACAO  capacidade={configuracao.capacidade} B  "
        f"bloco={configuracao.bloco} B  vias={vias}  "
        f"conjuntos={configuracao.conjuntos}",
        f"CAMPOS        rotulo={configuracao.bits_rotulo} bits  "
        f"indice={configuracao.bits_indice} bits  "
        f"offset={configuracao.bits_offset} bits",
    ]

    disputados = []
    vazios = []
    for indice, blocos in mapa.items():
        quantidade = len(blocos)
        if quantidade == 0:
            vazios.append(indice)
            continue
        disputado = quantidade > vias
        if disputado:
            disputados.append(indice)
        if conjunto is not None and indice != conjunto:
            continue
        if apenas_disputados and not disputado:
            continue

        rotulo_blocos = "bloco" if quantidade == 1 else "blocos"
        rotulo_vias = "via" if vias == 1 else "vias"
        situacao = (
            f"{quantidade} {rotulo_blocos} > {vias} {rotulo_vias}"
            if disputado else
            f"{quantidade} {rotulo_blocos}, {vias} {rotulo_vias}"
        )
        linhas.append("")
        linhas.append(f"conjunto {indice}  ({situacao})")
        for bloco, registro in blocos.items():
            linhas.append(
                f"  bloco 0x{bloco:08X}  "
                f"enderecos {descrever_enderecos(registro['enderecos'])}  "
                f"acessos {compactar_numeros(registro['acessos'])}"
            )

    usados = configuracao.conjuntos - len(vazios)
    linhas.append("")
    linhas.append(
        f"conjuntos usados: {usados} de {configuracao.conjuntos}; "
        f"com mais blocos que vias: "
        f"{', '.join(map(str, disputados)) or 'nenhum'}"
    )
    if vazios:
        linhas.append(f"conjuntos vazios: {', '.join(map(str, vazios))}")
    return "\n".join(linhas) + "\n"


def configuracao_do_caso(caso):
    resumo = SAIDAS / caso / "resumo.json"
    if not resumo.is_file():
        raise ErroMapa(f"caso '{caso}' nao encontrado em {SAIDAS.relative_to(RAIZ)}")
    dados = json.loads(resumo.read_text(encoding="utf-8"))
    return dados["traco"], dados["capacidade"], dados["bloco"], dados["vias"]


def principal(argumentos=None):
    analisador = argparse.ArgumentParser(
        description=(
            "Lista, para uma configuracao, quais blocos e enderecos do traco "
            "caem em cada conjunto."
        )
    )
    analisador.add_argument(
        "--caso",
        help="usa traco e configuracao de um caso do runner (ex.: E2_bloco_16)",
    )
    analisador.add_argument("--traco", metavar="ARQUIVO")
    analisador.add_argument("--capacidade", type=int, metavar="BYTES")
    analisador.add_argument("--bloco", type=int, metavar="BYTES")
    analisador.add_argument("--vias", type=int)
    analisador.add_argument(
        "--disputados",
        action="store_true",
        help="mostra apenas conjuntos com mais blocos distintos do que vias",
    )
    analisador.add_argument(
        "--conjunto",
        type=int,
        metavar="N",
        help="mostra apenas o conjunto N",
    )
    opcoes = analisador.parse_args(argumentos)

    try:
        if opcoes.caso:
            traco, capacidade, bloco, vias = configuracao_do_caso(opcoes.caso)
        else:
            faltando = [
                nome for nome in ("traco", "capacidade", "bloco", "vias")
                if getattr(opcoes, nome) is None
            ]
            if faltando:
                raise ErroMapa(
                    "informe --caso ou todos de: "
                    + ", ".join(f"--{nome}" for nome in faltando)
                )
            traco = opcoes.traco
            capacidade, bloco, vias = (
                opcoes.capacidade, opcoes.bloco, opcoes.vias
            )

        # A politica de escrita nao muda o mapeamento; WB so satisfaz a validacao.
        configuracao = Configuracao.criar(capacidade, bloco, vias, "WB")
        if opcoes.conjunto is not None and not (
            0 <= opcoes.conjunto < configuracao.conjuntos
        ):
            raise ErroMapa(
                f"conjunto {opcoes.conjunto} fora do intervalo "
                f"0..{configuracao.conjuntos - 1}"
            )
        caminho = Path(traco)
        if not caminho.is_absolute() and not caminho.exists():
            caminho = RAIZ / traco
        acessos = ler_traco(caminho)
    except (ErroMapa, ErroParametros, ErroTraco) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1

    mapa = montar_mapa(configuracao, acessos)
    sys.stdout.write(
        formatar_mapa(
            configuracao, traco, mapa,
            apenas_disputados=opcoes.disputados,
            conjunto=opcoes.conjunto,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
