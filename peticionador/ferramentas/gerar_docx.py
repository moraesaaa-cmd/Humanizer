#!/usr/bin/env python3
"""Converte markdown em .docx com formatação jurídica brasileira.

Uso:
    python gerar_docx.py --entrada peca.md --saida peca.docx
    python gerar_docx.py --entrada peca.md --saida peca.docx --titulo "RÉPLICA"

Formatação aplicada:
- Times New Roman 12
- Espaçamento entre linhas: 1.5
- Margens: 3cm esquerda/superior, 2cm direita/inferior (ABNT)
- Parágrafos com recuo de primeira linha 1.25cm
- Títulos em negrito centralizado
"""

import argparse
import re
import sys
from pathlib import Path

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm, Pt
except ImportError:
    print("Erro: python-docx não instalado. Rode: pip install python-docx", file=sys.stderr)
    sys.exit(1)


def aplicar_estilo_base(doc: Document) -> None:
    estilo = doc.styles["Normal"]
    estilo.font.name = "Times New Roman"
    estilo.font.size = Pt(12)
    estilo.paragraph_format.line_spacing = 1.5
    estilo.paragraph_format.first_line_indent = Cm(1.25)
    estilo.paragraph_format.space_after = Pt(0)

    secao = doc.sections[0]
    secao.left_margin = Cm(3)
    secao.top_margin = Cm(3)
    secao.right_margin = Cm(2)
    secao.bottom_margin = Cm(2)


def remover_cabecalho_revisao(linhas: list[str]) -> list[str]:
    """Remove o bloco PROCESSO/VARA/TIPO/PRAZO/GERADO POR do topo (revisão interna)."""
    chaves = ("PROCESSO:", "VARA:", "TIPO DE PEÇA:", "PRAZO:", "GERADO POR:")
    inicio = 0
    for i, linha in enumerate(linhas[:15]):
        if any(linha.strip().startswith(k) for k in chaves):
            inicio = i + 1
    if inicio == 0:
        return linhas
    while inicio < len(linhas) and not linhas[inicio].strip():
        inicio += 1
    return linhas[inicio:]


def adicionar_paragrafo(doc: Document, texto: str) -> None:
    texto = texto.strip()
    if not texto:
        doc.add_paragraph("")
        return

    if texto.startswith("# "):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(texto[2:].upper())
        run.bold = True
        p.paragraph_format.first_line_indent = Cm(0)
        return

    if texto.startswith("## "):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(texto[3:])
        run.bold = True
        p.paragraph_format.first_line_indent = Cm(0)
        return

    if texto.startswith("> "):
        p = doc.add_paragraph(texto[2:])
        p.paragraph_format.left_indent = Cm(4)
        p.paragraph_format.first_line_indent = Cm(0)
        for run in p.runs:
            run.italic = True
        return

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    partes = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", texto)
    for parte in partes:
        if parte.startswith("**") and parte.endswith("**"):
            run = p.add_run(parte[2:-2])
            run.bold = True
        elif parte.startswith("*") and parte.endswith("*"):
            run = p.add_run(parte[1:-1])
            run.italic = True
        else:
            p.add_run(parte)


def main() -> int:
    ap = argparse.ArgumentParser(description="Markdown -> .docx jurídico")
    ap.add_argument("--entrada", type=Path, required=True, help="Arquivo .md de entrada")
    ap.add_argument("--saida", type=Path, required=True, help="Arquivo .docx de saída")
    ap.add_argument("--titulo", help="Título no topo (opcional)")
    ap.add_argument(
        "--manter-cabecalho",
        action="store_true",
        help="Mantém o cabeçalho de revisão (PROCESSO/VARA/etc) no .docx",
    )
    args = ap.parse_args()

    if not args.entrada.exists():
        print(f"Erro: {args.entrada} não encontrado", file=sys.stderr)
        return 1

    texto = args.entrada.read_text(encoding="utf-8")
    linhas = texto.splitlines()
    if not args.manter_cabecalho:
        linhas = remover_cabecalho_revisao(linhas)

    doc = Document()
    aplicar_estilo_base(doc)

    if args.titulo:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(args.titulo.upper())
        run.bold = True
        p.paragraph_format.first_line_indent = Cm(0)
        doc.add_paragraph("")

    for linha in linhas:
        adicionar_paragrafo(doc, linha)

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(args.saida))
    print(f"Gerado: {args.saida}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
