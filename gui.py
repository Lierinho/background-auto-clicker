"""Auto Clicker com interface gráfica (em inglês), com perfis.

F6 inicia, F7 para (o programa continua aberto). Minimizar envia para a bandeja.
Perfis (janela do jogo + 3 teclas) ficam salvos em settings.json, ao lado do .exe.
"""

import copy
import ctypes
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

import pystray
from PIL import ImageTk

from autoclicker import icone, perfis
from autoclicker.motor import Motor, Tecla
from autoclicker.perfis import CODIGO, MAX_MS, MIN_MS, NUM_TECLAS, OPCOES_TECLAS, ROTULO

SEGURAR_MS = 20
VERMELHO, VERDE_TXT, AMARELO = "#b42318", "#1a7f37", "#9a6700"

TEMAS = {
    False: {"fundo": "#2e333b", "texto": "#e8eaed", "status": "STOPPED",
            "detalhe": "Press F6 to start", "icone": icone.CINZA},
    True: {"fundo": "#1d8a4a", "texto": "#ffffff", "status": "RUNNING",
           "detalhe": "Press F7 to stop", "icone": icone.VERDE},
}


def pasta_programa():
    if getattr(sys, "frozen", False):          # rodando como .exe
        return Path(sys.executable).parent
    return Path(__file__).parent


ARQUIVO_CONFIG = pasta_programa() / "settings.json"


def legivel(ms):
    return f"{ms} ms" if ms < 1000 else f"{ms / 1000:g} s"


def teclas_do_perfil(perfil):
    return [Tecla(s["key"], s["interval"], SEGURAR_MS) for s in perfil["keys"] if s["enabled"]]


class App:
    def __init__(self):
        self.fila = queue.Queue()
        self.tray = None
        self.ativo = False
        self.estado = {}
        self.cfg = perfis.carregar(ARQUIVO_CONFIG)

        self.root = tk.Tk()
        self.root.title("Auto Clicker")
        self.root.resizable(False, False)
        self._icone_tk = ImageTk.PhotoImage(icone.imagem(icone.VERDE, 64))
        self.root.iconphoto(True, self._icone_tk)
        self._montar()
        self._preencher()

        self.root.protocol("WM_DELETE_WINDOW", self.sair)
        self.root.bind("<Unmap>", self._ao_minimizar)

        perfil = self.perfil_atual
        self.motor = Motor(perfil["window"], teclas_do_perfil(perfil),
                           ao_mudar=lambda e: self.fila.put(("estado", e)))
        self.motor.start()
        self.root.after(100, self._processar_fila)

    @property
    def nome_atual(self):
        return self.cfg["active_profile"]

    @property
    def perfil_atual(self):
        return self.cfg["profiles"][self.nome_atual]

    # --- Montagem da tela ----------------------------------------------------
    def _montar(self):
        self.pintaveis = []   # widgets que mudam de cor com o estado

        topo = tk.Frame(self.root, padx=24, pady=18)
        topo.pack(fill="x")
        self.pintaveis.append(topo)
        self.lbl_status = tk.Label(topo, font=("Segoe UI", 22, "bold"))
        self.lbl_status.pack()
        self.lbl_detalhe = tk.Label(topo, font=("Segoe UI", 11))
        self.lbl_detalhe.pack()
        self.lbl_jogo = tk.Label(topo, font=("Segoe UI", 9))
        self.lbl_jogo.pack(pady=(8, 0))
        self.lbl_toques = tk.Label(topo, font=("Segoe UI", 9))
        self.lbl_toques.pack()
        self.pintaveis += [self.lbl_status, self.lbl_detalhe, self.lbl_jogo, self.lbl_toques]

        c = tk.Frame(self.root, bg="white", padx=20, pady=14)
        c.pack(fill="both", padx=14, pady=(0, 10))
        fonte = ("Segoe UI", 9)

        def titulo(texto, topo=6):
            tk.Label(c, text=texto, bg="white", fg="#1f2328",
                     font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", pady=(topo, 2))

        def texto(pai, t, **kw):
            lbl = tk.Label(pai, text=t, bg="white", fg="#1f2328", font=fonte)
            lbl.pack(side="left", **kw)
            return lbl

        # Perfil
        titulo("Profile", topo=0)
        f = tk.Frame(c, bg="white")
        f.pack(fill="x", pady=1)
        self.cmb_perfil = ttk.Combobox(f, state="readonly", width=22, font=fonte)
        self.cmb_perfil.pack(side="left")
        self.cmb_perfil.bind("<<ComboboxSelected>>", lambda _e: self._trocar_perfil())
        for rotulo, acao in (("Delete", self._excluir), ("Rename", self._renomear),
                             ("New", self._novo)):
            tk.Button(f, text=rotulo, command=acao, font=("Segoe UI", 8),
                      padx=6).pack(side="right", padx=(4, 0))

        f = tk.Frame(c, bg="white")
        f.pack(fill="x", pady=(6, 1))
        texto(f, "Game window title contains")
        self.var_janela = tk.StringVar()
        e = tk.Entry(f, textvariable=self.var_janela, width=20, font=fonte, relief="solid", bd=1)
        e.pack(side="left", padx=(8, 0))
        e.bind("<Return>", lambda _e: self._aplicar())
        self.ent_janela = e

        # Atalhos
        titulo("Hotkeys (work from any window)", topo=12)
        for k, t in (("F6", "Start sending keys"),
                     ("F7", "Stop sending keys (the program stays open)")):
            f = tk.Frame(c, bg="white")
            f.pack(fill="x", pady=1)
            tk.Label(f, text=k, bg="#eef0f3", fg="#1f2328", width=6,
                     font=("Consolas", 9, "bold")).pack(side="left")
            texto(f, t, padx=8)

        # Teclas
        titulo("Keys sent to the game", topo=12)
        self.linhas = []
        nomes = [rotulo for rotulo, _ in OPCOES_TECLAS]
        for i in range(NUM_TECLAS):
            f = tk.Frame(c, bg="white")
            f.pack(fill="x", pady=2)
            var_on = tk.BooleanVar()
            tk.Checkbutton(f, variable=var_on, bg="white", activebackground="white",
                           command=self._atualizar_linhas).pack(side="left")
            cmb = ttk.Combobox(f, state="readonly", values=nomes, width=11, font=fonte)
            cmb.pack(side="left")
            lbl_every = texto(f, "every", padx=(8, 4))
            var_ms = tk.StringVar()
            ent = tk.Entry(f, textvariable=var_ms, width=8, justify="right", font=fonte,
                           relief="solid", bd=1)
            ent.pack(side="left")
            ent.bind("<Return>", lambda _e: self._aplicar())
            lbl_ms = texto(f, "ms", padx=(4, 6))
            lbl_leg = tk.Label(f, bg="white", fg="#59636e", font=("Segoe UI", 8))
            lbl_leg.pack(side="left")
            linha = {"on": var_on, "cmb": cmb, "ms": var_ms, "ent": ent,
                     "lbls": (lbl_every, lbl_ms), "leg": lbl_leg}
            var_ms.trace_add("write", lambda *_a, l=linha: self._mostrar_legivel(l))
            self.linhas.append(linha)

        f = tk.Frame(c, bg="white")
        f.pack(fill="x", pady=(10, 0))
        tk.Button(f, text="Apply & Save", command=self._aplicar).pack(side="left")
        self.lbl_aviso = tk.Label(f, text="", bg="white", font=("Segoe UI", 8),
                                  wraplength=280, justify="left", anchor="w")
        self.lbl_aviso.pack(side="left", padx=8, fill="x")

        tk.Label(c, bg="white", fg="#59636e", font=("Segoe UI", 8), justify="left",
                 wraplength=400, anchor="w",
                 text="Uncheck a key to disable it. Changes apply immediately, even while "
                      "running. Keys are sent straight to the game, even when it is behind "
                      "other windows; don't minimize the game. Minimizing this program "
                      "sends it to the system tray, where it keeps working."
                 ).pack(fill="x", pady=(10, 0))

        botoes = tk.Frame(self.root, padx=14)
        botoes.pack(fill="x", pady=(0, 14))
        self.pintaveis.append(botoes)
        self.btn_iniciar = tk.Button(botoes, text="Start (F6)", width=14,
                                     command=lambda: self.motor.iniciar())
        self.btn_iniciar.pack(side="left", expand=True)
        self.btn_parar = tk.Button(botoes, text="Stop (F7)", width=14,
                                   command=lambda: self.motor.parar())
        self.btn_parar.pack(side="left", expand=True)

        self._pintar()

    def _pintar(self):
        tema = TEMAS[self.ativo]
        self.root.configure(bg=tema["fundo"])
        for w in self.pintaveis:
            w.configure(bg=tema["fundo"])
            if isinstance(w, tk.Label):
                w.configure(fg=tema["texto"])
        self.lbl_status.configure(text=tema["status"])
        self.lbl_detalhe.configure(text=tema["detalhe"])
        self.btn_iniciar.configure(state="disabled" if self.ativo else "normal")
        self.btn_parar.configure(state="normal" if self.ativo else "disabled")

    # --- Campos da tela <-> perfil -------------------------------------------
    def _preencher(self):
        """Mostra o perfil ativo nos campos."""
        self.cmb_perfil.configure(values=sorted(self.cfg["profiles"], key=str.lower))
        self.cmb_perfil.set(self.nome_atual)
        perfil = self.perfil_atual
        self.var_janela.set(perfil["window"])
        self.ent_janela.configure(bg="white")
        for linha, s in zip(self.linhas, perfil["keys"]):
            linha["on"].set(s["enabled"])
            linha["cmb"].set(ROTULO[s["key"]])
            linha["ms"].set(str(s["interval"]))
            linha["ent"].configure(bg="white")
        self._atualizar_linhas()

    def _atualizar_linhas(self):
        """Deixa em cinza as teclas desativadas."""
        for linha in self.linhas:
            cor = "#1f2328" if linha["on"].get() else "#a0a7b0"
            for lbl in linha["lbls"]:
                lbl.configure(fg=cor)
            linha["ent"].configure(fg=cor)

    def _mostrar_legivel(self, linha):
        t = linha["ms"].get().strip()
        linha["leg"].configure(text=f"({legivel(int(t))})" if t.isdigit() and int(t) >= 1000 else "")

    def _ler_campos(self):
        """Lê e valida a tela. Devolve (perfil, None) ou (None, mensagem de erro)."""
        erros = []
        janela = self.var_janela.get().strip()
        self.ent_janela.configure(bg="white" if janela else "#ffd7d5")
        if not janela:
            erros.append("Enter part of the game window title.")

        teclas = []
        intervalo_ruim = False
        for i, linha in enumerate(self.linhas, 1):
            t = linha["ms"].get().strip()
            ok = t.isdigit() and MIN_MS <= int(t) <= MAX_MS
            linha["ent"].configure(bg="white" if ok else "#ffd7d5")
            intervalo_ruim |= not ok
            teclas.append({"key": CODIGO[linha["cmb"].get()],
                           "interval": int(t) if ok else 0,
                           "enabled": linha["on"].get()})
        if intervalo_ruim:
            erros.append(f"Intervals must be whole numbers from {MIN_MS} to {MAX_MS:,} ms.")

        ativas = [s["key"] for s in teclas if s["enabled"]]
        if len(ativas) != len(set(ativas)):
            erros.append("Two enabled keys are the same; pick different keys.")

        if erros:
            return None, " ".join(erros)
        return {"window": janela, "keys": teclas}, None

    def _aplicar(self):
        perfil, erro = self._ler_campos()
        if erro:
            self._aviso(erro, VERMELHO)
            return
        self.cfg["profiles"][self.nome_atual] = perfil
        self.motor.configurar(perfil["window"], teclas_do_perfil(perfil))
        if self._salvar():
            n = sum(s["enabled"] for s in perfil["keys"])
            extra = "" if n else " No keys are enabled, so nothing will be sent."
            self._aviso("Applied and saved." + extra, AMARELO if not n else VERDE_TXT)
        self.root.focus_set()

    def _salvar(self):
        try:
            perfis.salvar(ARQUIVO_CONFIG, self.cfg)
            return True
        except OSError:
            self._aviso("Applied, but could not save settings.json "
                        "(folder is read-only?).", AMARELO)
            return False

    def _aviso(self, texto, cor):
        self.lbl_aviso.configure(text=texto, fg=cor)
        if hasattr(self, "_aviso_id"):
            self.root.after_cancel(self._aviso_id)
        self._aviso_id = self.root.after(6000, lambda: self.lbl_aviso.configure(text=""))

    # --- Perfis ----------------------------------------------------------------
    def _usar_perfil(self, nome):
        self.cfg["active_profile"] = nome
        self._preencher()
        perfil = self.perfil_atual
        self.motor.configurar(perfil["window"], teclas_do_perfil(perfil))
        self._salvar()

    def _trocar_perfil(self):
        nome = self.cmb_perfil.get()
        if nome != self.nome_atual:
            self._usar_perfil(nome)
            self._aviso(f"Profile “{nome}” loaded.", VERDE_TXT)

    def _pedir_nome(self, titulo, inicial=""):
        nome = simpledialog.askstring(titulo, "Profile name:", initialvalue=inicial,
                                      parent=self.root)
        if nome is None:
            return None
        nome = nome.strip()
        if not nome:
            self._aviso("The profile name can't be empty.", VERMELHO)
            return None
        if nome in self.cfg["profiles"] and nome != inicial:
            self._aviso(f"A profile named “{nome}” already exists.", VERMELHO)
            return None
        return nome

    def _novo(self):
        nome = self._pedir_nome("New profile")
        if not nome:
            return
        # Começa como cópia do que está na tela (se for válido) ou do perfil atual.
        perfil, erro = self._ler_campos()
        self.cfg["profiles"][nome] = perfil if not erro else copy.deepcopy(self.perfil_atual)
        self._usar_perfil(nome)
        self._aviso(f"Profile “{nome}” created as a copy. Edit it and press Apply & Save.",
                    VERDE_TXT)

    def _renomear(self):
        antigo = self.nome_atual
        nome = self._pedir_nome("Rename profile", antigo)
        if not nome or nome == antigo:
            return
        self.cfg["profiles"] = {(nome if k == antigo else k): v
                                for k, v in self.cfg["profiles"].items()}
        self.cfg["active_profile"] = nome
        self._preencher()
        self._salvar()
        self._aviso(f"Renamed to “{nome}”.", VERDE_TXT)

    def _excluir(self):
        if len(self.cfg["profiles"]) == 1:
            self._aviso("You can't delete the only profile.", VERMELHO)
            return
        nome = self.nome_atual
        if not messagebox.askyesno("Delete profile",
                                   f"Delete the profile “{nome}”? This can't be undone.",
                                   parent=self.root):
            return
        del self.cfg["profiles"][nome]
        self._usar_perfil(sorted(self.cfg["profiles"], key=str.lower)[0])
        self._aviso(f"Profile “{nome}” deleted.", VERDE_TXT)

    # --- Estado vindo do motor -----------------------------------------------
    def _processar_fila(self):
        while not self.fila.empty():
            item = self.fila.get_nowait()
            if item[0] == "estado":
                self._atualizar(item[1])
            elif item[0] == "restaurar":
                self._restaurar()
            elif item[0] == "sair":
                self.sair()
                return
        self.root.after(100, self._processar_fila)

    def _atualizar(self, e):
        erro_novo = e["erro"] and e["erro"] != self.estado.get("erro")
        self.estado = e
        if e["ativo"] != self.ativo:
            self.ativo = e["ativo"]
            self._pintar()
            self._atualizar_tray()

        if e["jogo"]:
            self.lbl_jogo.configure(text=f"Game found: {e['jogo']}")
        else:
            self.lbl_jogo.configure(
                text=f"Waiting for a window titled “{self.perfil_atual['window']}”…")
        if e["toques"]:
            self.lbl_toques.configure(text="Keys sent:  " + "   ".join(
                f"{ROTULO.get(k, k)} {v}" for k, v in e["toques"]))
        else:
            self.lbl_toques.configure(text="No keys enabled in this profile")

        if erro_novo:
            messagebox.showerror("Auto Clicker", e["erro"], parent=self.root)

    # --- Bandeja ---------------------------------------------------------------
    def _ao_minimizar(self, evento):
        if evento.widget is self.root and self.root.state() == "iconic":
            self.root.after(10, self._ir_para_tray)

    def _ir_para_tray(self):
        self.root.withdraw()
        if self.tray:
            return
        menu = pystray.Menu(
            pystray.MenuItem("Open", lambda: self.fila.put(("restaurar",)), default=True),
            pystray.MenuItem("Start (F6)", lambda: self.motor.iniciar()),
            pystray.MenuItem("Stop (F7)", lambda: self.motor.parar()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit", lambda: self.fila.put(("sair",))),
        )
        tema = TEMAS[self.ativo]
        self.tray = pystray.Icon("autoclicker", icone.imagem(tema["icone"]),
                                 self._titulo_tray(), menu)
        situacao = ("It is RUNNING and still sending keys." if self.ativo
                    else "It is STOPPED. Press F6 to start.")

        def preparar(icon):
            icon.visible = True
            icon.notify(f"Auto Clicker is still open in the system tray "
                        f"(profile: {self.nome_atual}). {situacao}\n"
                        "F6 starts, F7 stops. Click the icon to open it.",
                        "Auto Clicker")

        threading.Thread(target=self.tray.run, kwargs={"setup": preparar},
                         daemon=True).start()

    def _titulo_tray(self):
        return f"Auto Clicker — {TEMAS[self.ativo]['status'].capitalize()} ({self.nome_atual})"

    def _atualizar_tray(self):
        if self.tray:
            self.tray.icon = icone.imagem(TEMAS[self.ativo]["icone"])
            self.tray.title = self._titulo_tray()

    def _parar_tray(self):
        if self.tray:
            self.tray.stop()
            self.tray = None

    def _restaurar(self):
        self._parar_tray()
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()
        self.root.focus_force()

    # --- Encerramento --------------------------------------------------------
    def sair(self):
        self.motor.encerrar()
        self.motor.join(timeout=1)
        self._parar_tray()
        self.root.destroy()

    def rodar(self):
        self.root.mainloop()


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)   # texto nítido em telas com zoom
    except (AttributeError, OSError):
        pass
    App().rodar()


if __name__ == "__main__":
    main()
