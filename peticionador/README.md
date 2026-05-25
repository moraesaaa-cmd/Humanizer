# Peticionador — Automação de manifestações com Claude

Software local para advogados brasileiros automatizarem a geração de
manifestações processuais usando Claude (incluso no plano Max).

## 👉 Você é advogado e quer USAR isso?

**Leia [COMO_USAR.md](./COMO_USAR.md)** — guia passo a passo, escrito para
quem nunca mexeu com código.

## O que o programa faz

Interface gráfica com 3 modos:

1. **PDF baixado** — você baixa o PDF do tribunal, o programa gera a peça
2. **PJe automatizado** — robô lista pendentes, baixa PDFs, gera peças,
   abre tela de protocolo (você revisa e assina)
3. **eproc automatizado** — igual ao PJe, para TRF4, TJSC, TJRS etc

Em todos os modos: você revisa e clica em "Assinar" no final. O robô **nunca
assina sozinho** — é proibido pela OAB (Resolução CNJ 615/2025, Recomendação
OAB 001/2024) e tecnicamente impossível sem o PIN do certificado.

## Estrutura do projeto

```
peticionador/
├── COMO_USAR.md                 ← LEIA ISSO se você é advogado
├── README.md                    ← Este arquivo (visão técnica)
├── instalar_windows.bat         ← Duplo-clique no Windows
├── instalar_linux_mac.sh        ← bash no Mac/Linux
├── requirements.txt
├── robo/
│   ├── __main__.py              ← Entry point: python -m robo
│   ├── gui.py                   ← Interface tkinter
│   ├── gerador.py               ← Chama Claude Code / API
│   ├── pje_automator.py         ← Playwright para PJe
│   ├── eproc_automator.py       ← Playwright para eproc
│   ├── pdf_utils.py             ← Extração de texto de PDF
│   └── docx_utils.py            ← Markdown → DOCX jurídico
├── modelos/                     ← Modelos do advogado (.md)
│   └── _exemplo_replica.md
├── processos/                   ← PDFs baixados (gitignored)
├── saida/                       ← Peças geradas (gitignored)
├── ferramentas/                 ← Scripts CLI auxiliares
│   ├── extrair_pdf.py
│   └── gerar_docx.py
└── setup.sh / setup.ps1         ← Setup só de dependências (sem instalador)
```

## Stack técnica

- **Python 3.10+** (testado em 3.12)
- **Playwright** (Chromium) — automação de browser visível
- **pypdf** — extração de texto
- **python-docx** — geração de .docx com formatação ABNT
- **tkinter** (stdlib) — GUI sem dependências
- **Claude Code CLI** (subprocess) — geração via plano Max
- **anthropic SDK** (fallback) — geração via API key

## Arquitetura

```
GUI (tkinter)
    │
    ├─→ Modo PDF local:
    │       PDF → pdf_utils.extrair_texto() → gerador.gerar_manifestacao()
    │       → docx_utils.md_para_docx() → arquivo .docx
    │
    └─→ Modo automatizado (PJe / eproc):
            Playwright.launch_persistent_context (perfil persistente)
            → usuário faz login com certificado (manual)
            → robô detecta login, lista pendentes
            → para cada processo:
                downloadPDF → gerar → md_para_docx
                → abre tela peticionamento
                → faz upload + preenche campos
                → PARA antes de assinar
            → usuário revisa, assina (PIN), clica protocolar
```

## Por que não automatizar o "Assinar"?

1. **Técnico**: certificados A3 exigem PIN físico no pop-up do SO; A1 exigem
   senha do .pfx. Em ambos os casos, **só o titular tem essa informação**.
2. **Ético**: Resolução CNJ 615/2025 art. 19 — IA generativa **apenas como
   ferramenta auxiliar**, supervisão humana obrigatória.
3. **Disciplinar**: Recomendação OAB 001/2024 + Provimento 205/2021 — postulação
   é ato privativo do advogado. Casos recentes (TRT-MG out/2025, TJSC fev/2025)
   confirmam responsabilidade pessoal por conteúdo gerado por IA.

## Limites conhecidos

- Seletores CSS/XPath para PJe e eproc são **best-effort**. Cada tribunal
  customiza ligeiramente. Quando algo falhar, ajustar em `pje_automator.py` /
  `eproc_automator.py`.
- Login com certificado A3 exige PIN — não é automatizável (e nem deveria ser).
- Tribunais podem ter rate limiting / detecção de bot. Use timeouts razoáveis.

## Desenvolvimento

```bash
# Dependências
pip install -r requirements.txt
python -m playwright install chromium

# Rodar GUI localmente
python -m robo

# Lint (opcional)
ruff check robo/
```

## Roadmap

- [ ] Integração com DataJud (API gratuita CNJ) para monitoramento de andamentos
- [ ] Cache de geração por hash de PDF (evitar regerar)
- [ ] Suporte a ESAJ (TJSP) e Projudi
- [ ] Templates de prompt por tipo de peça (réplica vs recurso vs cumprimento)
- [ ] Exportar/importar configurações entre máquinas
- [ ] Histórico de peças geradas com métricas

## Disclaimer

Software fornecido "como está". O advogado é o único responsável pelo
conteúdo das peças protocoladas. Use com supervisão crítica.
