# Peticionador — Automação de manifestações com Claude Code

Kit que usa o **Claude Code** (incluso no plano Max) para gerar manifestações
processuais aplicando seus modelos sobre processos eletrônicos baixados.

## O que esse kit faz

1. Você baixa o PDF dos autos / da decisão do PJe / eproc / ESAJ / Projudi
2. Coloca o PDF na pasta `processos/`
3. Roda `claude` na pasta deste kit
4. Pede: *"gera réplica para o processo X"*
5. Claude lê o PDF, identifica o que cabe, aplica seu modelo e devolve `.docx`
   em `saida/`
6. Você revisa, assina digitalmente e protocola

**Sem custo extra além do seu plano Max.**

## O que esse kit NÃO faz (e por quê)

| Coisa | Faz? | Motivo |
|---|---|---|
| Logar no PJe / eproc com seu certificado A3 | ❌ | Certificado é token físico na sua máquina — exige seu PIN |
| Baixar PDFs dos autos automaticamente | ❌ | Mesma razão: precisa do login certificado |
| Protocolar a peça gerada | ❌ | Responsabilidade profissional é sua — sua assinatura digital |
| Monitorar novos andamentos | ⚠️ | Use o **Push do CNJ** (gratuito) — recebe e-mail e baixa PDF |
| Ler PDF dos autos e gerar manifestação | ✅ | É o core deste kit |
| Aplicar seu estilo / modelo | ✅ | Você define em `modelos/` |
| Gerar `.docx` formatado | ✅ | Pronto pra revisão e protocolo |

## Pré-requisitos (one-time)

1. **Claude Code instalado** na sua máquina (já incluso no Max):
   ```bash
   npm install -g @anthropic-ai/claude-code
   claude login
   ```
2. **Python 3.10+** com:
   ```bash
   pip install pypdf python-docx
   ```

## Instalação

```bash
# 1. Copie a pasta peticionador/ pra qualquer lugar do seu PC
#    (Documentos/peticionador, por exemplo)

# 2. Entre na pasta
cd ~/Documentos/peticionador

# 3. Adicione seus modelos em modelos/
#    Exemplo: modelos/replica.md, modelos/contestacao.md, modelos/recurso_apelacao.md

# 4. Inicie Claude Code
claude
```

## Como usar (workflow diário)

### Cenário 1 — Réplica a uma contestação

```
Você no PJe → baixa "Contestação.pdf" → salva em processos/2024-001-contestacao.pdf
```

No Claude Code:
```
gera réplica usando modelos/replica.md sobre processos/2024-001-contestacao.pdf
```

Claude vai:
1. Ler o PDF
2. Identificar os pontos da contestação
3. Aplicar a estrutura do seu modelo
4. Gerar `saida/2024-001-replica.docx`

### Cenário 2 — Manifestação genérica sobre decisão

```
processos/2024-002-decisao.pdf
```

No Claude Code:
```
analisa a decisão e me diz qual manifestação cabe. Se for embargos, usa modelos/embargos_declaracao.md
```

### Cenário 3 — Lote (várias manifestações)

```
processos/lote-novembro/
  ├── 001-intimacao.pdf
  ├── 002-intimacao.pdf
  └── 003-intimacao.pdf
```

No Claude Code:
```
pra cada PDF em processos/lote-novembro/, gera a manifestação cabível usando o modelo mais adequado em modelos/
```

## Estrutura de pastas

```
peticionador/
├── README.md                    # Este arquivo
├── CLAUDE.md                    # Instruções pro Claude Code (não edite)
├── modelos/                     # SEUS modelos de petição (você preenche)
│   ├── _exemplo_replica.md      # Modelo de exemplo (apague depois)
│   └── ...
├── processos/                   # PDFs baixados dos tribunais
│   └── .gitignore               # (não commitamos PDFs com dados de cliente)
├── saida/                       # Peças geradas em .docx
│   └── .gitignore
└── ferramentas/
    ├── extrair_pdf.py           # Helper: PDF → texto
    └── gerar_docx.py            # Helper: markdown → .docx
```

## Sobre segurança e LGPD

- **Os PDFs dos processos NÃO vão pro Git** (estão em `.gitignore`)
- Os modelos em `modelos/` devem ser **genéricos** (sem dados de cliente)
- Quando Claude processa um PDF, o conteúdo passa pela infraestrutura da Anthropic
  para inferência. Dados não são usados para treino de modelos (política Anthropic),
  mas você é responsável por avaliar adequação ao sigilo profissional do seu caso

## Melhorias futuras (se quiser)

- Integrar com **Push CNJ** (gratuito): baixa intimações automaticamente
- Integrar com **Escavador / Codex** (pago): monitoramento + download
- Webhook: quando chega PDF em `processos/`, gera manifestação sozinho

Quando quiser evoluir, é só pedir.
