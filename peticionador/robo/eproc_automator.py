"""Automação do eproc (TRF4, TJSC, TJRS e outros).

O eproc é mais simples que o PJe:
- Login com usuário/senha + opção de certificado
- Interface tabular mais previsível
- Peticionamento via "Petição Avulsa"

⚠️ Mesma observação do PJe: seletores podem variar entre versões.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    TimeoutError as PWTimeout,
    sync_playwright,
)


@dataclass
class ConfigEproc:
    url_base: str  # ex: "https://eproc.trf4.jus.br/eproc2trf4/"
    chrome_user_data: Path | None = None
    downloads_dir: Path = field(default_factory=lambda: Path.cwd() / "processos")
    timeout_ms: int = 30000


@dataclass
class ProcessoEproc:
    numero: str
    classe: str = ""
    evento_pendente: str = ""
    url: str = ""


class EprocRobot:
    def __init__(self, config: ConfigEproc, log: Callable[[str], None] | None = None):
        self.config = config
        self.log = log or (lambda msg: print(f"[eproc] {msg}"))
        self._pw: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    def __enter__(self) -> "EprocRobot":
        self.iniciar()
        return self

    def __exit__(self, *_):
        self.fechar()

    def iniciar(self):
        self.log("Abrindo navegador...")
        self._pw = sync_playwright().start()

        if self.config.chrome_user_data:
            self.config.chrome_user_data.mkdir(parents=True, exist_ok=True)
            self._context = self._pw.chromium.launch_persistent_context(
                user_data_dir=str(self.config.chrome_user_data),
                headless=False,
                accept_downloads=True,
                args=["--start-maximized"],
                no_viewport=True,
            )
            self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
        else:
            self._browser = self._pw.chromium.launch(headless=False, args=["--start-maximized"])
            self._context = self._browser.new_context(accept_downloads=True, no_viewport=True)
            self._page = self._context.new_page()

        self._page.set_default_timeout(self.config.timeout_ms)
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

    def aguardar_login_manual(self, timeout_segundos: int = 300):
        """Espera o advogado logar (com certificado OU usuário/senha)."""
        self.log("Faça login no eproc. Aguardando...")
        page = self._page
        assert page is not None

        seletores_logado = [
            "text=/Menu Textual/i",
            "text=/Minhas Localizações/i",
            "a[href*='controlador.php?acao=advogado_geral']",
            "text=/Painel do Advogado/i",
        ]

        inicio = time.time()
        while time.time() - inicio < timeout_segundos:
            for sel in seletores_logado:
                try:
                    if page.locator(sel).first.is_visible(timeout=1500):
                        self.log("Login detectado.")
                        return
                except Exception:
                    continue
            time.sleep(2)

        raise TimeoutError(f"Login no eproc não detectado em {timeout_segundos}s.")

    def listar_pendentes(self, max_processos: int = 50) -> list[ProcessoEproc]:
        """No eproc, vai em 'Minhas Localizações' > 'Aguardando Manifestação' ou similar."""
        page = self._page
        assert page is not None

        self.log("Acessando lista de processos pendentes...")

        try:
            page.locator("text=/Minhas Localiza(çõ|co)es/i").first.click(timeout=8000)
            page.wait_for_load_state("networkidle")
            page.locator("text=/Aguardando|Pendente/i").first.click(timeout=8000)
            page.wait_for_load_state("networkidle")
        except Exception as exc:
            self.log(f"Não consegui navegar até pendentes: {exc}")
            return []

        pendentes: list[ProcessoEproc] = []
        linhas = page.locator("table.infraTable tbody tr").all()

        for linha in linhas[:max_processos]:
            try:
                link = linha.locator("a").first
                numero = link.inner_text().strip()
                href = link.get_attribute("href") or ""
                celulas = linha.locator("td").all()
                classe = celulas[1].inner_text().strip() if len(celulas) > 1 else ""
                evento = celulas[-1].inner_text().strip() if celulas else ""

                pendentes.append(
                    ProcessoEproc(
                        numero=numero, classe=classe, evento_pendente=evento, url=href
                    )
                )
            except Exception as exc:
                self.log(f"Erro processando linha: {exc}")

        self.log(f"Encontrados {len(pendentes)} processos.")
        return pendentes

    def baixar_ultimo_evento(self, processo: ProcessoEproc) -> Path | None:
        page = self._page
        assert page is not None

        if processo.url:
            page.goto(processo.url)
        page.wait_for_load_state("networkidle")

        try:
            with page.expect_download(timeout=15000) as dl_info:
                page.locator("a[href*='evento']").first.click()
            download = dl_info.value
            nome = processo.numero.replace("/", "-").replace(".", "-")
            destino = self.config.downloads_dir / f"{nome}-evento.pdf"
            destino.parent.mkdir(parents=True, exist_ok=True)
            download.save_as(str(destino))
            self.log(f"PDF baixado: {destino}")
            return destino
        except Exception as exc:
            self.log(f"Falha ao baixar: {exc}")
            return None

    def abrir_peticionamento(self, processo: ProcessoEproc) -> bool:
        page = self._page
        assert page is not None
        if processo.url:
            page.goto(processo.url)
        try:
            page.locator("text=/Peticionar|Pet(.)? Avulsa/i").first.click(timeout=8000)
            page.wait_for_load_state("networkidle")
            return True
        except Exception as exc:
            self.log(f"Não consegui abrir peticionamento: {exc}")
            return False

    def anexar_e_preencher(self, arquivo: Path, tipo_evento: str = "") -> bool:
        page = self._page
        assert page is not None
        try:
            page.locator("input[type='file']").first.set_input_files(str(arquivo))
            page.wait_for_timeout(2000)
            if tipo_evento:
                try:
                    page.locator("select[name*='evento' i]").first.select_option(
                        label=tipo_evento
                    )
                except Exception:
                    pass
            self.log(
                "✓ Peça anexada no eproc. Revise no navegador e clique em 'Salvar e Assinar'."
            )
            return True
        except Exception as exc:
            self.log(f"Falha: {exc}")
            return False

    @property
    def page(self) -> Page:
        assert self._page is not None
        return self._page
