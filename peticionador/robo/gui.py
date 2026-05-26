"""Interface gráfica do Peticionador.

Usa tkinter (já vem com Python) — não precisa instalar nada extra.
"""

from __future__ import annotations

import queue
import threading
from datetime import datetime
from pathlib import Path
from tkinter import (
    BOTH,
    END,
    LEFT,
    RIGHT,
    StringVar,
    Tk,
    X,
    Y,
    filedialog,
    messagebox,
    ttk,
)

# imports relativos com fallback para execução direta
try:
    from .gerador import gerar_manifestacao
    from .pdf_utils import extrair_texto
    from .docx_utils import md_para_docx
    from .pje_automator import ConfigPJe, PJeRobot
    from .eproc_automator import ConfigEproc, EprocRobot
except ImportError:
    from gerador import gerar_manifestacao
    from pdf_utils import extrair_texto
    from docx_utils import md_para_docx
    from pje_automator import ConfigPJe, PJeRobot
    from eproc_automator import ConfigEproc, EprocRobot


RAIZ = Path(__file__).resolve().parent.parent
MODELOS_DIR = RAIZ / "modelos"
PROCESSOS_DIR = RAIZ / "processos"
SAIDA_DIR = RAIZ / "saida"
PERFIL_CHROME_DIR = RAIZ / ".perfil-chrome"


class App:
    def __init__(self, root: Tk):
        self.root = root
        root.title("Peticionador — Automação de Manifestações")
        root.geometry("900x700")

        self.log_queue: queue.Queue[str] = queue.Queue()
        self._worker_thread: threading.Thread | None = None
        self._after_id: str | None = None
        self._destruido = False

        # Garante que o polling do log_queue para quando a janela fecha,
        # evitando "invalid command name" no after() pós-destroy.
        root.protocol("WM_DELETE_WINDOW", self._fechar)

        self._montar_ui()
        self._processar_log_queue()

    def _fechar(self):
        self._destruido = True
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
        try:
            self.root.destroy()
        except Exception:
            pass

    def _montar_ui(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=BOTH, expand=True, padx=8, pady=8)

        # --- Aba 1: Gerar de PDF local (modo seguro, sempre funciona) ---
        aba1 = ttk.Frame(notebook)
        notebook.add(aba1, text="1) Gerar de PDF baixado")
        self._montar_aba_local(aba1)

        # --- Aba 2: Automação PJe ---
        aba2 = ttk.Frame(notebook)
        notebook.add(aba2, text="2) Automatizar PJe")
        self._montar_aba_pje(aba2)

        # --- Aba 3: Automação eproc ---
        aba3 = ttk.Frame(notebook)
        notebook.add(aba3, text="3) Automatizar eproc")
        self._montar_aba_eproc(aba3)

        # --- Log na parte inferior ---
        frame_log = ttk.LabelFrame(self.root, text="Log de execução")
        frame_log.pack(fill=BOTH, expand=False, padx=8, pady=(0, 8))

        self.log_text = ttk.Treeview(
            frame_log, columns=("hora", "msg"), show="headings", height=10
        )
        self.log_text.heading("hora", text="Hora")
        self.log_text.heading("msg", text="Mensagem")
        self.log_text.column("hora", width=80, stretch=False)
        self.log_text.column("msg", width=800)
        scrollbar = ttk.Scrollbar(frame_log, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

    # ---------- aba 1: PDF local ----------

    def _montar_aba_local(self, parent):
        ttk.Label(
            parent,
            text=(
                "MODO SEGURO: você baixa o PDF do tribunal manualmente, "
                "joga aqui, e o robô gera a peça.\n"
                "Esse modo funciona em QUALQUER sistema (PJe, eproc, ESAJ, Projudi)."
            ),
            wraplength=850,
            justify=LEFT,
        ).pack(anchor="w", padx=10, pady=10)

        frame = ttk.Frame(parent)
        frame.pack(fill=X, padx=10, pady=5)

        # PDF do processo
        ttk.Label(frame, text="PDF do processo:").grid(row=0, column=0, sticky="w", pady=4)
        self.var_pdf = StringVar()
        ttk.Entry(frame, textvariable=self.var_pdf, width=70).grid(row=0, column=1, padx=4)
        ttk.Button(frame, text="Escolher...", command=self._escolher_pdf).grid(row=0, column=2)

        # Modelo
        ttk.Label(frame, text="Modelo (.md):").grid(row=1, column=0, sticky="w", pady=4)
        self.var_modelo = StringVar()
        self.combo_modelo = ttk.Combobox(frame, textvariable=self.var_modelo, width=68)
        self.combo_modelo.grid(row=1, column=1, padx=4)
        self.combo_modelo["values"] = self._listar_modelos()
        ttk.Button(frame, text="Atualizar lista", command=self._atualizar_modelos).grid(
            row=1, column=2
        )

        # Tipo de peça
        ttk.Label(frame, text="Tipo de peça:").grid(row=2, column=0, sticky="w", pady=4)
        self.var_tipo = StringVar(value="Réplica à Contestação")
        ttk.Combobox(
            frame,
            textvariable=self.var_tipo,
            values=[
                "Contestação",
                "Réplica à Contestação",
                "Tréplica",
                "Recurso de Apelação",
                "Contrarrazões de Apelação",
                "Embargos de Declaração",
                "Agravo de Instrumento",
                "Agravo Interno",
                "Cumprimento de Sentença",
                "Impugnação ao Cumprimento",
                "Manifestação sobre Laudo Pericial",
                "Memoriais",
                "Alegações Finais",
                "Petição Simples",
            ],
            width=68,
        ).grid(row=2, column=1, padx=4)

        # Instruções extras
        ttk.Label(frame, text="Instruções extras:").grid(row=3, column=0, sticky="nw", pady=4)
        self.txt_instrucoes = ttk.Entry(frame, width=70)
        self.txt_instrucoes.grid(row=3, column=1, padx=4)

        # Botão gerar
        ttk.Button(
            parent,
            text="🚀 Gerar manifestação",
            command=self._executar_gerar_local,
        ).pack(pady=20)

        ttk.Label(
            parent,
            text=(
                "O arquivo .docx ficará em saida/ pronto pra você revisar e protocolar "
                "manualmente no PJe/eproc."
            ),
            foreground="gray",
        ).pack(pady=5)

    def _escolher_pdf(self):
        arq = filedialog.askopenfilename(
            title="Escolha o PDF do processo",
            filetypes=[("PDF", "*.pdf"), ("Todos", "*.*")],
            initialdir=str(PROCESSOS_DIR),
        )
        if arq:
            self.var_pdf.set(arq)

    def _listar_modelos(self) -> list[str]:
        MODELOS_DIR.mkdir(parents=True, exist_ok=True)
        return [str(p.relative_to(RAIZ)) for p in MODELOS_DIR.glob("*.md")]

    def _atualizar_modelos(self):
        self.combo_modelo["values"] = self._listar_modelos()

    def _executar_gerar_local(self):
        pdf = self.var_pdf.get().strip()
        modelo = self.var_modelo.get().strip()
        tipo = self.var_tipo.get().strip()
        extras = self.txt_instrucoes.get().strip()

        if not pdf or not modelo:
            messagebox.showerror("Faltam dados", "Selecione PDF e modelo.")
            return

        self._rodar_em_thread(
            lambda: self._gerar_local_thread(Path(pdf), Path(modelo), tipo, extras)
        )

    def _gerar_local_thread(
        self, pdf: Path, modelo: Path, tipo: str, extras: str
    ):
        self._log(f"Lendo PDF: {pdf.name}")
        texto = extrair_texto(pdf)
        self._log(f"Extraídos {len(texto)} caracteres do PDF.")

        nome_base = pdf.stem
        self._log(f"Chamando Claude para gerar {tipo}...")

        SAIDA_DIR.mkdir(parents=True, exist_ok=True)
        if not modelo.is_absolute():
            modelo = RAIZ / modelo

        resultado = gerar_manifestacao(
            modelo_md=modelo,
            conteudo_processo=texto,
            tipo_peca=tipo,
            instrucoes_extras=extras,
            saida_dir=SAIDA_DIR,
            nome_base=nome_base,
        )

        if not resultado.sucesso:
            self._log(f"❌ ERRO: {resultado.erro}")
            self._alerta_erro("Falha", resultado.erro or "Erro desconhecido")
            return

        self._log(f"✓ Markdown gerado: {resultado.caminho_markdown}")
        self._log("Convertendo para .docx...")

        docx_path = SAIDA_DIR / f"{nome_base}.docx"
        md_para_docx(resultado.caminho_markdown, docx_path, titulo=tipo.upper())
        self._log(f"✓ DOCX gerado: {docx_path}")

        self._alerta_info(
            "Pronto!",
            f"Peça gerada em:\n{docx_path}\n\nREVISE antes de protocolar.",
        )

    # ---------- aba 2: PJe ----------

    def _montar_aba_pje(self, parent):
        ttk.Label(
            parent,
            text=(
                "MODO AUTOMAÇÃO: o robô abre o navegador, você faz login com certificado, "
                "e ele assume daí.\n"
                "⚠️ Experimental: seletores podem precisar de ajuste pro seu tribunal."
            ),
            wraplength=850,
            justify=LEFT,
        ).pack(anchor="w", padx=10, pady=10)

        frame = ttk.Frame(parent)
        frame.pack(fill=X, padx=10, pady=5)

        ttk.Label(frame, text="URL do PJe do seu tribunal:").grid(
            row=0, column=0, sticky="w", pady=4
        )
        self.var_url_pje = StringVar(value="https://pje.tjmg.jus.br/pje/login.seam")
        ttk.Entry(frame, textvariable=self.var_url_pje, width=70).grid(row=0, column=1, padx=4)

        ttk.Label(frame, text="Modelo padrão:").grid(row=1, column=0, sticky="w", pady=4)
        self.var_modelo_pje = StringVar()
        self.combo_modelo_pje = ttk.Combobox(
            frame, textvariable=self.var_modelo_pje, width=68
        )
        self.combo_modelo_pje.grid(row=1, column=1, padx=4)
        self.combo_modelo_pje["values"] = self._listar_modelos()

        ttk.Label(frame, text="Tipo de peça:").grid(row=2, column=0, sticky="w", pady=4)
        self.var_tipo_pje = StringVar(value="Réplica à Contestação")
        ttk.Entry(frame, textvariable=self.var_tipo_pje, width=70).grid(
            row=2, column=1, padx=4
        )

        ttk.Label(frame, text="Máx. processos por execução:").grid(
            row=3, column=0, sticky="w", pady=4
        )
        self.var_max_pje = StringVar(value="5")
        ttk.Entry(frame, textvariable=self.var_max_pje, width=10).grid(
            row=3, column=1, sticky="w", padx=4
        )

        botoes = ttk.Frame(parent)
        botoes.pack(pady=20)

        ttk.Button(
            botoes,
            text="🌐 Abrir navegador (você loga)",
            command=self._executar_pje,
        ).pack(side=LEFT, padx=5)

    def _executar_pje(self):
        modelo = self.var_modelo_pje.get().strip()
        if not modelo:
            messagebox.showerror("Falta modelo", "Selecione um modelo padrão primeiro.")
            return

        url = self.var_url_pje.get().strip()
        tipo = self.var_tipo_pje.get().strip()
        try:
            max_p = int(self.var_max_pje.get())
        except ValueError:
            max_p = 5

        modelo_path = Path(modelo) if Path(modelo).is_absolute() else RAIZ / modelo

        self._rodar_em_thread(
            lambda: self._executar_pje_thread(url, modelo_path, tipo, max_p)
        )

    def _executar_pje_thread(self, url: str, modelo: Path, tipo: str, max_p: int):
        config = ConfigPJe(
            url_base=url,
            chrome_user_data=PERFIL_CHROME_DIR / "pje",
            downloads_dir=PROCESSOS_DIR,
        )

        with PJeRobot(config, log=self._log) as robo:
            try:
                robo.aguardar_login_manual(timeout_segundos=600)
            except TimeoutError as exc:
                self._log(f"❌ {exc}")
                return

            pendentes = robo.listar_pendentes(max_processos=max_p)
            if not pendentes:
                self._log("Nenhum processo pendente encontrado.")
                self._alerta_info("Vazio", "Nenhum processo pendente.")
                return

            for i, processo in enumerate(pendentes, 1):
                self._log(f"\n=== {i}/{len(pendentes)}: {processo.numero} ===")

                pdf = robo.baixar_ultima_peca(processo)
                if not pdf:
                    self._log("Pulando — não consegui baixar PDF.")
                    continue

                texto = extrair_texto(pdf)
                self._log(f"Extraídos {len(texto)} caracteres. Gerando peça...")

                resultado = gerar_manifestacao(
                    modelo_md=modelo,
                    conteudo_processo=texto,
                    tipo_peca=tipo,
                    instrucoes_extras="",
                    saida_dir=SAIDA_DIR,
                    nome_base=processo.numero.replace("/", "-").replace(".", "-"),
                )

                if not resultado.sucesso:
                    self._log(f"❌ Falha na geração: {resultado.erro}")
                    continue

                docx_path = resultado.caminho_markdown.with_suffix(".docx")
                md_para_docx(resultado.caminho_markdown, docx_path, titulo=tipo.upper())
                self._log(f"✓ Peça pronta: {docx_path}")

                self._log("Abrindo tela de peticionamento...")
                if robo.abrir_tela_peticionamento(processo):
                    robo.anexar_e_preencher(
                        arquivo_peticao=docx_path, tipo_documento=tipo
                    )
                    self._log(
                        "⏸️ PARANDO AQUI. Revise no navegador e clique em "
                        "'Assinar e Protocolar' manualmente. Quando terminar, "
                        "feche a aba para continuar."
                    )
                    # Bloqueia até o advogado confirmar que protocolou.
                    self._confirmar_e_esperar(
                        f"Processo {processo.numero}",
                        "Peça anexada. Revise no navegador e ASSINE manualmente.\n\n"
                        "Clique OK aqui depois de protocolar para ir ao próximo.",
                    )

            self._log("\n=== Fim ===")

    # ---------- aba 3: eproc ----------

    def _montar_aba_eproc(self, parent):
        ttk.Label(
            parent,
            text=(
                "MODO AUTOMAÇÃO eproc: similar ao PJe, mas para tribunais que usam eproc "
                "(TRF4, TJSC, TJRS etc).\n⚠️ Experimental."
            ),
            wraplength=850,
            justify=LEFT,
        ).pack(anchor="w", padx=10, pady=10)

        frame = ttk.Frame(parent)
        frame.pack(fill=X, padx=10, pady=5)

        ttk.Label(frame, text="URL do eproc:").grid(row=0, column=0, sticky="w", pady=4)
        self.var_url_eproc = StringVar(value="https://eproc.trf4.jus.br/eproc2trf4/")
        ttk.Entry(frame, textvariable=self.var_url_eproc, width=70).grid(
            row=0, column=1, padx=4
        )

        ttk.Label(frame, text="Modelo:").grid(row=1, column=0, sticky="w", pady=4)
        self.var_modelo_eproc = StringVar()
        ttk.Combobox(
            frame,
            textvariable=self.var_modelo_eproc,
            values=self._listar_modelos(),
            width=68,
        ).grid(row=1, column=1, padx=4)

        ttk.Label(frame, text="Tipo de peça:").grid(row=2, column=0, sticky="w", pady=4)
        self.var_tipo_eproc = StringVar(value="Manifestação")
        ttk.Entry(frame, textvariable=self.var_tipo_eproc, width=70).grid(
            row=2, column=1, padx=4
        )

        ttk.Button(
            parent,
            text="🌐 Abrir navegador (você loga)",
            command=self._executar_eproc,
        ).pack(pady=20)

    def _executar_eproc(self):
        modelo = self.var_modelo_eproc.get().strip()
        if not modelo:
            messagebox.showerror("Falta modelo", "Selecione um modelo.")
            return

        url = self.var_url_eproc.get().strip()
        tipo = self.var_tipo_eproc.get().strip()
        modelo_path = Path(modelo) if Path(modelo).is_absolute() else RAIZ / modelo

        self._rodar_em_thread(
            lambda: self._executar_eproc_thread(url, modelo_path, tipo)
        )

    def _executar_eproc_thread(self, url: str, modelo: Path, tipo: str):
        config = ConfigEproc(
            url_base=url,
            chrome_user_data=PERFIL_CHROME_DIR / "eproc",
            downloads_dir=PROCESSOS_DIR,
        )

        with EprocRobot(config, log=self._log) as robo:
            try:
                robo.aguardar_login_manual(timeout_segundos=600)
            except TimeoutError as exc:
                self._log(f"❌ {exc}")
                return

            pendentes = robo.listar_pendentes(max_processos=10)
            for processo in pendentes:
                self._log(f"\n=== {processo.numero} ===")
                pdf = robo.baixar_ultimo_evento(processo)
                if not pdf:
                    continue

                texto = extrair_texto(pdf)
                resultado = gerar_manifestacao(
                    modelo_md=modelo,
                    conteudo_processo=texto,
                    tipo_peca=tipo,
                    instrucoes_extras="",
                    saida_dir=SAIDA_DIR,
                    nome_base=processo.numero.replace("/", "-").replace(".", "-"),
                )
                if not resultado.sucesso:
                    self._log(f"❌ {resultado.erro}")
                    continue

                docx_path = resultado.caminho_markdown.with_suffix(".docx")
                md_para_docx(resultado.caminho_markdown, docx_path, titulo=tipo.upper())

                if robo.abrir_peticionamento(processo):
                    robo.anexar_e_preencher(docx_path, tipo_evento=tipo)
                    self._confirmar_e_esperar(
                        f"{processo.numero}",
                        "Peça anexada. Revise e assine no navegador.",
                    )

    # ---------- log / threading ----------

    def _log(self, msg: str):
        self.log_queue.put(msg)

    # Diálogos de fora da main thread devem ser agendados via `after()`, porque
    # tkinter não é thread-safe.
    def _alerta_info(self, titulo: str, msg: str):
        self.root.after(0, lambda: messagebox.showinfo(titulo, msg))

    def _alerta_erro(self, titulo: str, msg: str):
        self.root.after(0, lambda: messagebox.showerror(titulo, msg))

    def _alerta_aviso(self, titulo: str, msg: str):
        self.root.after(0, lambda: messagebox.showwarning(titulo, msg))

    def _confirmar_e_esperar(self, titulo: str, msg: str) -> None:
        """Mostra info da worker thread e bloqueia até o usuário fechar."""
        evento = threading.Event()

        def mostrar():
            messagebox.showinfo(titulo, msg)
            evento.set()

        self.root.after(0, mostrar)
        evento.wait()

    def _processar_log_queue(self):
        if self._destruido:
            return
        try:
            while True:
                msg = self.log_queue.get_nowait()
                hora = datetime.now().strftime("%H:%M:%S")
                self.log_text.insert("", END, values=(hora, msg))
                children = self.log_text.get_children()
                if children:
                    self.log_text.see(children[-1])
        except queue.Empty:
            pass
        except Exception:
            # widget destruído entre o início do método e agora — desiste em silêncio.
            self._destruido = True
            return
        try:
            self._after_id = self.root.after(100, self._processar_log_queue)
        except Exception:
            self._destruido = True

    def _rodar_em_thread(self, fn):
        if self._worker_thread and self._worker_thread.is_alive():
            messagebox.showwarning("Ocupado", "Já tem uma operação em andamento.")
            return

        def alvo():
            try:
                fn()
            except Exception as exc:
                import traceback
                self._log(f"❌ Erro: {exc}")
                self._log(traceback.format_exc())
                self._alerta_erro("Erro inesperado", f"{type(exc).__name__}: {exc}")

        self._worker_thread = threading.Thread(target=alvo, daemon=True)
        self._worker_thread.start()


def main():
    root = Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
