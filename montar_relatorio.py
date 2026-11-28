#!/usr/bin/env python3
"""Injeta as tabelas geradas no template do relatorio.

As tabelas vem de resultados/experimentos/resumos.json; o template so contem
os marcadores {{TABELA_...}} e o texto da analise. O apendice com os comandos
exatos ({{APENDICE_COMANDOS}}) e gerado a partir da lista de casos de
calibrar.py e dos resumos JSON do runner, sem transcricao manual.

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

from pathlib import Path

from calibrar import CASOS as CASOS_CALIBRACAO
from tabelas import (
    carregar_resumos,
    tabela_blocos,
    tabela_desafio,
    tabela_e6,
    tabela_vias,
)


RAIZ = Path(__file__).resolve().parent
TEMPLATE = RAIZ / "docs" / "relatorio" / "relatorio.template.md"
SAIDA = RAIZ / "docs" / "relatorio" / "relatorio.md"


def comandos_calibracao():
    linhas = []
    for nome, capacidade, bloco, vias, politicas in CASOS_CALIBRACAO:
        for politica in politicas:
            linhas.append(
                f"python3 simulador.py --traco docs/calibracao/{nome}.txt "
                f"--capacidade {capacidade} --bloco {bloco} --vias {vias} "
                f"--escrita {politica}"
            )
    return linhas


def apendice_comandos(dados):
    """Bloco Markdown com os comandos exatos de calibracao, casos e tabelas."""
    casos = list(dados.values())
    experimentos = [item for item in casos if item["experimento"] != "DESAFIO"]
    desafio = [item for item in casos if item["experimento"] == "DESAFIO"]

    partes = [
        "### Comandos exatos",
        "",
        "**Calibração.** `python3 calibrar.py` executa os comandos abaixo e compara cada saída, "
        "byte a byte, com `docs/calibracao/<traço>_esperado.txt` (o C3 junta WB e WT num só "
        "arquivo de resposta).",
        "",
        "```sh",
        *comandos_calibracao(),
        "```",
        "",
        f"**Experimentos E1–E6 ({len(experimentos)} casos) e desafio ({len(desafio)} casos).** "
        "`python3 experimentos.py --repetir` executa cada comando abaixo duas vezes, confere "
        "que as saídas são idênticas e grava a saída bruta indicada. O traço modificado do E3 "
        "é gerado pelo próprio runner antes da execução.",
        "",
        "```sh",
    ]
    experimento_atual = None
    for item in casos:
        if item["experimento"] != experimento_atual:
            experimento_atual = item["experimento"]
            partes.append(f"# {experimento_atual}")
        partes.append(f"{item['comando']} > {item['arquivo_saida']}")
    partes += [
        "```",
        "",
        "**Tabelas, relatório e conferências.**",
        "",
        "```sh",
        "python3 tabelas.py            # resultados/tabelas/tabelas.md",
        "python3 montar_relatorio.py   # docs/relatorio/relatorio.md",
        "python3 verificar_desafio.py  # três condições do desafio",
        "python3 -m unittest discover  # contrato, semântica, calibração e ferramentas",
        "python3 auditar.py            # tudo acima num clone limpo, comparado com o repositório",
        "```",
    ]
    return "\n".join(partes)


def principal():
    dados = carregar_resumos()
    texto = TEMPLATE.read_text(encoding="utf-8")

    substituicoes = {
        "{{TABELA_E1}}": tabela_blocos(dados, "E1"),
        "{{TABELA_E2}}": tabela_blocos(dados, "E2", derivada=True),
        "{{TABELA_E3}}": tabela_vias(dados, "E3", extra_modificado=True),
        "{{TABELA_E4}}": tabela_vias(dados, "E4"),
        "{{TABELA_E5_80}}": tabela_vias(dados, "E5_laco_80"),
        "{{TABELA_E5_60}}": tabela_vias(dados, "E5_laco_60"),
        "{{TABELA_E6_ACUMULADOR}}": tabela_e6(dados, "acumulador"),
        "{{TABELA_E6_COPIA}}": tabela_e6(dados, "copia"),
        "{{TABELA_E6_ESPARSA}}": tabela_e6(dados, "esparsa"),
        "{{TABELA_DESAFIO}}": tabela_desafio(dados),
        "{{APENDICE_COMANDOS}}": apendice_comandos(dados),
    }

    for marcador, tabela in substituicoes.items():
        if marcador not in texto:
            raise SystemExit(f"marcador ausente no template: {marcador}")
        texto = texto.replace(marcador, tabela)

    if "{{" in texto:
        raise SystemExit("sobrou marcador sem substituicao no template")

    SAIDA.write_text(texto, encoding="utf-8")
    print(f"Relatorio gerado em {SAIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
