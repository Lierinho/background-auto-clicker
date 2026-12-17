"""Atalhos globais de teclado (funcionam com qualquer janela em foco)."""

import ctypes
import time
from ctypes import wintypes

from .winapi import MOD_NOREPEAT, PM_REMOVE, WM_HOTKEY, user32


class Atalhos:
    """Registra teclas globais e chama a função associada quando apertadas.

    Deve ser usado na mesma thread que chama `processar()`.
    """

    def __init__(self):
        self._acoes = {}

    def registrar(self, vk, acao, nome):
        ident = len(self._acoes) + 1
        if not user32.RegisterHotKey(None, ident, MOD_NOREPEAT, vk):
            raise RuntimeError(f"Could not register the {nome} hotkey: "
                               "another program is already using it.")
        self._acoes[ident] = acao

    def processar(self):
        """Trata os atalhos pendentes sem bloquear."""
        msg = wintypes.MSG()
        while user32.PeekMessageW(ctypes.byref(msg), None, WM_HOTKEY, WM_HOTKEY, PM_REMOVE):
            acao = self._acoes.get(msg.wParam)
            if acao:
                acao()

    def esperar(self, segundos):
        """Dorme `segundos` mas continua respondendo aos atalhos."""
        fim = time.monotonic() + segundos
        while True:
            self.processar()
            falta = fim - time.monotonic()
            if falta <= 0:
                return
            time.sleep(min(falta, 0.02))

    def liberar(self):
        for ident in self._acoes:
            user32.UnregisterHotKey(None, ident)
        self._acoes.clear()
