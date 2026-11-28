#!/usr/bin/env python3
"""Auditoria de reprodutibilidade do pacote final.

Clona o commit atual (HEAD) num diretorio temporario, apaga tudo o que e
gerado (resultados/ e docs/relatorio/relatorio.md) e refaz, nesta ordem:
calibracao, 36 casos de E1-E6 e do desafio (cada um duas vezes), tabelas,
relatorio, verificador do desafio, suite de testes e, por fim, a calibracao de
novo. Depois confere que os arquivos regenerados sao identicos aos versionados
e que o relatorio cumpre a estrutura exigida.

Alteracoes ainda nao commitadas nao entram na auditoria: o que se audita e o
que sera entregue. Termina com codigo 0 somente se todos os itens passarem.

Uso:
  python3 auditar.py            # audita o HEAD
  python3 auditar.py --manter   # nao apaga o clone temporario ao final

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
RELATORIO = Path("docs/relatorio/relatorio.md")
TABELAS = Path("resultados/tabelas/tabelas.md")
RESUMOS = Path("resultados/experimentos/resumos.json")
COMANDOS = Path("resultados/experimentos/comandos.txt")
FOLHA = Path("docs/relatorio/folha-de-previsoes.md")
AUTORES = ("Murilo", "Pedro", "Paulo")
ARQUIVOS_COM_AUTORES = (Path("README.md"), Path("simulador.py"), RELATORIO)
SECOES = ("E1", "E2", "E3", "E4", "E5", "E6", "Desafio")
PARTES = ("Previsão", "Medição", "Justificativa", "Conciliação")
CASOS_EXPERIMENTOS = 33
CASOS_DESAFIO = 3
TAG_PREVISOES = "previsoes-v1"


class Auditoria:
    def __init__(self):
        self.itens = []

    def registrar(self, aprovado, descricao, detalhe=""):
        self.itens.append((aprovado, descricao, detalhe))
        marca = "OK   " if aprovado is True else (
            "AVISO" if aprovado is None else "FALHA"
        )
        print(f"[{marca}] {descricao}")
        if detalhe:
            for linha in detalhe.rstrip().splitlines():
                print(f"        {linha}")

    @property
    def aprovada(self):
        return all(aprovado is not False for aprovado, _, _ in self.itens)


def git(*argumentos, cwd=RAIZ):
    return subprocess.run(
        ["git", *argumentos], cwd=cwd, capture_output=True, text=True
    )


def executar(projeto, *argumentos):
    ambiente = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [sys.executable, *argumentos],
        cwd=projeto,
        capture_output=True,
        text=True,
        env=ambiente,
    )


def ultimas_linhas(texto, quantidade=8):
    return "\n".join(texto.strip().splitlines()[-quantidade:])


def etapa(auditoria, projeto, descricao, *argumentos, esperado=None):
    resultado = executar(projeto, *argumentos)
    aprovado = resultado.returncode == 0 and (
        esperado is None or esperado in resultado.stdout
    )
    detalhe = "" if aprovado else ultimas_linhas(
        resultado.stdout + "\n" + resultado.stderr
    )
    auditoria.registrar(aprovado, descricao, detalhe)
    return aprovado


def conferir_casos(auditoria, projeto):
    resumos = json.loads((projeto / RESUMOS).read_text(encoding="utf-8"))
    desafio = [item for item in resumos if item["experimento"] == "DESAFIO"]
    experimentos = [item for item in resumos if item["experimento"] != "DESAFIO"]
    comandos = (projeto / COMANDOS).read_text(encoding="utf-8").splitlines()
    faltando = [
        item["id"] for item in resumos
        if not (projeto / item["arquivo_saida"]).is_file()
        or not (projeto / item["arquivo_saida"]).with_name("resumo.json").is_file()
    ]
    aprovado = (
        len(experimentos) == CASOS_EXPERIMENTOS
        and len(desafio) == CASOS_DESAFIO
        and len(comandos) == len(resumos)
        and not faltando
    )
    auditoria.registrar(
        aprovado,
        f"(4) {len(experimentos)} casos de E1-E6 + {len(desafio)} do desafio "
        f"regenerados, com saida bruta, JSON e {len(comandos)} comandos registrados",
        "" if aprovado else (
            f"esperado {CASOS_EXPERIMENTOS} + {CASOS_DESAFIO}; "
            f"sem arquivos: {', '.join(faltando) or 'nenhum'}"
        ),
    )


def conferir_identico_ao_versionado(auditoria, projeto):
    status = git("status", "--porcelain", "--untracked-files=all", cwd=projeto)
    diferencas = status.stdout.rstrip()
    auditoria.registrar(
        status.returncode == 0 and not diferencas,
        "(4)(5) arquivos regenerados identicos aos versionados "
        "(saidas, JSON, comandos, tabelas e relatorio)",
        diferencas[:2000],
    )


def blocos_de_tabela(texto):
    """Sequencias de linhas Markdown que comecam com '|'."""
    blocos, atual = [], []
    for linha in texto.splitlines():
        if linha.startswith("|"):
            atual.append(linha)
        elif atual:
            blocos.append("\n".join(atual))
            atual = []
    if atual:
        blocos.append("\n".join(atual))
    return blocos


def conferir_tabelas_no_relatorio(auditoria, projeto):
    tabelas = blocos_de_tabela((projeto / TABELAS).read_text(encoding="utf-8"))
    relatorio = (projeto / RELATORIO).read_text(encoding="utf-8")
    ausentes = [tabela.splitlines()[0] for tabela in tabelas if tabela not in relatorio]
    auditoria.registrar(
        bool(tabelas) and not ausentes,
        f"(5)(6) as {len(tabelas)} tabelas medidas do relatorio sao as geradas "
        "dos JSON, sem transcricao manual",
        "\n".join(f"ausente: {cabecalho}" for cabecalho in ausentes),
    )
    sobra = "{{" in relatorio
    auditoria.registrar(
        not sobra, "(6) nenhum marcador do template ficou sem substituicao"
    )


def conferir_autores(auditoria, projeto):
    faltas = []
    for arquivo in ARQUIVOS_COM_AUTORES:
        texto = (projeto / arquivo).read_text(encoding="utf-8")
        ausentes = [nome for nome in AUTORES if nome not in texto]
        if ausentes:
            faltas.append(f"{arquivo}: falta {', '.join(ausentes)}")
    auditoria.registrar(
        not faltas,
        "(1) autores identificados no codigo e no relatorio "
        f"({', '.join(map(str, ARQUIVOS_COM_AUTORES))})",
        "\n".join(faltas),
    )


def conferir_apendice(auditoria, projeto):
    relatorio = (projeto / RELATORIO).read_text(encoding="utf-8")
    resumos = json.loads((projeto / RESUMOS).read_text(encoding="utf-8"))
    ausentes = [
        item["id"] for item in resumos
        if f"{item['comando']} > {item['arquivo_saida']}" not in relatorio
    ]
    calibracao = len(re.findall(r"--traco docs/calibracao/C\d_", relatorio))
    geradores = all(
        comando in relatorio
        for comando in ("python3 tabelas.py", "python3 montar_relatorio.py")
    )
    aprovado = not ausentes and calibracao >= 5 and geradores
    auditoria.registrar(
        aprovado,
        f"(2) apendice com os comandos exatos: {calibracao} de calibracao, "
        f"{len(resumos) - len(ausentes)} de {len(resumos)} casos e geracao das tabelas",
        "" if aprovado else f"casos sem comando no apendice: {', '.join(ausentes)}",
    )


def conferir_estrutura(auditoria, projeto):
    relatorio = (projeto / RELATORIO).read_text(encoding="utf-8")
    secoes = re.split(r"^## ", relatorio, flags=re.MULTILINE)
    problemas = []
    for nome in SECOES:
        corpo = next((s for s in secoes if s.startswith(nome)), None)
        if corpo is None:
            problemas.append(f"secao '## {nome}' ausente")
            continue
        encontradas = re.findall(r"^### (.+?)\s*$", corpo, flags=re.MULTILINE)
        if tuple(encontradas) != PARTES:
            problemas.append(
                f"{nome}: {' > '.join(encontradas) or 'sem subsecoes'}"
            )
    auditoria.registrar(
        not problemas,
        "(7) relatorio em portugues com Previsao, Medicao, Justificativa e "
        "Conciliacao, nesta ordem, em E1-E6 e no desafio",
        "\n".join(problemas),
    )


def primeiro_commit(caminho, cwd):
    resultado = git(
        "log", "--diff-filter=A", "--format=%H", "--", str(caminho), cwd=cwd
    )
    linhas = resultado.stdout.split()
    return linhas[-1] if linhas else None


def conferir_folha(auditoria, projeto):
    folha = primeiro_commit(FOLHA, projeto)
    execucao = primeiro_commit(RESUMOS, projeto)
    if git("rev-parse", "--is-shallow-repository", cwd=projeto).stdout.strip() == "true":
        auditoria.registrar(
            None,
            "folha de previsoes antes das execucoes: historico raso, nao verificado",
        )
    elif not folha or not execucao:
        auditoria.registrar(
            False,
            "folha de previsoes e resultados devem estar versionados",
        )
    else:
        antes = folha != execucao and git(
            "merge-base", "--is-ancestor", folha, execucao, cwd=projeto
        ).returncode == 0
        auditoria.registrar(
            antes,
            f"folha de previsoes versionada ({folha[:7]}) antes do primeiro "
            f"commit com resultados ({execucao[:7]})",
        )

    relatorio = (projeto / RELATORIO).read_text(encoding="utf-8")
    if TAG_PREVISOES in relatorio:
        existe = git(
            "rev-parse", "-q", "--verify", f"refs/tags/{TAG_PREVISOES}"
        ).returncode == 0
        auditoria.registrar(
            True if existe else None,
            f"tag {TAG_PREVISOES} citada no relatorio "
            + ("existe" if existe else "nao existe neste repositorio"),
            "" if existe else (
                f"crie e publique: git tag {TAG_PREVISOES} "
                f"{(folha or '<commit da folha>')[:7]} && "
                f"git push origin {TAG_PREVISOES}"
            ),
        )


def principal(argumentos=None):
    analisador = argparse.ArgumentParser(
        description="Reproduz o pacote num clone limpo e compara com o versionado."
    )
    analisador.add_argument(
        "--manter",
        action="store_true",
        help="nao apaga o clone temporario ao final",
    )
    opcoes = analisador.parse_args(argumentos)

    if git("rev-parse", "--is-inside-work-tree").returncode != 0:
        print("ERRO: auditar.py precisa rodar dentro do repositorio git", file=sys.stderr)
        return 1

    pendentes = git("status", "--porcelain").stdout.strip()
    commit = git("rev-parse", "--short", "HEAD").stdout.strip()
    print(f"Auditoria do commit {commit} num clone limpo")
    if pendentes:
        print("Atencao: ha alteracoes nao commitadas; elas NAO entram na auditoria.")
    print()

    temporario = Path(tempfile.mkdtemp(prefix="auditoria-cache-"))
    projeto = temporario / "projeto"
    auditoria = Auditoria()
    try:
        clone = git("clone", "--quiet", "--no-hardlinks", str(RAIZ), str(projeto))
        if clone.returncode != 0:
            print(f"ERRO ao clonar: {clone.stderr}", file=sys.stderr)
            return 1

        shutil.rmtree(projeto / "resultados", ignore_errors=True)
        (projeto / RELATORIO).unlink(missing_ok=True)
        auditoria.registrar(
            True, "ambiente limpo: resultados/ e relatorio.md apagados no clone"
        )

        etapas = (
            ("(3) calibracao inicial: C1-C4 com diff vazio",
             ("calibrar.py",), "4 de 4"),
            ("(4) runner: 36 casos executados duas vezes com saida identica",
             ("experimentos.py", "--repetir"), None),
            ("(5) tabelas regeneradas a partir dos JSON",
             ("tabelas.py",), None),
            ("(5) relatorio montado a partir do template",
             ("montar_relatorio.py",), None),
            ("desafio: tres condicoes atendidas",
             ("verificar_desafio.py",), "Desafio aprovado"),
            ("suite de testes completa",
             ("-m", "unittest", "discover"), None),
        )
        for descricao, argumentos_etapa, esperado in etapas:
            if not etapa(auditoria, projeto, descricao, *argumentos_etapa,
                         esperado=esperado):
                break
        else:
            conferir_casos(auditoria, projeto)
            conferir_identico_ao_versionado(auditoria, projeto)
            conferir_tabelas_no_relatorio(auditoria, projeto)
            conferir_apendice(auditoria, projeto)
            conferir_autores(auditoria, projeto)
            conferir_estrutura(auditoria, projeto)
            conferir_folha(auditoria, projeto)
            etapa(auditoria, projeto,
                  "(8) calibracao final: C1-C4 continua com diff vazio",
                  "calibrar.py", esperado="4 de 4")
    finally:
        if opcoes.manter:
            print(f"\nClone mantido em {projeto}")
        else:
            shutil.rmtree(temporario, ignore_errors=True)

    falhas = sum(1 for aprovado, _, _ in auditoria.itens if aprovado is False)
    avisos = sum(1 for aprovado, _, _ in auditoria.itens if aprovado is None)
    print()
    if auditoria.aprovada:
        print(f"Auditoria aprovada ({avisos} aviso(s)).")
        return 0
    print(f"Auditoria reprovada: {falhas} falha(s), {avisos} aviso(s).")
    return 1


if __name__ == "__main__":
    raise SystemExit(principal())
