@echo off
REM ============================================================
REM Instalador do Peticionador para Windows
REM Dr(a). Advogado(a): apenas dê DUPLO CLIQUE neste arquivo
REM ============================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ============================================
echo   PETICIONADOR - Instalacao Windows
echo ============================================
echo.

REM --- Verifica Python ---
where python >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python nao encontrado no seu PC.
    echo.
    echo Por favor:
    echo   1. Acesse https://www.python.org/downloads/
    echo   2. Baixe o Python 3.12 ou mais recente
    echo   3. Durante a instalacao, MARQUE "Add Python to PATH"
    echo   4. Depois rode este instalador de novo
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [OK] Python %PYVER% encontrado.
echo.

REM --- Verifica Node/Claude Code (opcional, mas recomendado) ---
where claude >nul 2>&1
if errorlevel 1 (
    echo [AVISO] Claude Code nao encontrado.
    echo.
    echo Para usar com seu plano Max:
    echo   1. Instale Node.js: https://nodejs.org
    echo   2. Abra um Prompt e rode:
    echo        npm install -g @anthropic-ai/claude-code
    echo        claude login
    echo.
    echo Voce pode continuar sem isso, mas precisara configurar
    echo uma API key da Anthropic depois ^(custo extra^).
    echo.
    set /p resp=Continuar mesmo assim? (s/n):
    if /i not "!resp!"=="s" exit /b 1
) else (
    echo [OK] Claude Code encontrado.
)
echo.

REM --- Atualiza pip ---
echo [1/4] Atualizando pip...
python -m pip install --upgrade pip --quiet

REM --- Instala dependencias Python ---
echo [2/4] Instalando dependencias Python ^(pode demorar alguns minutos^)...
python -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [ERRO] Falha ao instalar dependencias.
    pause
    exit /b 1
)

REM --- Instala navegadores do Playwright ---
echo [3/4] Baixando navegador Chrome para automacao...
python -m playwright install chromium
if errorlevel 1 (
    echo [AVISO] Falha ao baixar Chromium. Voce pode tentar manualmente:
    echo        python -m playwright install chromium
)

REM --- Cria atalho na area de trabalho ---
echo [4/4] Criando atalho na area de trabalho...
set "ATALHO=%USERPROFILE%\Desktop\Peticionador.bat"
(
    echo @echo off
    echo cd /d "%~dp0"
    echo python -m robo
    echo pause
) > "%ATALHO%"

echo.
echo ============================================
echo   Rodando diagnostico final...
echo ============================================
python -m robo.diagnostico

echo.
echo ============================================
echo   INSTALACAO CONCLUIDA!
echo ============================================
echo.
echo Para usar:
echo   - Duplo-clique em "Peticionador" na sua area de trabalho
echo   - OU rode este arquivo: abrir.bat
echo.
echo Se algo der errado, rode:
echo   python -m robo.diagnostico
echo.
echo Antes de usar, COLOQUE SEUS MODELOS na pasta "modelos\"
echo Modelos devem ser arquivos .md ^(markdown^)
echo Veja um exemplo em: modelos\_exemplo_replica.md
echo.
pause
