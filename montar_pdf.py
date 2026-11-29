#!/usr/bin/env python3
"""Gera os PDFs de entrega a partir dos arquivos versionados.

Dois documentos:

- ``docs/relatorio/relatorio.pdf``: capa (logo, disciplina, professor,
  integrantes e data) seguida do ``relatorio.md`` renderizado.
- ``docs/relatorio/anexo-previsoes-preenchido.pdf``: a folha de previsões do
  enunciado (página 8 do PDF da atividade) preenchida com o conteúdo de
  ``docs/relatorio/folha-de-previsoes.md`` e as linhas de assinatura.

O Markdown é convertido por um subconjunto próprio (títulos, tabelas, listas,
blocos de código e negrito/código em linha) e impresso pelo Chromium headless,
o único motor de PDF disponível no ambiente. Nenhum número é digitado aqui: as
previsões vêm da folha versionada e as tabelas medidas, do relatório gerado.

Uso:
  python3 montar_pdf.py                # gera os dois PDFs
  python3 montar_pdf.py --relatorio    # só o relatório
  python3 montar_pdf.py --anexo        # só o anexo

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
RELATORIO = RAIZ / "docs" / "relatorio" / "relatorio.md"
FOLHA = RAIZ / "docs" / "relatorio" / "folha-de-previsoes.md"
LOGO = RAIZ / "docs" / "relatorio" / "logo-univali.png"
SAIDA_RELATORIO = RAIZ / "docs" / "relatorio" / "relatorio.pdf"
SAIDA_ANEXO = RAIZ / "docs" / "relatorio" / "anexo-previsoes-preenchido.pdf"

DISCIPLINA = "Organização de Computadores"
PROFESSOR = "Thiago Felski Pereira, M.Sc."
INTEGRANTES = "Murilo Obregão, Pedro L. Pereira, Paulo Torres"
DATA = "28/11/2026"

ESTILO = """
@page { size: A4; margin: 18mm 16mm 16mm 16mm; }
* { box-sizing: border-box; }
body {
  font-family: "Liberation Sans", "DejaVu Sans", Arial, sans-serif;
  font-size: 10.5pt; line-height: 1.45; color: #1a1a1a; margin: 0;
}
h1, h2, h3 { color: #0b3d6b; line-height: 1.25; }
h1 { font-size: 18pt; margin: 0 0 6mm; }
h2 { font-size: 14pt; margin: 8mm 0 4mm; page-break-after: avoid; }
h2:first-of-type { margin-top: 0; }
h3 { font-size: 11.5pt; margin: 6mm 0 2mm; page-break-after: avoid; }
p { margin: 0 0 3mm; }
ul, ol { margin: 0 0 3mm 6mm; padding: 0; }
li { margin: 0 0 1.5mm; }
li > ul { margin-top: 1.5mm; }
code {
  font-family: "DejaVu Sans Mono", "Liberation Mono", monospace;
  font-size: 8.8pt; background: #f2f4f7; padding: 0.3mm 1mm; border-radius: 1mm;
  overflow-wrap: break-word;
}
pre {
  background: #f2f4f7; border-left: 1.2mm solid #0b3d6b;
  padding: 3mm 4mm; margin: 0 0 3mm; page-break-inside: avoid;
  white-space: pre-wrap; font-size: 8.8pt; line-height: 1.35;
}
pre code { background: none; padding: 0; }
table {
  border-collapse: collapse; width: 100%; margin: 0 0 4mm;
  font-size: 9.2pt; page-break-inside: avoid;
}
th, td { border: 0.3mm solid #9aa7b4; padding: 1.4mm 2mm; text-align: left; }
th { background: #e6edf4; font-weight: 600; }
td.num, th.num { text-align: right; }
blockquote {
  margin: 0 0 3mm; padding: 2mm 4mm; border-left: 1.2mm solid #c3ccd6;
  color: #3d4a57; background: #f7f9fb;
}
.capa {
  height: 247mm; display: flex; flex-direction: column;
  align-items: center; justify-content: space-between; text-align: center;
  page-break-after: always;
}
.capa img { width: 55mm; margin-top: 22mm; }
.capa .miolo { margin-bottom: 8mm; }
.capa .universidade { font-size: 15pt; font-weight: 700; color: #0b3d6b; letter-spacing: 0.5pt; }
.capa .curso { font-size: 12pt; margin-top: 2mm; }
.capa .professor { font-size: 11pt; margin-top: 2mm; }
.capa .titulo { font-size: 20pt; font-weight: 700; color: #0b3d6b; margin: 14mm 0 4mm; }
.capa .subtitulo { font-size: 11.5pt; color: #3d4a57; }
.capa .integrantes { font-size: 11.5pt; margin-top: 18mm; line-height: 1.7; }
.capa .data { font-size: 11pt; margin-bottom: 6mm; }
.anexo h1 { font-size: 16pt; margin-bottom: 2mm; }
.anexo .cabecalho { font-size: 9.5pt; color: #3d4a57; margin-bottom: 6mm; }
.anexo h2 { page-break-before: auto; font-size: 12pt; margin: 6mm 0 2mm; }
.anexo table { font-size: 9.2pt; margin-bottom: 2mm; }
.anexo .porque { font-size: 9.5pt; margin-bottom: 4mm; }
.anexo .rotulo { font-weight: 600; }
.assinaturas { margin-top: 10mm; page-break-inside: avoid; }
.assinaturas .linha { border-top: 0.3mm solid #333; margin-top: 12mm; padding-top: 1mm; font-size: 9pt; }
"""


def inline(texto: str) -> str:
    """Converte `codigo` e **negrito** em HTML, escapando o resto."""
    saida = []
    for parte in re.split(r"(`[^`]+`)", texto):
        if len(parte) > 1 and parte.startswith("`") and parte.endswith("`"):
            saida.append(f"<code>{html.escape(parte[1:-1])}</code>")
        else:
            saida.append(
                re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(parte))
            )
    return "".join(saida)


def alinhamentos(linha: str) -> list[str]:
    colunas = [c.strip() for c in linha.strip().strip("|").split("|")]
    return ["num" if c.endswith(":") else "" for c in colunas]


def tabela(linhas: list[str]) -> str:
    cabecalho = [c.strip() for c in linhas[0].strip().strip("|").split("|")]
    classes = alinhamentos(linhas[1])
    corpo = [
        [c.strip() for c in linha.strip().strip("|").split("|")]
        for linha in linhas[2:]
    ]
    partes = ["<table>", "<thead><tr>"]
    for indice, celula in enumerate(cabecalho):
        classe = f' class="{classes[indice]}"' if classes[indice] else ""
        partes.append(f"<th{classe}>{inline(celula)}</th>")
    partes.append("</tr></thead><tbody>")
    for linha in corpo:
        partes.append("<tr>")
        for indice, celula in enumerate(linha):
            classe = f' class="{classes[indice]}"' if classes[indice] else ""
            partes.append(f"<td{classe}>{inline(celula)}</td>")
        partes.append("</tr>")
    partes.append("</tbody></table>")
    return "".join(partes)


def markdown(texto: str) -> str:
    """Renderiza o subconjunto de Markdown usado no relatório."""
    linhas = texto.splitlines()
    saida: list[str] = []
    paragrafo: list[str] = []
    itens: list[str] = []
    subitens: list[str] = []
    tipo_lista: str | None = None

    def fechar_paragrafo():
        if paragrafo:
            saida.append(f"<p>{inline(' '.join(paragrafo))}</p>")
            paragrafo.clear()

    def fechar_subitens():
        if subitens:
            itens[-1] += "<ul>" + "".join(f"<li>{s}</li>" for s in subitens) + "</ul>"
            subitens.clear()

    def fechar_lista():
        nonlocal tipo_lista
        fechar_subitens()
        if itens and tipo_lista:
            saida.append(
                f"<{tipo_lista}>"
                + "".join(f"<li>{item}</li>" for item in itens)
                + f"</{tipo_lista}>"
            )
            itens.clear()
            tipo_lista = None

    indice = 0
    while indice < len(linhas):
        linha = linhas[indice]
        if linha.startswith("```"):
            fechar_paragrafo()
            fechar_lista()
            bloco = []
            indice += 1
            while indice < len(linhas) and not linhas[indice].startswith("```"):
                bloco.append(linhas[indice])
                indice += 1
            saida.append(f"<pre><code>{html.escape(chr(10).join(bloco))}</code></pre>")
            indice += 1
            continue
        if linha.startswith("|"):
            fechar_paragrafo()
            fechar_lista()
            grupo = []
            while indice < len(linhas) and linhas[indice].startswith("|"):
                grupo.append(linhas[indice])
                indice += 1
            saida.append(tabela(grupo))
            continue
        if linha.startswith("#"):
            fechar_paragrafo()
            fechar_lista()
            nivel = len(linha) - len(linha.lstrip("#"))
            saida.append(f"<h{nivel}>{inline(linha[nivel:].strip())}</h{nivel}>")
        elif not linha.strip():
            fechar_paragrafo()
            fechar_subitens()
        elif re.match(r"^\d+\.\s", linha):
            fechar_paragrafo()
            fechar_subitens()
            if tipo_lista != "ol":
                fechar_lista()
                tipo_lista = "ol"
            itens.append(inline(re.sub(r"^\d+\.\s+", "", linha)))
        elif re.match(r"^\s+-\s", linha) and itens:
            fechar_paragrafo()
            subitens.append(inline(re.sub(r"^\s+-\s+", "", linha)))
        elif re.match(r"^-\s", linha):
            fechar_paragrafo()
            fechar_subitens()
            if tipo_lista != "ul":
                fechar_lista()
                tipo_lista = "ul"
            itens.append(inline(re.sub(r"^-\s+", "", linha)))
        elif linha.startswith(">"):
            fechar_paragrafo()
            fechar_lista()
            cita = []
            while indice < len(linhas) and linhas[indice].startswith(">"):
                cita.append(linhas[indice].lstrip("> ").strip())
                indice += 1
            saida.append(f"<blockquote>{inline(' '.join(cita))}</blockquote>")
            continue
        elif itens and linha.startswith(" "):
            itens[-1] += " " + inline(linha.strip())
        else:
            fechar_lista()
            paragrafo.append(linha.strip())
        indice += 1
    fechar_paragrafo()
    fechar_lista()
    return "\n".join(saida)


def corpo_relatorio(texto: str) -> str:
    """Remove o cabeçalho (já reproduzido na capa) e renderiza o resto."""
    linhas = texto.splitlines()
    inicio = 0
    for posicao, linha in enumerate(linhas):
        if linha.startswith("## "):
            inicio = posicao
            break
    return markdown("\n".join(linhas[inicio:]))


def pagina(titulo: str, corpo: str, classe: str = "") -> str:
    return (
        "<!DOCTYPE html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
        f"<title>{html.escape(titulo)}</title><style>{ESTILO}</style></head>"
        f"<body class=\"{classe}\">{corpo}</body></html>"
    )


def capa() -> str:
    logo = LOGO.resolve().as_uri()
    nomes = "".join(f"<div>{html.escape(nome.strip())}</div>" for nome in INTEGRANTES.split(","))
    return (
        f'<div class="capa"><img src="{logo}" alt="UNIVALI">'
        '<div class="miolo">'
        '<div class="universidade">UNIVALI</div>'
        f'<div class="curso">{html.escape(DISCIPLINA)}</div>'
        f'<div class="professor">Prof. {html.escape(PROFESSOR)}</div>'
        '<div class="titulo">Relatório de experimentos<br>Simulador de cache</div>'
        '<div class="subtitulo">Calibração C1–C4, experimentos E1–E6 e desafio</div>'
        f'<div class="integrantes">{nomes}</div>'
        "</div>"
        f'<div class="data">{DATA}</div>'
        "</div>"
    )


def html_relatorio() -> str:
    corpo = capa() + corpo_relatorio(RELATORIO.read_text(encoding="utf-8"))
    return pagina("Relatório de experimentos — Simulador de cache", corpo)


def secoes_folha() -> list[dict]:
    """Extrai de folha-de-previsoes.md as seções E1–E6 (tabela e 'Por quê')."""
    texto = FOLHA.read_text(encoding="utf-8")
    secoes = []
    for bloco in re.split(r"^## ", texto, flags=re.MULTILINE)[1:]:
        linhas = bloco.splitlines()
        titulo = linhas[0].strip()
        if not re.match(r"^E[1-6]\b", titulo):
            continue
        tabela_linhas = [l for l in linhas if l.startswith("|")]
        porque = ""
        for posicao, linha in enumerate(linhas):
            if linha.startswith("**Por quê.**"):
                trecho = [linha[len("**Por quê.**"):].strip()]
                for seguinte in linhas[posicao + 1:]:
                    if not seguinte.strip():
                        break
                    trecho.append(seguinte.strip())
                porque = " ".join(trecho)
                break
        secoes.append({"titulo": titulo, "tabela": tabela_linhas, "porque": porque})
    return secoes


def html_anexo() -> str:
    partes = [
        '<div class="anexo">',
        "<h1>Anexo — Folha de previsões</h1>",
        f'<div class="cabecalho">{html.escape(DISCIPLINA)} — Prof. {html.escape(PROFESSOR)}'
        f"<br>Integrantes: {html.escape(INTEGRANTES)}<br>Data: {DATA}</div>",
    ]
    for secao in secoes_folha():
        partes.append(f"<h2>{inline(secao['titulo'])}</h2>")
        if secao["tabela"]:
            partes.append(tabela(secao["tabela"]))
        if secao["porque"]:
            partes.append(
                f'<p class="porque"><span class="rotulo">Por quê:</span> '
                f"{inline(secao['porque'])}</p>"
            )
    partes.append(
        '<div class="assinaturas">'
        '<div class="linha">Murilo Obregão</div>'
        '<div class="linha">Pedro L. Pereira</div>'
        '<div class="linha">Paulo Torres</div>'
        "</div></div>"
    )
    return pagina("Anexo — Folha de previsões (preenchida)", "".join(partes), "anexo")


def imprimir(conteudo: str, destino: Path) -> None:
    navegador = shutil.which("chromium") or shutil.which("chromium-browser")
    if navegador is None:
        raise SystemExit("chromium nao encontrado no PATH")
    with tempfile.TemporaryDirectory(prefix="pdf-cache-") as temporario:
        pagina_html = Path(temporario) / "pagina.html"
        pagina_html.write_text(conteudo, encoding="utf-8")
        comando = [
            navegador,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=5000",
            f"--print-to-pdf={destino}",
            pagina_html.resolve().as_uri(),
        ]
        resultado = subprocess.run(comando, capture_output=True, text=True)
    if resultado.returncode != 0 or not destino.exists():
        sys.stderr.write(resultado.stdout)
        sys.stderr.write(resultado.stderr)
        raise SystemExit(f"falha ao gerar {destino}")
    print(f"PDF gerado em {destino.relative_to(RAIZ)}")


def principal(argumentos=None) -> int:
    analisador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analisador.add_argument("--relatorio", action="store_true", help="gera só o relatório")
    analisador.add_argument("--anexo", action="store_true", help="gera só o anexo")
    opcoes = analisador.parse_args(argumentos)
    ambos = not (opcoes.relatorio or opcoes.anexo)
    if ambos or opcoes.relatorio:
        imprimir(html_relatorio(), SAIDA_RELATORIO)
    if ambos or opcoes.anexo:
        imprimir(html_anexo(), SAIDA_ANEXO)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
