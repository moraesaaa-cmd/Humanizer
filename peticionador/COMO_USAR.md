# 📖 Como usar o Peticionador — Guia para advogados

Este guia assume que você **nunca mexeu com código**. Siga os passos.

---

## 🎯 O que esse programa faz

Tem **3 modos** de uso, do mais simples ao mais automatizado:

| Modo | O que você faz | O que o robô faz |
|---|---|---|
| **1. PDF baixado** | Baixa o PDF do tribunal manualmente | Lê o PDF, aplica seu modelo, gera a peça em .docx |
| **2. PJe automático** | Loga no PJe uma vez com seu certificado | Lista pendentes, baixa PDFs, gera peças, deixa anexadas pra você assinar |
| **3. eproc automático** | Loga no eproc uma vez | Igual ao PJe, mas para TRF4, TJSC, TJRS etc |

Em todos os modos: **você revisa e clica em "Assinar" no final**. O robô não assina nada por você (é proibido pela OAB e tecnicamente impossível sem seu PIN).

---

## 🛠️ Instalação (faça UMA VEZ)

### Windows

1. **Instale o Python** (se ainda não tem):
   - Acesse https://www.python.org/downloads/
   - Baixe a versão 3.12 ou mais recente (botão amarelo "Download Python")
   - Abra o instalador e ⚠️ **MARQUE A CAIXINHA "Add Python to PATH"** antes de clicar Install
   - Aguarde terminar

2. **Instale o Node.js** (para usar seu plano Max sem custo extra):
   - Acesse https://nodejs.org
   - Baixe a versão LTS (botão verde)
   - Instale normalmente (next, next, finish)

3. **Instale o Claude Code**:
   - Pressione `Win + R`, digite `cmd`, dê Enter
   - Cole isso e dê Enter:
     ```
     npm install -g @anthropic-ai/claude-code
     ```
   - Quando terminar, digite:
     ```
     claude login
     ```
   - Vai abrir o navegador. Faça login com a mesma conta do seu plano Max.

4. **Instale o Peticionador**:
   - Baixe a pasta do GitHub (botão verde "Code" → "Download ZIP")
   - Extraia o ZIP em algum lugar (sugestão: `Documentos\Peticionador\`)
   - Entre na pasta extraída
   - **DUPLO-CLIQUE em `instalar_windows.bat`**
   - Aguarde terminar (uns 5 minutos)

### Mac / Linux

1. Abra o Terminal
2. Instale Python e Node.js:
   - **Mac**: `brew install python@3.12 python-tk node`
   - **Ubuntu**: `sudo apt install python3 python3-pip python3-tk nodejs npm`
3. Instale Claude Code:
   ```bash
   npm install -g @anthropic-ai/claude-code
   claude login
   ```
4. Baixe o repositório, entre na pasta `peticionador/` e rode:
   ```bash
   bash instalar_linux_mac.sh
   ```

---

## 📝 Preparando seus modelos (faça antes da primeira peça)

O robô precisa dos **seus** modelos pra trabalhar. Faça assim:

1. Abra a pasta `peticionador/modelos/`
2. Tem um arquivo de exemplo: `_exemplo_replica.md`. Abra ele em qualquer editor de texto (Bloco de Notas serve)
3. Veja como ele é estruturado — texto fixo + `{{placeholders}}` que o Claude vai preencher
4. **Crie seus próprios modelos** salvos com extensão `.md`:
   - `modelos/replica.md`
   - `modelos/contestacao.md`
   - `modelos/embargos_declaracao.md`
   - `modelos/recurso_apelacao.md`
   - etc.

**Como criar:**

- Pegue uma peça SUA que já protocolou (que você gosta do resultado)
- **Anonimize**: troque nome do cliente por `{{nome_autor}}`, CPF por `{{cpf}}`, número de processo por `{{numero_processo}}`, etc.
- Salve como `.md` na pasta `modelos/`

**💡 Posso te ajudar com isso**: me manda uma peça anonimizada que eu converto pro formato certo.

---

## 🚀 Usando o programa

### Abrir

- **Windows**: duplo-clique no atalho "Peticionador" na sua área de trabalho
- **Mac/Linux**: `./abrir.sh` no terminal dentro da pasta

Vai abrir uma janela com 3 abas.

### MODO 1 — PDF baixado (mais seguro, sempre funciona)

1. Vá no PJe/eproc, **baixe o PDF** da peça que você precisa rebater (decisão, contestação, etc)
2. Salve em qualquer lugar (sugestão: pasta `processos/`)
3. No Peticionador, aba **"1) Gerar de PDF baixado"**:
   - Clique em "Escolher..." e selecione o PDF
   - No "Modelo", escolha qual modelo aplicar
   - Em "Tipo de peça", escolha o tipo
   - Em "Instruções extras", você pode escrever coisas como: *"foque na preliminar de incompetência"* ou *"argumente pela aplicação do CDC"*
   - Clique em **"🚀 Gerar manifestação"**
4. Em ~30 segundos, vai aparecer uma janela: **"Peça gerada em saida/..."**
5. Abra o `.docx` na pasta `saida/`, revise, e protocole manualmente no tribunal

### MODO 2 — PJe automático

⚠️ **Experimental**: pode precisar ajustes pro seu tribunal específico. Tente primeiro com 1 processo só.

1. Aba **"2) Automatizar PJe"**
2. Coloque a URL do PJe do seu tribunal (ex: `https://pje.tjmg.jus.br/pje/login.seam`)
3. Escolha o modelo padrão a usar
4. Em "Máx. processos", coloque **1** na primeira vez (depois aumenta)
5. Clique em **"🌐 Abrir navegador (você loga)"**
6. Vai abrir um Chrome. **Faça login com seu certificado** normalmente.
7. Assim que o robô detectar que você logou, ele vai:
   - Listar seus processos pendentes
   - Pra cada um: baixar PDF, gerar peça, anexar na tela de peticionamento
   - **PARAR** com a peça já anexada
8. Você revisa no navegador, clica em "**Assinar e Protocolar**" (vai pedir o PIN do seu certificado)
9. Volta no Peticionador e clica "OK" pra ir pro próximo processo

### MODO 3 — eproc automático

Mesma coisa do PJe, mas pra eproc. Aba "3) Automatizar eproc".

---

## ⚠️ Importante saber

### Cuidados éticos (Resolução CNJ 615/2025 + Recomendação OAB 001/2024)

- **Você é responsável pelo conteúdo**. O Claude pode errar (jurisprudência, citações). **SEMPRE revise** antes de protocolar.
- **Consentimento do cliente**: a OAB recomenda que você informe seus clientes (por escrito) que usa IA na confecção de peças.
- **Sigilo profissional**: os PDFs ficam só na sua máquina; o conteúdo trafega pela Anthropic (que tem política de não treinar com seus dados).
- **Casos recentes**: TRT-MG e TJSC já puniram advogados em 2025 por jurisprudência inventada por IA. **Revise SEMPRE as citações.**

### Limitações técnicas

- O modo automatizado depende dos seletores do PJe/eproc, que mudam entre versões. Se der erro, me avisa que eu ajusto.
- Token A3 com PIN exige você digitar o PIN — não tem como automatizar isso, é segurança do certificado.
- Tribunais podem detectar e bloquear automação muito rápida. Use moderação (1-2s entre ações).

---

## ❓ Problemas comuns

### "Python não encontrado" no Windows

Você esqueceu de marcar "Add Python to PATH" na instalação. Desinstale o Python e reinstale marcando essa opção.

### "Claude Code falhou"

Rode no terminal: `claude login` e refaça o login.

### Robô não encontra "Pendentes" no PJe

Cada tribunal tem layout um pouco diferente. Me manda um print da tela e eu ajusto o seletor.

### Tela do navegador "trava" no Playwright

Feche o navegador, feche o programa, abra de novo. Se persistir: delete a pasta `.perfil-chrome/` e tente de novo.

---

## 📞 Precisa de ajuda?

Cola aqui no chat o erro que apareceu (print ou texto). Eu ajusto o código e te mando o arquivo corrigido pra substituir.
