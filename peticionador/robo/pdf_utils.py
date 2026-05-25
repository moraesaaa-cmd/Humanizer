"""Extração de texto de PDFs de processos."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader


def extrair_texto(pdf_path: Path) -> str:
    """Extrai todo o texto do PDF, marcando páginas."""
    reader = PdfReader(str(pdf_path))
    blocos = []
    for i, pagina in enumerate(reader.pages, 1):
        texto = pagina.extract_text() or ""
        blocos.append(f"--- PÁGINA {i} ---\n{texto.strip()}")
    return "\n\n".join(blocos)
