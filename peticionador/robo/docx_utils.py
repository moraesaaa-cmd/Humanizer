"""Geração de DOCX a partir de markdown, com formatação jurídica brasileira."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt


def _aplicar_estilo_base(doc: Document) -> None:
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


def _remover_cabecalho_revisao(linhas: list[str]) -> list[str]:
    """Remove bloco de revisão (PROCESSO/VARA/TIPO/PRAZO/GERADO POR/PONTOS DE REVISÃO)."""
    chaves = (
        "PROCESSO:",
        "VARA:",
        "TIPO DE PEÇA:",
        "PRAZO:",
        "GERADO POR:",
        "PONTOS DE REVISÃO:",
    )
    fim_cabecalho = 0
    em_pontos_revisao = False

    for i, linha in enumerate(linhas[:50]):
        stripped = linha.strip()
        if any(stripped.startswith(k) for k in chaves):
            fim_cabecalho = i + 1
            em_pontos_revisao = stripped.startswith("PONTOS DE REVISÃO:")
        elif em_pontos_revisao and stripped and not stripped.startswith("---"):
            # continuação dos pontos de revisão
            fim_cabecalho = i + 1
        elif stripped.startswith("---"):
            fim_cabecalho = i + 1
            break

    if fim_cabecalho == 0:
        return linhas

    while fim_cabecalho < len(linhas) and not linhas[fim_cabecalho].strip():
        fim_cabecalho += 1

    return linhas[fim_cabecalho:]


def _adicionar_paragrafo(doc: Document, texto: str) -> None:
    texto = texto.rstrip()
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

    if texto.startswith("### "):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(texto[4:])
        run.bold = True
        run.italic = True
        p.paragraph_format.first_line_indent = Cm(0)
        return

    if texto.startswith("> "):
        p = doc.add_paragraph(texto[2:].strip())
        p.paragraph_format.left_indent = Cm(4)
        p.paragraph_format.right_indent = Cm(0.5)
        p.paragraph_format.first_line_indent = Cm(0)
        for run in p.runs:
            run.italic = True
        return

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    partes = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", texto)
    for parte in partes:
        if not parte:
            continue
        if parte.startswith("**") and parte.endswith("**"):
            run = p.add_run(parte[2:-2])
            run.bold = True
        elif parte.startswith("*") and parte.endswith("*"):
            run = p.add_run(parte[1:-1])
            run.italic = True
        else:
            p.add_run(parte)


def md_para_docx(
    entrada: Path, saida: Path, *, titulo: str | None = None, manter_cabecalho: bool = False
) -> Path:
    """Converte arquivo .md em .docx jurídico formatado.

    Args:
        entrada: arquivo .md de origem
        saida: arquivo .docx de destino
        titulo: título centralizado opcional no topo
        manter_cabecalho: se True, mantém o bloco de revisão (PROCESSO/VARA/etc)
    """
    texto = entrada.read_text(encoding="utf-8")
    linhas = texto.splitlines()

    if not manter_cabecalho:
        linhas = _remover_cabecalho_revisao(linhas)

    doc = Document()
    _aplicar_estilo_base(doc)

    if titulo:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(titulo.upper())
        run.bold = True
        p.paragraph_format.first_line_indent = Cm(0)
        doc.add_paragraph("")

    for linha in linhas:
        _adicionar_paragrafo(doc, linha)

    saida.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(saida))
    return saida
