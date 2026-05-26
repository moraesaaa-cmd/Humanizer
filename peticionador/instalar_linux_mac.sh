#!/usr/bin/env bash
# ============================================================
# Instalador do Peticionador para Linux / macOS
# Dr(a). Advogado(a): rode com  bash instalar_linux_mac.sh
# ============================================================

set -e
cd "$(dirname "$0")"

echo ""
echo "============================================"
echo "  PETICIONADOR - Instalacao Linux/Mac"
echo "============================================"
echo ""

# --- Verifica Python ---
if ! command -v python3 &> /dev/null; then
    echo "[ERRO] Python 3 não encontrado."
    echo ""
    echo "macOS: instale com 'brew install python@3.12'"
    echo "Linux: 'sudo apt install python3 python3-pip python3-tk'"
    echo ""
    exit 1
fi

PYVER=$(python3 --version | awk '{print $2}')
echo "[OK] Python $PYVER encontrado."

# --- Verifica tkinter (necessário pra GUI) ---
if ! python3 -c "import tkinter" &> /dev/null; then
    echo ""
    echo "[ERRO] tkinter não está disponível no seu Python."
    echo ""
    echo "Linux (Debian/Ubuntu): sudo apt install python3-tk"
    echo "Linux (Fedora): sudo dnf install python3-tkinter"
    echo "macOS: reinstale Python com 'brew install python-tk'"
    echo ""
    exit 1
fi

# --- Verifica Claude Code ---
if ! command -v claude &> /dev/null; then
    echo ""
    echo "[AVISO] Claude Code não encontrado."
    echo ""
    echo "Para usar com seu plano Max:"
    echo "  1. Instale Node.js: https://nodejs.org"
    echo "  2. Rode: npm install -g @anthropic-ai/claude-code"
    echo "  3. Rode: claude login"
    echo ""
    read -p "Continuar mesmo assim? (s/n): " resp
    if [[ "$resp" != "s" && "$resp" != "S" ]]; then
        exit 1
    fi
else
    echo "[OK] Claude Code encontrado."
fi
echo ""

# --- Atualiza pip ---
echo "[1/4] Atualizando pip..."
python3 -m pip install --upgrade pip --quiet --user || python3 -m pip install --upgrade pip --quiet

# --- Instala dependências Python ---
echo "[2/4] Instalando dependencias Python..."
python3 -m pip install -r requirements.txt --quiet --user || python3 -m pip install -r requirements.txt --quiet

# --- Instala Playwright browsers ---
echo "[3/4] Baixando navegador Chrome..."
python3 -m playwright install chromium

# --- Cria script de abertura ---
echo "[4/4] Criando script de abertura..."
cat > abrir.sh << 'EOF'
#!/usr/bin/env bash
cd "$(dirname "$0")"
python3 -m robo
EOF
chmod +x abrir.sh

echo ""
echo "============================================"
echo "  Diagnostico final..."
echo "============================================"
python3 -m robo.diagnostico || true

echo ""
echo "============================================"
echo "  INSTALACAO CONCLUIDA!"
echo "============================================"
echo ""
echo "Para abrir o Peticionador:"
echo "  ./abrir.sh"
echo ""
echo "Se algo der errado, rode:"
echo "  python3 -m robo.diagnostico"
echo ""
echo "Antes de usar, coloque seus modelos em modelos/"
echo "Veja exemplo em: modelos/_exemplo_replica.md"
echo ""
