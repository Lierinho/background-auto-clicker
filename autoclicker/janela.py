"""Encontrar e descrever a janela alvo."""

import ctypes
from ctypes import wintypes

from .winapi import (PROCESS_QUERY_LIMITED_INFORMATION, WNDENUMPROC, kernel32,
                     user32)


def titulo(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def processo(hwnd):
    """Retorna (pid, nome do executável)."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not h:
        return pid.value, "?"
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return pid.value, buf.value.rsplit("\\", 1)[-1]
        return pid.value, "?"
    finally:
        kernel32.CloseHandle(h)


def janelas_visiveis():
    resultado = []

    @WNDENUMPROC
    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0:
            resultado.append(hwnd)
        return True

    user32.EnumWindows(cb, 0)
    return resultado


def encontrar(nome):
    """Primeira janela visível cujo título contém `nome` (sem diferenciar maiúsculas)."""
    nome = nome.lower()
    for hwnd in janelas_visiveis():
        if nome in titulo(hwnd).lower():
            return hwnd
    return None


def existe(hwnd):
    return bool(user32.IsWindow(hwnd))


def minimizada(hwnd):
    return bool(user32.IsIconic(hwnd))
