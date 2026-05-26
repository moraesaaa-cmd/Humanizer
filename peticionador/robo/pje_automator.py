"""Automação do PJe (Processo Judicial Eletrônico).

ARQUITETURA:
- O navegador é controlado via Playwright em modo NÃO-headless (visível)
- O usuário faz o login manual com certificado digital (Selenium não consegue
  preencher PIN de token A3, isso é pop-up do sistema operacional)
- Depois do login, o robô assume e navega/baixa/protocola

⚠️ ATENÇÃO: os seletores CSS/XPath aqui podem variar entre versões do PJe
de cada tribunal. Os seletores foram baseados no PJe 2.x padrão CNJ. Se algum
passo falhar, abra o navegador, inspecione o elemento e ajuste o seletor.

Tribunais que usam PJe (testar e ajustar conforme necessário):
- Justiça Federal (todos os TRFs)
- Justiça Trabalhista (TST, TRTs)
- TJMG, TJDFT, TJBA, TJPE, TJCE e muitos outros TJs
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    TimeoutError as PWTimeout,
    sync_playwright,
)


@dataclass
class ProcessoPendente:
    """Um processo aguardando manifestação na lista do advogado."""

    numero: str
    classe: str = ""
    polo: str = ""
    prazo: str = ""
    url: str = ""
    titulo_intimacao: str = ""


@dataclass
class ConfigPJe:
    """Configurações do PJe do advogado."""

    url_base: str  # ex: "https://pje.trt3.jus.br/primeirograu"
    chrome_user_data: Path | None = None  # diretório com perfil persistente
    headless: bool = False  # SEMPRE False enquanto não logado
    downloads_dir: Path = field(default_factory=lambda: Path.cwd() / "processos")
    timeout_ms: int = 30000


class PJeRobot:
    """Robô que opera o PJe após login manual do advogado.

    Uso típico:
        with PJeRobot(config) as robo:
            robo.aguardar_login_manual()         # advogado loga com certificado
            pendentes = robo.listar_pendentes()  # robô lista
            for p in pendentes:
                pdf = robo.baixar_ultima_peca(p)
                # ... gerar peça com Claude ...
                robo.protocolar(p, "/saida/peca.pdf", "Réplica")
    """

    def __init__(self, config: ConfigPJe, log: Callable[[str], None] | None = None):
        self.config = config
        self.log = log or (lambda msg: print(f"[PJe] {msg}"))
        self._pw: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    # ---------- ciclo de vida ----------

    def __enter__(self) -> PJeRobot:
        self.iniciar()
        return self

    def __exit__(self, *_):
        self.fechar()

    def iniciar(self):
        """Abre o navegador. NÃO faz login — isso é manual."""
        self.log("Abrindo navegador Chrome...")
        self._pw = sync_playwright().start()

        # Usar perfil persistente preserva login do certificado entre execuções
        if self.config.chrome_user_data:
            self.config.chrome_user_data.mkdir(parents=True, exist_ok=True)
            self._context = self._pw.chromium.launch_persistent_context(
                user_data_dir=str(self.config.chrome_user_data),
                headless=False,
                accept_downloads=True,
                args=[
                    "--start-maximized",
                    # Permite que o Chrome use o certificado do sistema operacional
                    "--ignore-certificate-errors",
                ],
                no_viewport=True,
            )
            self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
        else:
            self._browser = self._pw.chromium.launch(
                headless=False,
                args=["--start-maximized"],
            )
            self._context = self._browser.new_context(
                accept_downloads=True,
                no_viewport=True,
            )
            self._page = self._context.new_page()

        self._page.set_default_timeout(self.config.timeout_ms)
        self.log(f"Navegando para {self.config.url_base}")
        self._page.goto(self.config.url_base)

    def fechar(self):
        if self._context:
            try:
                self._context.close()
            except Exception:
                pass
        if self._browser:
            try:
                self._browser.close()
            except Exception:
                pass
        if self._pw:
            self._pw.stop()
        self.log("Navegador fechado.")

    # ---------- login (manual) ----------

    def aguardar_login_manual(self, timeout_segundos: int = 300):
        """Pausa até o advogado fazer login com certificado.

        Detecta login bem-sucedido procurando elementos típicos do PJe logado
        (menu principal, nome do advogado no canto, etc.)
        """
        self.log(
            "Aguardando login. Por favor, faça login com seu certificado digital "
            "no navegador que abriu. O robô vai detectar automaticamente quando "
            "você estiver logado."
        )

        page = self._page
        assert page is not None

        seletores_logado = [
            "text=/Painel do (Advogado|Procurador|Usuário Externo)/i",
            "text=/Bem-vindo/i",
            "a[href*='Painel']",
            "div.barraSuperior:has-text('Sair')",
            "#menu-principal",
        ]

        inicio = time.time()
        while time.time() - inicio < timeout_segundos:
            for sel in seletores_logado:
                try:
                    if page.locator(sel).first.is_visible(timeout=1500):
                        self.log("Login detectado! Robô assumindo...")
                        return
                except (PWTimeout, Exception):
                    continue
            time.sleep(2)

        raise TimeoutError(
            f"Login não detectado em {timeout_segundos}s. "
            "Verifique se entrou no PJe corretamente."
        )

    # ---------- listagem ----------

    def listar_pendentes(self, max_processos: int = 50) -> list[ProcessoPendente]:
        """Vai ao Acervo / Pendentes de Manifestação e lista os processos."""
        page = self._page
        assert page is not None

        self.log("Acessando painel do advogado...")

        # PJe tem várias formas de chegar em pendentes. Tentamos as mais comuns.
        caminhos_painel = [
            ("a[href*='PainelAdvogado']", None),
            ("text=Painel do Advogado", None),
            ("text=Painel do Procurador", None),
            ("text=Acervo", "text=Pendentes de Manifestação"),
        ]

        for primeiro, segundo in caminhos_painel:
            try:
                page.locator(primeiro).first.click(timeout=4000)
                page.wait_for_load_state("networkidle", timeout=10000)
                if segundo:
                    page.locator(segundo).first.click(timeout=4000)
                    page.wait_for_load_state("networkidle", timeout=10000)
                break
            except (PWTimeout, Exception):
                continue

        # Lista de processos pode estar em tabela ou em divs. Aqui assumimos tabela.
        self.log("Coletando lista de processos pendentes...")

        pendentes: list[ProcessoPendente] = []

        # Tentativa 1: tabela tradicional
        linhas = page.locator("table tbody tr").all()
        for linha in linhas[:max_processos]:
            try:
                celulas = linha.locator("td").all()
                if len(celulas) < 2:
                    continue
                numero = celulas[0].inner_text().strip()
                classe = celulas[1].inner_text().strip() if len(celulas) > 1 else ""
                polo = celulas[2].inner_text().strip() if len(celulas) > 2 else ""
                prazo = celulas[3].inner_text().strip() if len(celulas) > 3 else ""

                link = linha.locator("a").first
                href = link.get_attribute("href") if link.count() > 0 else ""

                pendentes.append(
                    ProcessoPendente(
                        numero=numero,
                        classe=classe,
                        polo=polo,
                        prazo=prazo,
                        url=href or "",
                    )
                )
            except Exception as exc:
                self.log(f"Erro ao processar linha: {exc}")

        self.log(f"Encontrados {len(pendentes)} processos pendentes.")
        return pendentes

    # ---------- baixar PDF ----------

    def baixar_ultima_peca(self, processo: ProcessoPendente) -> Path | None:
        """Abre o processo e baixa o PDF da última peça que motivou a intimação.

        Retorna o caminho do PDF baixado, ou None se falhar.
        """
        page = self._page
        assert page is not None

        self.log(f"Abrindo processo {processo.numero}...")

        if processo.url:
            page.goto(processo.url)
        else:
            # Busca pelo número
            try:
                page.locator("input[placeholder*='Número do processo' i]").first.fill(
                    processo.numero
                )
                page.keyboard.press("Enter")
            except Exception:
                self.log(f"Não consegui abrir processo {processo.numero}.")
                return None

        page.wait_for_load_state("networkidle", timeout=15000)

        # No PJe, as peças aparecem numa timeline ou lista de movimentações.
        # A última intimação geralmente é a primeira da lista (ordem decrescente).

        self.log("Localizando última peça/intimação...")

        seletores_peca = [
            "a[href*='download'][href*='.pdf']",
            "a[onclick*='abrirDocumento']",
            "a.btn-acao:has-text('Baixar')",
            "i.fa-file-pdf-o",
        ]

        download_path: Path | None = None
        for sel in seletores_peca:
            try:
                with page.expect_download(timeout=15000) as dl_info:
                    page.locator(sel).first.click(timeout=4000)
                download = dl_info.value
                nome_seguro = (
                    processo.numero.replace("/", "-").replace(".", "-").replace(" ", "_")
                )
                destino = self.config.downloads_dir / f"{nome_seguro}-ultima.pdf"
                destino.parent.mkdir(parents=True, exist_ok=True)
                download.save_as(str(destino))
                download_path = destino
                self.log(f"PDF salvo em: {destino}")
                break
            except (PWTimeout, Exception) as exc:
                self.log(f"Tentativa com '{sel}' falhou: {exc}")
                continue

        return download_path

    # ---------- peticionar ----------

    def abrir_tela_peticionamento(self, processo: ProcessoPendente) -> bool:
        """Navega até a tela 'Peticionar' do processo. NÃO submete.

        O advogado é quem revisa a peça pré-anexada e clica em "Assinar".
        """
        page = self._page
        assert page is not None

        self.log(f"Abrindo tela de peticionamento de {processo.numero}...")

        if processo.url:
            page.goto(processo.url)

        try:
            page.locator("text=/Peticionar( Avulso)?/i").first.click(timeout=8000)
            page.wait_for_load_state("networkidle", timeout=15000)
            return True
        except (PWTimeout, Exception) as exc:
            self.log(f"Não consegui abrir tela de peticionamento: {exc}")
            return False

    def anexar_e_preencher(
        self,
        arquivo_peticao: Path,
        tipo_documento: str = "Petição",
        descricao: str = "",
    ) -> bool:
        """Faz upload da peça e preenche metadados.

        IMPORTANTE: este método PARA aqui. NÃO clica em "Assinar e Protocolar".
        O advogado faz isso manualmente, autorizando o uso do certificado.
        """
        page = self._page
        assert page is not None

        try:
            self.log(f"Anexando arquivo: {arquivo_peticao}")
            input_arquivo = page.locator("input[type='file']").first
            input_arquivo.set_input_files(str(arquivo_peticao))
            page.wait_for_timeout(2000)

            if tipo_documento:
                try:
                    page.locator("select[name*='tipo' i]").first.select_option(
                        label=tipo_documento
                    )
                except Exception:
                    self.log(f"Não consegui selecionar tipo '{tipo_documento}'.")

            if descricao:
                try:
                    page.locator("input[name*='descricao' i]").first.fill(descricao)
                except Exception:
                    self.log("Não consegui preencher descrição.")

            self.log(
                "✓ Peça anexada. AGORA É COM VOCÊ: revise no navegador e clique "
                "em 'Assinar e Protocolar' quando estiver pronto."
            )
            return True
        except Exception as exc:
            self.log(f"Falha ao anexar/preencher: {exc}")
            return False

    # ---------- utilidades ----------

    @property
    def page(self) -> Page:
        assert self._page is not None
        return self._page
