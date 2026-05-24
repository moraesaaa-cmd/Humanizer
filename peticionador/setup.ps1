# Setup do peticionador na sua máquina (Windows PowerShell)

Write-Host "==> Verificando Python..."
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Host "ERRO: Python não encontrado. Instale Python 3.10+ em python.org" -ForegroundColor Red
    exit 1
}
python --version

Write-Host "==> Instalando dependências Python..."
python -m pip install --user pypdf python-docx

Write-Host "==> Verificando Claude Code..."
$claude = Get-Command claude -ErrorAction SilentlyContinue
if (-not $claude) {
    Write-Host "ATENÇÃO: 'claude' não encontrado no PATH." -ForegroundColor Yellow
    Write-Host "Instale com: npm install -g @anthropic-ai/claude-code"
    Write-Host "Depois rode: claude login"
} else {
    claude --version
}

Write-Host ""
Write-Host "==> Tudo certo!" -ForegroundColor Green
Write-Host ""
Write-Host "Próximos passos:"
Write-Host "  1. Coloque seus modelos em modelos\ (apague _exemplo_replica.md depois)"
Write-Host "  2. Baixe um PDF de processo pra processos\"
Write-Host "  3. Rode: claude"
Write-Host "  4. Peça: 'gera réplica usando modelos\replica.md sobre processos\<arquivo>.pdf'"
