#!/usr/bin/env python3
"""Imprime acessos especificos de uma saida bruta, prontos para citar.

Le resultados/experimentos/<caso>/saida.txt (ou um arquivo de saida passado
pelo caminho) e mostra o cabecalho da configuracao e apenas os acessos pedidos.
Nao executa o simulador e nao altera nenhum resultado.

Exemplos:
  python3 consultar_acessos.py E2_bloco_16 2 9 18 25
  python3 consultar_acessos.py E5_laco_80_vias_01 81-84 145
  python3 consultar_acessos.py E6_copia_WB 66 --resumo

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
SAIDAS = RAIZ / "resultados" / "experimentos"

LINHA_ACESSO = re.compile(r"^\s*(\d+)\s+[RW]\s+0x[0-9A-Fa-f]+\s")


class ErroConsulta(ValueError):
    """Caso inexistente, saida malformada ou acesso fora do intervalo."""


def localizar_saida(caso):
    """Aceita o id do caso (ex.: E2_bloco_16) ou o caminho de um saida.txt."""
    pasta = SAIDAS / caso / "saida.txt"
    if pasta.is_file():
        return pasta
    caminho = Path(caso)
    if caminho.is_file():
        return caminho
    disponiveis = sorted(
        item.name for item in SAIDAS.iterdir()
        if (item / "saida.txt").is_file()
    ) if SAIDAS.is_dir() else []
    sugestao = ""
    if disponiveis:
        sugestao = "; casos disponiveis: " + ", ".join(disponiveis)
    raise ErroConsulta(f"caso '{caso}' nao encontrado{sugestao}")


def interpretar_numeros(especificacoes):
    """Converte '5', '81-84' e '2,9' numa lista ordenada e sem repeticao."""
    numeros = set()
    for especificacao in especificacoes:
        for parte in especificacao.split(","):
            parte = parte.strip()
            if not parte:
                continue
            casamento = re.fullmatch(r"(\d+)(?:-(\d+))?", parte)
            if not casamento:
                raise ErroConsulta(
                    f"numero de acesso invalido: '{parte}' "
                    "(use 5, 81-84 ou 2,9)"
                )
            inicio = int(casamento.group(1))
            fim = int(casamento.group(2) or inicio)
            if inicio < 1 or fim < inicio:
                raise ErroConsulta(f"intervalo invalido: '{parte}'")
            numeros.update(range(inicio, fim + 1))
    return sorted(numeros)


def ler_saida(caminho):
    """Separa cabecalho, linhas por acesso (indexadas pelo numero) e resumo."""
    cabecalho = []
    acessos = {}
    resumo = []
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        casamento = LINHA_ACESSO.match(linha)
        if casamento:
            acessos[int(casamento.group(1))] = linha
        elif linha.startswith(("CONFIGURACAO", "CAMPOS")):
            cabecalho.append(linha)
        elif acessos and linha.strip():
            resumo.append(linha)
    if not acessos:
        raise ErroConsulta(f"{caminho} nao tem linhas de acesso")
    return cabecalho, acessos, resumo


def consultar(caso, especificacoes, incluir_resumo=False):
    caminho = localizar_saida(caso)
    cabecalho, acessos, resumo = ler_saida(caminho)
    numeros = interpretar_numeros(especificacoes)
    if not numeros and not incluir_resumo:
        raise ErroConsulta("informe ao menos um numero de acesso ou --resumo")

    fora = [numero for numero in numeros if numero not in acessos]
    if fora:
        raise ErroConsulta(
            f"acessos fora da saida ({len(acessos)} acessos): "
            + ", ".join(map(str, fora))
        )

    try:
        origem = caminho.resolve().relative_to(RAIZ)
    except ValueError:
        origem = caminho
    linhas = [f"# {origem}", *cabecalho, ""]
    anterior = None
    for numero in numeros:
        if anterior is not None and numero != anterior + 1:
            linhas.append("   ...")
        linhas.append(acessos[numero])
        anterior = numero
    if incluir_resumo:
        if numeros:
            linhas.append("")
        linhas.extend(resumo)
    return "\n".join(linhas) + "\n"


def principal(argumentos=None):
    analisador = argparse.ArgumentParser(
        description=(
            "Mostra acessos especificos da saida bruta de um caso, para citar "
            "no relatorio."
        )
    )
    analisador.add_argument(
        "caso",
        help="id do caso (ex.: E2_bloco_16) ou caminho de um saida.txt",
    )
    analisador.add_argument(
        "acessos",
        nargs="*",
        help="numeros de acesso: 5, 81-84 ou 2,9",
    )
    analisador.add_argument(
        "--resumo",
        action="store_true",
        help="inclui o resumo final da saida",
    )
    opcoes = analisador.parse_args(argumentos)

    try:
        texto = consultar(opcoes.caso, opcoes.acessos, opcoes.resumo)
    except (ErroConsulta, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
    sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
