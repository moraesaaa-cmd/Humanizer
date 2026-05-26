"""Diagnóstico: verifica se a instalação do Peticionador está saudável.

Rode com:  python -m robo.diagnostico
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


VERDE = "\033[92m"
VERMELHO = "\033[91m"
AMARELO = "\033[93m"
RESET = "\033[0m"


def ok(msg: str) -> None:
    print(f"{VERDE}[OK]{RESET} {msg}")


def aviso(msg: str) -> None:
    print(f"{AMARELO}[AVISO]{RESET} {msg}")


def erro(msg: str) -> None:
    print(f"{VERMELHO}[ERRO]{RESET} {msg}")


def verificar_python() -> bool:
    versao = sys.version_info
    if versao >= (3, 10):
        ok(f"Python {versao.major}.{versao.minor}.{versao.micro}")
        return True
    erro(f"Python {versao.major}.{versao.minor} é antigo. Precisa de 3.10+")
    return False


def verificar_pacote(nome: str, modulo: str | None = None) -> bool:
    try:
        __import__(modulo or nome)
        ok(f"pacote '{nome}' instalado")
        return True
    except ImportError:
        erro(f"pacote '{nome}' NÃO instalado. Rode: pip install {nome}")
        return False


def verificar_tkinter() -> bool:
    try:
        import tkinter  # noqa: F401
        ok("tkinter disponível (GUI funciona)")
        return True
    except ImportError:
        erro(
            "tkinter NÃO disponível. "
            "Linux: 'sudo apt install python3-tk'. "
            "Mac: 'brew install python-tk'."
        )
        return False


def verificar_claude_code() -> bool:
    caminho = shutil.which("claude") or shutil.which("claude.cmd")
    if not caminho:
        aviso(
            "Claude Code CLI não encontrado. Para usar com plano Max, instale:\n"
            "  npm install -g @anthropic-ai/claude-code\n"
            "  claude login"
        )
        return False
    ok(f"Claude Code CLI: {caminho}")

    # Testa execução
    try:
        r = subprocess.run(
            [caminho, "--version"], capture_output=True, text=True, timeout=10
        )
        if r.returncode == 0:
            ok(f"  versão: {r.stdout.strip()}")
            return True
        aviso(f"  'claude --version' retornou {r.returncode}: {r.stderr}")
        return False
    except Exception as exc:
        aviso(f"  falha ao executar claude: {exc}")
        return False


def verificar_playwright() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True)
                browser.close()
                ok("Playwright Chromium disponível")
                return True
            except Exception as exc:
                erro(
                    f"Chromium do Playwright não inicia: {exc}\n"
                    "  Rode: python -m playwright install chromium"
                )
                return False
    except ImportError:
        erro("playwright não instalado. Rode: pip install playwright")
        return False


def verificar_pastas() -> bool:
    raiz = Path(__file__).resolve().parent.parent
    pastas = ["modelos", "processos", "saida"]
    todas_ok = True
    for p in pastas:
        caminho = raiz / p
        if caminho.exists():
            ok(f"pasta {p}/ existe")
        else:
            aviso(f"pasta {p}/ não existe — criando")
            caminho.mkdir(parents=True, exist_ok=True)
    modelos = list((raiz / "modelos").glob("*.md"))
    if modelos:
        ok(f"{len(modelos)} modelo(s) em modelos/")
    else:
        aviso(
            "Nenhum modelo .md em modelos/. "
            "Adicione pelo menos um modelo para gerar peças."
        )
    return todas_ok


def main() -> int:
    print("=" * 50)
    print(" Diagnóstico do Peticionador")
    print("=" * 50)
    print()

    resultados = [
        verificar_python(),
        verificar_pacote("pypdf"),
        verificar_pacote("docx", "docx"),
        verificar_pacote("playwright"),
        verificar_tkinter(),
        verificar_claude_code(),
        verificar_playwright(),
        verificar_pastas(),
    ]

    print()
    falhas = sum(1 for r in resultados if r is False)
    if falhas == 0:
        print(f"{VERDE}=== Tudo funcionando! Rode: python -m robo ==={RESET}")
        return 0
    print(f"{AMARELO}=== {falhas} item(ns) precisam de atenção ==={RESET}")
    return 1 if falhas > 2 else 0


if __name__ == "__main__":
    sys.exit(main())
