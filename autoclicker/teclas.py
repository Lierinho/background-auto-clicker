"""Enviar teclas para uma janela em segundo plano (PostMessage)."""

import ctypes

from .winapi import (WA_ACTIVE, WM_ACTIVATE, WM_ACTIVATEAPP, WM_KEYDOWN,
                     WM_KEYUP, WM_NCACTIVATE, WM_SETFOCUS, user32)

NOMES = {
    "space": 0x20, "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "backspace": 0x08,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "shift": 0x10, "ctrl": 0x11, "alt": 0x12,
    "lshift": 0xA0, "rshift": 0xA1, "lctrl": 0xA2, "rctrl": 0xA3, "lalt": 0xA4, "ralt": 0xA5,
    "insert": 0x2D, "delete": 0x2E, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    **{f"f{i}": 0x6F + i for i in range(1, 13)},
}

# Teclas "estendidas": o Windows marca o bit 24 do lParam quando são apertadas.
ESTENDIDAS = {0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x24, 0x23, 0x21, 0x22, 0xA3, 0xA5}

# Para as teclas esquerda/direita, o código de varredura (scan code) usado é o
# da tecla genérica correspondente, como o teclado real faria.
_SCAN = {0xA0: 0x2A, 0xA1: 0x36, 0xA2: 0x1D, 0xA3: 0x1D, 0xA4: 0x38, 0xA5: 0x38}


def _lparam(vk, soltando):
    scan = _SCAN.get(vk) or user32.MapVirtualKeyW(vk, 0)
    lp = 1 | (scan << 16)
    if vk in ESTENDIDAS:
        lp |= 1 << 24
    if soltando:
        lp |= (1 << 30) | (1 << 31)
    return lp


def codigo(nome):
    """Converte 'space', 'f6', 'a', '1'... para o código virtual da tecla."""
    nome = nome.strip().lower()
    if nome in NOMES:
        return NOMES[nome]
    if len(nome) == 1 and nome.isalnum():
        return ord(nome.upper())
    raise ValueError(f"tecla desconhecida: {nome!r}. Use uma letra, número ou: "
                     + ", ".join(sorted(NOMES)))


class ErroEnvio(Exception):
    pass


def _post(hwnd, msg, wparam, lparam):
    """Entrega a mensagem direto à janela, sem passar pela fila do jogo.

    Com PostMessage a tecla passava pela fila e o jogo chamava TranslateMessage,
    que converte a tecla em caractere usando o estado de teclas mortas do
    Windows, compartilhado entre os programas. Isso "gastava" o acento que o
    usuário estava digitando em outra janela (ex.: ' + a virava só "a").
    SendNotifyMessage não espera o jogo responder e não passa pela tradução.
    """
    if not user32.SendNotifyMessageW(hwnd, msg, wparam, lparam):
        err = ctypes.get_last_error()
        if err == 5:
            raise ErroEnvio("Access denied: is the game running as administrator? "
                            "Run Auto Clicker as administrator too.")
        raise ErroEnvio(f"Sending the key failed, error {err}")


def fingir_ativa(hwnd):
    """Avisa a janela que ela está ativa e em foco, sem trazê-la para frente.

    A Unity ignora teclado quando recebe o aviso de que perdeu o foco; estas
    mensagens desfazem esse estado. Não move o mouse nem muda a janela em foco.
    """
    _post(hwnd, WM_ACTIVATEAPP, 1, 0)
    _post(hwnd, WM_NCACTIVATE, 1, 0)
    _post(hwnd, WM_ACTIVATE, WA_ACTIVE, 0)
    _post(hwnd, WM_SETFOCUS, 0, 0)


def pressionar(hwnd, vk, ativar=True):
    """Envia 'tecla para baixo' para a janela `hwnd`."""
    if ativar:
        fingir_ativa(hwnd)
    _post(hwnd, WM_KEYDOWN, vk, _lparam(vk, False))


def soltar(hwnd, vk):
    """Envia 'tecla para cima' para a janela `hwnd`."""
    _post(hwnd, WM_KEYUP, vk, _lparam(vk, True))
