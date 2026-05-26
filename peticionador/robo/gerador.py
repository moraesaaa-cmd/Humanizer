"""Gera manifestações chamando o Claude.

Suporta dois modos:
1. Claude Code CLI (subprocess) - usa o plano Max do usuário, sem custo extra
2. Claude API (anthropic SDK) - precisa de ANTHROPIC_API_KEY

O modo Claude Code é preferido para usuários do plano Max.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ResultadoGeracao:
    sucesso: bool
    caminho_markdown: Path | None = None
    caminho_docx: Path | None = None
    erro: str | None = None
    avisos: list[str] | None = None


PROMPT_BASE = """Você é assistente jurídico de um advogado brasileiro.

Sua tarefa: gerar uma {tipo_peca} aplicando o MODELO fornecido sobre o CONTEÚDO
DO PROCESSO fornecido.

REGRAS RÍGIDAS:
1. NUNCA invente fatos. Se faltar dado (CPF, valor, data), use placeholder
   [CONFIRMAR: descrição] e liste no final.
2. NUNCA invente jurisprudência. Só cite julgados que aparecem no modelo ou
   no conteúdo do processo. Se faltar fundamentação, sugira ao advogado mas
   NÃO invente.
3. PRESERVE a estrutura literal do modelo (cabeçalhos, numeração de pedidos,
   forma de tratamento ao juízo).
4. PRESERVE o estilo de redação do modelo (formal, direto, retórico — o que for).
5. Use citações específicas do processo (números de páginas, trechos literais
   quando relevantes).

CABEÇALHO obrigatório no início (para revisão do advogado):

PROCESSO: <número se identificável, senão [CONFIRMAR]>
VARA: <vara se identificável>
TIPO DE PEÇA: {tipo_peca}
PRAZO: <data limite se houver, senão [CONFIRMAR]>
GERADO POR: Claude em {data} — REVISAR ANTES DE PROTOCOLAR

PONTOS DE REVISÃO: <liste aqui os [CONFIRMAR] e qualquer ponto que você não
teve certeza absoluta>

---

Depois do cabeçalho, gere a peça em markdown. Use:
- # Para títulos principais (vão centralizados, em maiúsculas)
- ## Para subtítulos
- > para citações longas (recuadas)
- **negrito** para ênfase
- Parágrafos normais para o texto corrido

# MODELO A SEGUIR

{modelo}

# CONTEÚDO DO PROCESSO

{conteudo_processo}

# INSTRUÇÕES ADICIONAIS DO ADVOGADO

{instrucoes_extras}

Agora gere a {tipo_peca}. Comece pelo cabeçalho.
"""


def _detectar_claude_code() -> str | None:
    """Encontra o executável do Claude Code CLI."""
    for nome in ("claude", "claude.cmd", "claude.exe"):
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    return None


def gerar_via_claude_code(
    modelo: str,
    conteudo_processo: str,
    tipo_peca: str,
    instrucoes_extras: str,
    saida_md: Path,
) -> ResultadoGeracao:
    """Gera a manifestação chamando 'claude' como subprocess.

    Funciona com o plano Max (sem custo adicional além da assinatura).
    """
    claude_bin = _detectar_claude_code()
    if not claude_bin:
        return ResultadoGeracao(
            sucesso=False,
            erro=(
                "Claude Code CLI não encontrado. Instale com:\n"
                "  npm install -g @anthropic-ai/claude-code\n"
                "  claude login"
            ),
        )

    from datetime import date

    prompt = PROMPT_BASE.format(
        tipo_peca=tipo_peca,
        modelo=modelo,
        conteudo_processo=conteudo_processo,
        instrucoes_extras=instrucoes_extras or "(nenhuma)",
        data=date.today().isoformat(),
    )

    # Roda numa pasta temporária neutra para não herdar CLAUDE.md, hooks
    # ou skills do ambiente do usuário — o subprocess só vê o nosso prompt.
    # OAuth (plano Max) continua funcionando porque vem do keychain do SO.
    import tempfile

    try:
        with tempfile.TemporaryDirectory(prefix="peticionador-claude-") as cwd_neutra:
            resultado = subprocess.run(
                [claude_bin, "--print", "--output-format", "text"],
                input=prompt,
                capture_output=True,
                text=True,
                timeout=600,
                encoding="utf-8",
                cwd=cwd_neutra,
            )
    except subprocess.TimeoutExpired:
        return ResultadoGeracao(
            sucesso=False,
            erro="Timeout: o Claude demorou mais de 10 minutos para responder.",
        )
    except Exception as exc:
        return ResultadoGeracao(sucesso=False, erro=f"Falha ao executar claude: {exc}")

    if resultado.returncode != 0:
        return ResultadoGeracao(
            sucesso=False,
            erro=f"Claude Code falhou (código {resultado.returncode}):\n{resultado.stderr}",
        )

    saida_md.parent.mkdir(parents=True, exist_ok=True)
    saida_md.write_text(resultado.stdout, encoding="utf-8")

    return ResultadoGeracao(sucesso=True, caminho_markdown=saida_md)


def gerar_via_api(
    modelo: str,
    conteudo_processo: str,
    tipo_peca: str,
    instrucoes_extras: str,
    saida_md: Path,
) -> ResultadoGeracao:
    """Gera via API da Anthropic. Precisa de ANTHROPIC_API_KEY no ambiente."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return ResultadoGeracao(
            sucesso=False,
            erro="ANTHROPIC_API_KEY não configurada no ambiente.",
        )

    try:
        from anthropic import Anthropic
    except ImportError:
        return ResultadoGeracao(
            sucesso=False,
            erro="Pacote 'anthropic' não instalado. Rode: pip install anthropic",
        )

    from datetime import date

    prompt = PROMPT_BASE.format(
        tipo_peca=tipo_peca,
        modelo=modelo,
        conteudo_processo=conteudo_processo,
        instrucoes_extras=instrucoes_extras or "(nenhuma)",
        data=date.today().isoformat(),
    )

    client = Anthropic(api_key=api_key)
    try:
        resposta = client.messages.create(
            model="claude-opus-4-7",
            max_tokens=16000,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as exc:
        return ResultadoGeracao(sucesso=False, erro=f"Falha na API Anthropic: {exc}")

    texto = "".join(bloco.text for bloco in resposta.content if hasattr(bloco, "text"))

    saida_md.parent.mkdir(parents=True, exist_ok=True)
    saida_md.write_text(texto, encoding="utf-8")

    return ResultadoGeracao(sucesso=True, caminho_markdown=saida_md)


def gerar_manifestacao(
    *,
    modelo_md: Path,
    conteudo_processo: str,
    tipo_peca: str,
    instrucoes_extras: str = "",
    saida_dir: Path,
    nome_base: str,
    preferir: str = "claude-code",
) -> ResultadoGeracao:
    """Gera uma manifestação e salva em arquivo .md.

    Args:
        modelo_md: Caminho para o modelo (.md) do advogado
        conteudo_processo: Texto extraído do PDF do processo
        tipo_peca: Nome do tipo de peça (ex: "Réplica à Contestação")
        instrucoes_extras: Instruções específicas que o advogado quer passar
        saida_dir: Pasta onde salvar
        nome_base: Nome base do arquivo (sem extensão)
        preferir: "claude-code" (padrão, usa Max) ou "api" (usa API key)

    Returns:
        ResultadoGeracao com caminho do .md gerado
    """
    if not modelo_md.exists():
        return ResultadoGeracao(sucesso=False, erro=f"Modelo não encontrado: {modelo_md}")

    modelo = modelo_md.read_text(encoding="utf-8")
    saida_md = saida_dir / f"{nome_base}.md"

    if preferir == "claude-code":
        # Faz fallback para API somente quando o CLI não está instalado
        # (não no caso de o CLI ter rodado e falhado com erro de runtime).
        if _detectar_claude_code() is None:
            if os.environ.get("ANTHROPIC_API_KEY"):
                print(
                    "Claude Code CLI ausente — usando ANTHROPIC_API_KEY.",
                    file=sys.stderr,
                )
                return gerar_via_api(
                    modelo, conteudo_processo, tipo_peca, instrucoes_extras, saida_md
                )
            return ResultadoGeracao(
                sucesso=False,
                erro=(
                    "Nenhuma forma de gerar disponível.\n"
                    "Instale o Claude Code:\n"
                    "  npm install -g @anthropic-ai/claude-code\n"
                    "  claude login\n"
                    "Ou configure ANTHROPIC_API_KEY no ambiente."
                ),
            )
        return gerar_via_claude_code(
            modelo, conteudo_processo, tipo_peca, instrucoes_extras, saida_md
        )

    return gerar_via_api(
        modelo, conteudo_processo, tipo_peca, instrucoes_extras, saida_md
    )
