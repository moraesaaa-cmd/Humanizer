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
    """Remove bloco de revisão (PROCESSO/VARA/TIPO/PRAZO/GERADO POR/PONTOS DE REVISÃO).

    O cabeçalho pode aparecer em dois formatos:
    1. Linhas literais começando com a chave: "PROCESSO: 123..."
    2. Linhas em markdown: "**PROCESSO:** 123..."

    PONTOS DE REVISÃO é um campo multi-linha; suas continuações começam com
    "- " (bullet), espaço (indentação), ou estão em linhas adjacentes.

    O fim do cabeçalho é detectado por: separador `---`, linha começando com
    `#` (título markdown), ou qualquer linha que não pareça continuação.
    """
    chaves = (
        "PROCESSO:",
        "VARA:",
        "TIPO DE PEÇA:",
        "PRAZO:",
        "GERADO POR:",
        "PONTOS DE REVISÃO:",
    )

    def eh_chave(linha: str) -> bool:
        s = linha.lstrip("*_# ").strip()
        return any(s.startswith(k) for k in chaves)

    fim_cabecalho = 0
    em_pontos_revisao = False

    for i, linha in enumerate(linhas[:60]):
        stripped = linha.strip()

        if eh_chave(linha):
            fim_cabecalho = i + 1
            em_pontos_revisao = "PONTOS DE REVISÃO" in stripped.upper()
            continue

        if stripped.startswith("---"):
            fim_cabecalho = i + 1
            break

        # Linha em branco: pode estar entre campos do cabeçalho — não fecha.
        if not stripped:
            continue

        # Continuação de PONTOS DE REVISÃO: bullet ou indentação.
        if em_pontos_revisao and (
            linha.startswith(" ") or linha.startswith("\t")
            or stripped.startswith("- ") or stripped.startswith("* ")
        ):
            fim_cabecalho = i + 1
            continue

        # Qualquer outra coisa: fim do cabeçalho (não consome a linha).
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
