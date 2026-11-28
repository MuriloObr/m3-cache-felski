#!/usr/bin/env python3
"""Gera as tabelas Markdown do relatorio a partir dos resumos JSON.

As tabelas sao derivadas de resultados/experimentos/resumos.json; nenhum numero
e digitado a mao. A saida fica em resultados/tabelas/tabelas.md.

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

import json
from pathlib import Path

from parametros import TAMANHO_PALAVRA


RAIZ = Path(__file__).resolve().parent
RESUMOS = RAIZ / "resultados" / "experimentos" / "resumos.json"
SAIDA = RAIZ / "resultados" / "tabelas" / "tabelas.md"


def formatar_taxa(valor):
    return f"{valor:.2f}%".replace(".", ",")


def formatar_razao(valor):
    return f"{valor:.2f}".replace(".", ",")


def bytes_usados(item):
    """Bytes que o programa realmente leu: cada acesso le uma palavra."""
    return item["acessos"] * TAMANHO_PALAVRA


def razao_trazidos_por_usado(item):
    """Bytes trazidos da memoria para cada byte lido pelo programa."""
    return item["bytes_lidos"] / bytes_usados(item)


def carregar_resumos():
    dados = json.loads(RESUMOS.read_text(encoding="utf-8"))
    return {item["id"]: item for item in dados}


def tabela_blocos(dados, experimento, derivada=False):
    """Tabela de E1/E2; com derivada=True acrescenta bytes trazidos por byte usado."""
    cabecalho = (
        "| Bloco (B) | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. "
        "| Bytes lidos |"
    )
    separador = "|---:|---:|---:|---:|---:|---:|---:|"
    if derivada:
        cabecalho += " Bytes lidos por byte usado |"
        separador += "---:|"
    linhas = [cabecalho, separador]
    for bloco in (4, 8, 16, 32, 64):
        item = dados[f"{experimento}_bloco_{bloco:02d}"]
        linha = (
            f"| {bloco} | {item['acertos']} | {formatar_taxa(item['taxa_acerto'])} | "
            f"{item['compulsorias']} | {item['conflitos']} | {item['capacidades']} | "
            f"{item['bytes_lidos']} |"
        )
        if derivada:
            linha += f" {formatar_razao(razao_trazidos_por_usado(item))} |"
        linhas.append(linha)
    return "\n".join(linhas)


def tabela_vias(dados, prefixo, extra_modificado=False):
    linhas = [
        "| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for vias in (1, 2, 4, 16):
        item = dados[f"{prefixo}_vias_{vias:02d}"]
        linhas.append(
            f"| {vias} | {item['acertos']} | {formatar_taxa(item['taxa_acerto'])} | "
            f"{item['compulsorias']} | {item['conflitos']} | {item['capacidades']} |"
        )
    if extra_modificado:
        item = dados[f"{prefixo}_vias_01_modificado"]
        linhas.append(
            f"| 1 (2º vetor +128 B) | {item['acertos']} | "
            f"{formatar_taxa(item['taxa_acerto'])} | {item['compulsorias']} | "
            f"{item['conflitos']} | {item['capacidades']} |"
        )
    return "\n".join(linhas)


def tabela_e6(dados, traco):
    linhas = [
        "| Política | Acertos | Taxa | Compuls. | Conflito | Capac. | "
        "Bytes lidos | Escritas | Bytes escritos | Writebacks | Descarga final |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for politica in ("WT", "WB"):
        item = dados[f"E6_{traco}_{politica}"]
        linhas.append(
            f"| {politica} | {item['acertos']} | "
            f"{formatar_taxa(item['taxa_acerto'])} | {item['compulsorias']} | "
            f"{item['conflitos']} | {item['capacidades']} | {item['bytes_lidos']} | "
            f"{item['escritas']} | {item['bytes_escritos']} | "
            f"{item['writebacks']} | {item['descarga_final']} |"
        )
    return "\n".join(linhas)


def tabela_desafio(dados):
    linhas = [
        "| Vias | Acertos | Taxa de acerto | Compuls. | Conflito | Capac. |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for vias in (1, 2, 4):
        item = dados[f"DESAFIO_vias_{vias:02d}"]
        linhas.append(
            f"| {vias} | {item['acertos']} | {formatar_taxa(item['taxa_acerto'])} | "
            f"{item['compulsorias']} | {item['conflitos']} | {item['capacidades']} |"
        )
    return "\n".join(linhas)


def montar_tabelas(dados):
    blocos = [
        ("## E1 — varredura", tabela_blocos(dados, "E1")),
        ("## E2 — registros", tabela_blocos(dados, "E2", derivada=True)),
        ("## E3 — dois vetores", tabela_vias(dados, "E3", extra_modificado=True)),
        ("## E4 — varredura", tabela_vias(dados, "E4")),
        ("## E5 — laço de 80 palavras", tabela_vias(dados, "E5_laco_80")),
        ("## E5 — laço de 60 palavras", tabela_vias(dados, "E5_laco_60")),
        ("## E6 — acumulador", tabela_e6(dados, "acumulador")),
        ("## E6 — cópia", tabela_e6(dados, "copia")),
        ("## E6 — escritas esparsas", tabela_e6(dados, "esparsa")),
        ("## Desafio", tabela_desafio(dados)),
    ]
    return "\n\n".join(f"{titulo}\n\n{tabela}" for titulo, tabela in blocos)


def principal():
    if not RESUMOS.exists():
        print(
            f"ERRO: {RESUMOS.relative_to(RAIZ)} nao existe; rode experimentos.py"
        )
        return 1
    dados = carregar_resumos()
    texto = montar_tabelas(dados) + "\n"
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(texto, encoding="utf-8")
    print(texto, end="")
    print(f"\nTabelas salvas em {SAIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
