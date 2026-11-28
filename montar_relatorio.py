#!/usr/bin/env python3
"""Injeta as tabelas geradas no template do relatorio.

As tabelas vem de resultados/experimentos/resumos.json; o template so contem
os marcadores {{TABELA_...}} e o texto da analise.

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

from pathlib import Path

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


def principal():
    dados = carregar_resumos()
    texto = TEMPLATE.read_text(encoding="utf-8")

    substituicoes = {
        "{{TABELA_E1}}": tabela_blocos(dados, "E1"),
        "{{TABELA_E2}}": tabela_blocos(dados, "E2"),
        "{{TABELA_E3}}": tabela_vias(dados, "E3", extra_modificado=True),
        "{{TABELA_E4}}": tabela_vias(dados, "E4"),
        "{{TABELA_E5_80}}": tabela_vias(dados, "E5_laco_80"),
        "{{TABELA_E5_60}}": tabela_vias(dados, "E5_laco_60"),
        "{{TABELA_E6_ACUMULADOR}}": tabela_e6(dados, "acumulador"),
        "{{TABELA_E6_COPIA}}": tabela_e6(dados, "copia"),
        "{{TABELA_E6_ESPARSA}}": tabela_e6(dados, "esparsa"),
        "{{TABELA_DESAFIO}}": tabela_desafio(dados),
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
