#!/usr/bin/env bash
# Setup do peticionador na sua máquina (Linux/macOS)
# Para Windows, use setup.ps1 (PowerShell)

set -e

echo "==> Verificando Python..."
if ! command -v python3 &> /dev/null; then
    echo "ERRO: Python 3 não encontrado. Instale Python 3.10+ primeiro."
    exit 1
fi
python3 --version

echo "==> Instalando dependências Python..."
python3 -m pip install --user pypdf python-docx

echo "==> Verificando Claude Code..."
if ! command -v claude &> /dev/null; then
    echo "ATENÇÃO: 'claude' não encontrado no PATH."
    echo "Instale com: npm install -g @anthropic-ai/claude-code"
    echo "Depois rode: claude login"
else
    claude --version
fi

echo ""
echo "==> Tudo certo!"
echo ""
echo "Próximos passos:"
echo "  1. Coloque seus modelos em modelos/ (apague _exemplo_replica.md depois)"
echo "  2. Baixe um PDF de processo pra processos/"
echo "  3. Rode: claude"
echo "  4. Peça: 'gera réplica usando modelos/replica.md sobre processos/<arquivo>.pdf'"
