#!/usr/bin/env python3
"""Extrai texto de PDFs de processos eletrônicos.

Uso:
    python extrair_pdf.py <caminho.pdf>
    python extrair_pdf.py <caminho.pdf> --paginas 1-5
    python extrair_pdf.py <caminho.pdf> --saida texto.txt
"""

import argparse
import sys
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:
    print("Erro: pypdf não instalado. Rode: pip install pypdf", file=sys.stderr)
    sys.exit(1)


def parse_paginas(spec: str, total: int) -> list[int]:
    """'1-5,8,10-12' -> [0,1,2,3,4,7,9,10,11] (zero-indexed)"""
    paginas = set()
    for parte in spec.split(","):
        parte = parte.strip()
        if "-" in parte:
            ini, fim = parte.split("-")
            paginas.update(range(int(ini) - 1, int(fim)))
        else:
            paginas.add(int(parte) - 1)
    return sorted(p for p in paginas if 0 <= p < total)


def extrair(pdf_path: Path, paginas_spec: str | None) -> str:
    reader = PdfReader(str(pdf_path))
    total = len(reader.pages)
    indices = parse_paginas(paginas_spec, total) if paginas_spec else range(total)

    blocos = []
    for i in indices:
        texto = reader.pages[i].extract_text() or ""
        blocos.append(f"--- PÁGINA {i + 1} ---\n{texto.strip()}")
    return "\n\n".join(blocos)


def main() -> int:
    ap = argparse.ArgumentParser(description="Extrai texto de PDF de processo")
    ap.add_argument("pdf", type=Path, help="Caminho do PDF")
    ap.add_argument("--paginas", help="Páginas (ex: 1-5,8,10-12)")
    ap.add_argument("--saida", type=Path, help="Salva em arquivo (senão stdout)")
    args = ap.parse_args()

    if not args.pdf.exists():
        print(f"Erro: arquivo não encontrado: {args.pdf}", file=sys.stderr)
        return 1

    texto = extrair(args.pdf, args.paginas)

    if args.saida:
        args.saida.write_text(texto, encoding="utf-8")
        print(f"Texto salvo em {args.saida} ({len(texto)} caracteres)", file=sys.stderr)
    else:
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
