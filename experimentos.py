#!/usr/bin/env python3
"""Runner dos experimentos E1-E6 e do desafio.

Executa a matriz fixa de 33 casos de E1-E6 mais os 3 casos do desafio, grava a
saida bruta por acesso, o resumo em JSON e o comando exato de cada caso.

Antes de executar qualquer experimento, o runner confere que a folha de
previsoes esta versionada e roda a calibracao C1-C4.

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
EXPERIMENTOS = RAIZ / "docs" / "experimentos"
DESAFIO = RAIZ / "docs" / "desafio" / "traco_desafio.txt"
SAIDAS = RAIZ / "resultados" / "experimentos"
TRACOS_GERADOS = SAIDAS / "tracos"
E3_MODIFICADO = TRACOS_GERADOS / "E3_dois_vetores_128.txt"
FOLHA = RAIZ / "docs" / "relatorio" / "folha-de-previsoes.md"


def caso(experimento, nome, traco, capacidade, bloco, vias, escrita):
    return {
        "id": f"{experimento}_{nome}",
        "experimento": experimento,
        "nome": nome,
        "traco": traco,
        "capacidade": capacidade,
        "bloco": bloco,
        "vias": vias,
        "escrita": escrita,
    }


def matriz():
    """Os 33 casos de E1-E6 e os 3 casos do desafio."""
    casos = []

    for bloco in (4, 8, 16, 32, 64):
        casos.append(caso(
            "E1", f"bloco_{bloco:02d}",
            EXPERIMENTOS / "E1_varredura.txt", 256, bloco, 1, "WB",
        ))

    for bloco in (4, 8, 16, 32, 64):
        casos.append(caso(
            "E2", f"bloco_{bloco:02d}",
            EXPERIMENTOS / "E2_registros.txt", 256, bloco, 1, "WB",
        ))

    for vias in (1, 2, 4, 16):
        casos.append(caso(
            "E3", f"vias_{vias:02d}",
            EXPERIMENTOS / "E3_dois_vetores.txt", 256, 16, vias, "WB",
        ))
    casos.append(caso(
        "E3", "vias_01_modificado", E3_MODIFICADO, 256, 16, 1, "WB",
    ))

    for vias in (1, 2, 4, 16):
        casos.append(caso(
            "E4", f"vias_{vias:02d}",
            EXPERIMENTOS / "E1_varredura.txt", 256, 16, vias, "WB",
        ))

    for palavras in (80, 60):
        for vias in (1, 2, 4, 16):
            casos.append(caso(
                "E5", f"laco_{palavras}_vias_{vias:02d}",
                EXPERIMENTOS / f"E5_laco_{palavras}.txt", 256, 16, vias, "WB",
            ))

    for traco in ("acumulador", "copia", "esparsa"):
        for escrita in ("WT", "WB"):
            casos.append(caso(
                "E6", f"{traco}_{escrita}",
                EXPERIMENTOS / f"E6_{traco}.txt", 256, 16, 2, escrita,
            ))

    for vias in (1, 2, 4):
        casos.append(caso(
            "DESAFIO", f"vias_{vias:02d}", DESAFIO, 256, 16, vias, "WB",
        ))

    return casos


def gerar_traco_e3_modificado():
    """Segundo vetor do E3 deslocado para +128 B, sem alterar o traco oficial."""
    origem = EXPERIMENTOS / "E3_dois_vetores.txt"
    linhas = [
        "# Traco modificado do E3: segundo vetor 128 B depois do primeiro.",
        "# Gerado por experimentos.py a partir de docs/experimentos/E3_dois_vetores.txt.",
    ]
    for linha in origem.read_text(encoding="utf-8").splitlines():
        texto = linha.strip()
        if not texto or texto.startswith("#"):
            continue
        operacao, endereco = texto.split()
        valor = int(endereco, 16)
        if valor >= 0x10000100:
            valor -= 0x80
        linhas.append(f"{operacao} 0x{valor:08X}")

    TRACOS_GERADOS.mkdir(parents=True, exist_ok=True)
    E3_MODIFICADO.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def verificar_folha_versionada():
    topo = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
    )
    if topo.returncode != 0 or Path(topo.stdout.strip()).resolve() != RAIZ:
        print(
            "AVISO: fora de um repositorio git; checagem da folha de "
            "previsoes ignorada.",
            file=sys.stderr,
        )
        return
    resultado = subprocess.run(
        ["git", "log", "--oneline", "--", str(FOLHA.relative_to(RAIZ))],
        cwd=RAIZ,
        capture_output=True,
        text=True,
    )
    if resultado.returncode != 0:
        raise RuntimeError("nao foi possivel consultar o historico do git")
    if not resultado.stdout.strip():
        raise RuntimeError(
            "a folha de previsoes ainda nao esta versionada; commite "
            "docs/relatorio/folha-de-previsoes.md antes de rodar os experimentos"
        )


def executar_calibracao():
    resultado = subprocess.run(
        [sys.executable, str(RAIZ / "calibrar.py")], cwd=RAIZ
    )
    if resultado.returncode != 0:
        raise RuntimeError("calibracao reprovada; experimentos nao executados")


def montar_comando(caso_atual):
    traco = caso_atual["traco"].relative_to(RAIZ)
    return [
        sys.executable,
        str(RAIZ / "simulador.py"),
        "--traco", str(traco),
        "--capacidade", str(caso_atual["capacidade"]),
        "--bloco", str(caso_atual["bloco"]),
        "--vias", str(caso_atual["vias"]),
        "--escrita", caso_atual["escrita"],
    ]


def comando_texto(caso_atual):
    traco = caso_atual["traco"].relative_to(RAIZ)
    return (
        f"python3 simulador.py --traco {traco} "
        f"--capacidade {caso_atual['capacidade']} "
        f"--bloco {caso_atual['bloco']} "
        f"--vias {caso_atual['vias']} "
        f"--escrita {caso_atual['escrita']}"
    )


def analisar_resumo(saida):
    resumo = {}
    for linha in saida.splitlines():
        casamento = re.match(r"^acessos\s+\.+\s+(\d+)\s*$", linha)
        if casamento:
            resumo["acessos"] = int(casamento.group(1))
            continue
        casamento = re.match(r"^acertos\s+\.+\s+(\d+)\s*$", linha)
        if casamento:
            resumo["acertos"] = int(casamento.group(1))
            continue
        casamento = re.match(
            r"^faltas\s+\.+\s+(\d+)\s+\(compulsorias (\d+), "
            r"conflito (\d+), capacidade (\d+)\)$",
            linha,
        )
        if casamento:
            resumo["faltas"] = int(casamento.group(1))
            resumo["compulsorias"] = int(casamento.group(2))
            resumo["conflitos"] = int(casamento.group(3))
            resumo["capacidades"] = int(casamento.group(4))
            continue
        casamento = re.match(r"^taxa de acerto\s+\.+\s+([0-9.]+)%$", linha)
        if casamento:
            resumo["taxa_acerto"] = float(casamento.group(1))
            continue
        casamento = re.match(
            r"^blocos lidos da mem\.\s+(\d+)\s+\((\d+) B\)$", linha
        )
        if casamento:
            resumo["blocos_lidos"] = int(casamento.group(1))
            resumo["bytes_lidos"] = int(casamento.group(2))
            continue
        casamento = re.match(
            r"^escritas na memoria\s+(\d+)\s+\((\d+) B\)"
            r"(?:\s+\[writebacks (\d+) \+ descarga final (\d+)\])?$",
            linha,
        )
        if casamento:
            resumo["escritas"] = int(casamento.group(1))
            resumo["bytes_escritos"] = int(casamento.group(2))
            resumo["writebacks"] = int(casamento.group(3) or 0)
            resumo["descarga_final"] = int(casamento.group(4) or 0)

    obrigatorios = (
        "acessos", "acertos", "faltas", "compulsorias", "conflitos",
        "capacidades", "taxa_acerto", "blocos_lidos", "bytes_lidos",
        "escritas", "bytes_escritos", "writebacks", "descarga_final",
    )
    faltando = [campo for campo in obrigatorios if campo not in resumo]
    if faltando:
        raise ValueError(f"resumo sem os campos: {', '.join(faltando)}")
    return resumo


def principal(argumentos=None):
    analisador = argparse.ArgumentParser(
        description="Executa a matriz de E1-E6 e do desafio e grava os resultados."
    )
    analisador.add_argument(
        "--repetir",
        action="store_true",
        help="executa cada caso duas vezes e falha se a saida nao for identica",
    )
    opcoes = analisador.parse_args(argumentos)

    try:
        verificar_folha_versionada()
        executar_calibracao()
        gerar_traco_e3_modificado()
    except (OSError, RuntimeError) as erro:
        print(f"ERRO: {erro}", file=sys.stderr)
        return 1

    casos = matriz()
    SAIDAS.mkdir(parents=True, exist_ok=True)
    resumos = []
    comandos = []

    for caso_atual in casos:
        comando = montar_comando(caso_atual)
        resultado = subprocess.run(
            comando, cwd=RAIZ, capture_output=True, text=True
        )
        if resultado.returncode != 0:
            print(
                f"ERRO {caso_atual['id']}: {resultado.stderr}",
                file=sys.stderr,
            )
            return 1

        saida = resultado.stdout
        if opcoes.repetir:
            segunda = subprocess.run(
                comando, cwd=RAIZ, capture_output=True, text=True
            )
            if segunda.returncode != 0 or segunda.stdout != saida:
                print(
                    f"ERRO {caso_atual['id']}: saida nao deterministica",
                    file=sys.stderr,
                )
                return 1

        try:
            resumo = analisar_resumo(saida)
        except ValueError as erro:
            print(f"ERRO {caso_atual['id']}: {erro}", file=sys.stderr)
            return 1

        pasta = SAIDAS / caso_atual["id"]
        pasta.mkdir(parents=True, exist_ok=True)
        arquivo_saida = pasta / "saida.txt"
        arquivo_saida.write_text(saida, encoding="utf-8")

        registro = {
            "id": caso_atual["id"],
            "experimento": caso_atual["experimento"],
            "nome": caso_atual["nome"],
            "traco": str(caso_atual["traco"].relative_to(RAIZ)),
            "capacidade": caso_atual["capacidade"],
            "bloco": caso_atual["bloco"],
            "vias": caso_atual["vias"],
            "escrita": caso_atual["escrita"],
            **resumo,
            "arquivo_saida": str(arquivo_saida.relative_to(RAIZ)),
            "comando": comando_texto(caso_atual),
        }
        (pasta / "resumo.json").write_text(
            json.dumps(registro, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        resumos.append(registro)
        comandos.append(
            f"{caso_atual['id']}: {comando_texto(caso_atual)} "
            f"> {arquivo_saida.relative_to(RAIZ)}"
        )
        print(
            f"OK {caso_atual['id']}: {resumo['acertos']}/{resumo['acessos']} "
            f"acertos ({resumo['taxa_acerto']:.2f}%)"
        )

    (SAIDAS / "resumos.json").write_text(
        json.dumps(resumos, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (SAIDAS / "comandos.txt").write_text(
        "\n".join(comandos) + "\n", encoding="utf-8"
    )
    print(f"\n{len(resumos)} casos gravados em {SAIDAS.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
