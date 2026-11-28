#!/usr/bin/env python3
"""Verifica as tres condicoes do desafio a partir dos resumos medidos.

Condicoes (capacidade 256 B, bloco 16 B):
  1. a taxa de acerto com 1 via e com 2 vias deve ser a mesma;
  2. essa taxa deve ser no maximo 10%;
  3. a taxa com 4 vias deve ser pelo menos 70%.

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
RESUMOS = RAIZ / "resultados" / "experimentos"


def carregar(vias):
    caminho = RESUMOS / f"DESAFIO_vias_{vias:02d}" / "resumo.json"
    if not caminho.exists():
        raise SystemExit(f"ERRO: {caminho.relative_to(RAIZ)} nao existe; rode experimentos.py")
    return json.loads(caminho.read_text(encoding="utf-8"))


def taxa(item):
    return item["acertos"] / item["acessos"] if item["acessos"] else 0.0


def principal():
    um = carregar(1)
    dois = carregar(2)
    quatro = carregar(4)

    taxa_um = taxa(um)
    taxa_dois = taxa(dois)
    taxa_quatro = taxa(quatro)

    mesma_taxa = um["acertos"] * dois["acessos"] == dois["acertos"] * um["acessos"]
    ate_dez = taxa_um <= 0.10 and taxa_dois <= 0.10
    pelo_menos_setenta = taxa_quatro >= 0.70

    print("Desafio — capacidade 256 B, bloco 16 B")
    print(f"1 via : {um['acertos']}/{um['acessos']} = {taxa_um * 100:.2f}%")
    print(f"2 vias: {dois['acertos']}/{dois['acessos']} = {taxa_dois * 100:.2f}%")
    print(f"4 vias: {quatro['acertos']}/{quatro['acessos']} = {taxa_quatro * 100:.2f}%")
    print()
    print(f"[{'OK' if mesma_taxa else 'FALHA'}] 1 via e 2 vias com a mesma taxa")
    print(f"[{'OK' if ate_dez else 'FALHA'}] 1 e 2 vias com taxa <= 10%")
    print(f"[{'OK' if pelo_menos_setenta else 'FALHA'}] 4 vias com taxa >= 70%")

    if mesma_taxa and ate_dez and pelo_menos_setenta:
        print("\nDesafio aprovado: as tres condicoes foram atendidas.")
        return 0
    print("\nDesafio reprovado.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(principal())
