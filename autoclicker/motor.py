"""Motor do auto clicker: roda numa thread própria, com os atalhos F6/F7.

A interface (gráfica ou de linha de comando) só chama iniciar()/parar()/encerrar()
e recebe o estado pelo callback `ao_mudar`, que é chamado na thread do motor.
"""

import queue
import random
import threading
import time

from . import janela, teclas
from .atalhos import Atalhos
from .teclas import ErroEnvio


class Tecla:
    """Uma tecla repetida com seu próprio intervalo."""

    def __init__(self, nome, intervalo, segurar=20):
        if intervalo < 1:
            raise ValueError(f"{nome}: o intervalo deve ser >= 1 ms")
        if not 0 <= segurar < intervalo:
            raise ValueError(f"{nome}: o tempo segurando deve ser menor que o intervalo")
        self.nome = nome.lower()
        self.vk = teclas.codigo(nome)
        self.intervalo = intervalo
        self.segurar = segurar
        self.proximo = 0.0      # quando apertar de novo (time.monotonic)
        self.solta_em = None    # quando soltar, se estiver apertada
        self.toques = 0


def ler_tecla(texto, intervalo_padrao=100, segurar_padrao=20):
    """Converte 'NOME[:INTERVALO[:SEGURAR]]' em Tecla."""
    partes = texto.split(":")
    if len(partes) > 3 or not partes[0]:
        raise ValueError(f"formato inválido: {texto!r}. Use NOME[:INTERVALO[:SEGURAR]]")
    try:
        intervalo = int(partes[1]) if len(partes) > 1 and partes[1] else intervalo_padrao
        segurar = int(partes[2]) if len(partes) > 2 and partes[2] else segurar_padrao
    except ValueError:
        raise ValueError(f"números inválidos em {texto!r}") from None
    return Tecla(partes[0], intervalo, segurar)


class Motor(threading.Thread):
    def __init__(self, nome_janela, lista, *, variacao=0, ativar=True,
                 atalho_iniciar="f6", atalho_parar="f7", ao_mudar=None):
        super().__init__(daemon=True, name="motor")
        if variacao < 0 or any(variacao >= t.intervalo - t.segurar for t in lista):
            raise ValueError("a variação deve ser >= 0 e menor que (intervalo - segurar) de cada tecla")
        self.nome_janela = nome_janela
        self.lista = lista
        self.variacao = variacao
        self.ativar = ativar
        self.atalho_iniciar = atalho_iniciar
        self.atalho_parar = atalho_parar
        self.ao_mudar = ao_mudar
        self._pedidos = queue.Queue()
        self.ativo = False
        self.hwnd = None
        self.erro = None

    # --- API para a interface (pode ser chamada de qualquer thread) ----------
    def iniciar(self):
        self._pedidos.put("iniciar")

    def parar(self):
        self._pedidos.put("parar")

    def encerrar(self):
        self._pedidos.put("encerrar")

    def configurar(self, nome_janela, lista):
        """Troca a janela alvo e as teclas (lista pode ser vazia). Vale na hora."""
        if any(self.variacao >= t.intervalo - t.segurar for t in lista):
            raise ValueError("interval too short for the hold time and variation")
        self._pedidos.put(("config", nome_janela, list(lista)))

    # --- Interno -------------------------------------------------------------
    def _avisar(self):
        if self.ao_mudar:
            self.ao_mudar({
                "ativo": self.ativo,
                "jogo": janela.titulo(self.hwnd) if self.hwnd else None,
                "toques": [(t.nome, t.toques) for t in self.lista],
                "erro": self.erro,
            })

    def _soltar_todas(self):
        for t in self.lista:
            if t.solta_em is not None:
                t.solta_em = None
                if self.hwnd and janela.existe(self.hwnd):
                    try:
                        teclas.soltar(self.hwnd, t.vk)
                    except ErroEnvio:
                        pass

    def _reagendar(self):
        agora = time.monotonic()
        for t in self.lista:
            t.proximo = agora
            t.solta_em = None

    def run(self):
        atalhos = Atalhos()
        try:
            atalhos.registrar(teclas.codigo(self.atalho_iniciar), self.iniciar,
                              self.atalho_iniciar.upper())
            atalhos.registrar(teclas.codigo(self.atalho_parar), self.parar,
                              self.atalho_parar.upper())
        except RuntimeError as e:
            atalhos.liberar()
            self.erro = f"{e} Is Auto Clicker already open?"
            self._avisar()
            return
        try:
            self._laco(atalhos)
        finally:
            self._soltar_todas()
            atalhos.liberar()

    def _laco(self, atalhos):
        proxima_busca = 0.0
        ultimo_aviso = 0.0
        self._avisar()
        while True:
            atalhos.processar()
            mudou = False

            while not self._pedidos.empty():
                pedido = self._pedidos.get_nowait()
                if pedido == "encerrar":
                    return
                if isinstance(pedido, tuple) and pedido[0] == "config":
                    _, nome_janela, lista = pedido
                    self._soltar_todas()
                    self.lista = lista
                    if nome_janela != self.nome_janela:
                        self.nome_janela = nome_janela
                        self.hwnd = None
                        proxima_busca = 0.0
                    self._reagendar()
                    mudou = True
                    continue
                if pedido == "iniciar" and not self.ativo:
                    self.ativo, self.erro = True, None
                    self._reagendar()
                    mudou = True
                elif pedido == "parar" and self.ativo:
                    self.ativo = False
                    self._soltar_todas()
                    mudou = True

            agora = time.monotonic()
            if self.hwnd and not janela.existe(self.hwnd):
                self.hwnd = None
                mudou = True
            if not self.hwnd and agora >= proxima_busca:
                proxima_busca = agora + 1.0
                self.hwnd = janela.encontrar(self.nome_janela)
                if self.hwnd:
                    self._reagendar()
                    mudou = True

            espera = 0.05
            if self.ativo and self.hwnd:
                try:
                    for t in self.lista:
                        if t.solta_em is not None and agora >= t.solta_em:
                            teclas.soltar(self.hwnd, t.vk)
                            t.solta_em = None
                        if t.solta_em is None and agora >= t.proximo:
                            teclas.pressionar(self.hwnd, t.vk, self.ativar)
                            t.toques += 1
                            t.solta_em = agora + t.segurar / 1000
                            atraso = t.intervalo + random.randint(-self.variacao, self.variacao)
                            t.proximo = agora + atraso / 1000
                    eventos = [t.proximo for t in self.lista]
                    eventos += [t.solta_em for t in self.lista if t.solta_em is not None]
                    if eventos:
                        espera = min(max(min(eventos) - time.monotonic(), 0.001), 0.05)
                except ErroEnvio as e:
                    self.erro = str(e)
                    self.ativo = False
                    self._soltar_todas()
                    mudou = True

            if mudou or (self.ativo and agora - ultimo_aviso >= 0.25):
                self._avisar()
                ultimo_aviso = agora
            atalhos.esperar(espera)
