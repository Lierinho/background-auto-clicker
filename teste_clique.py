"""Teste de viabilidade: o jogo aceita cliques enviados em segundo plano?

Uso:
    py teste_clique.py --listar
    py teste_clique.py --janela "Idle Slayer" --metodo todos
    py teste_clique.py --janela "Idle Slayer" --metodo 2 --cliques 30 --pos 400,300

Métodos:
    1 = clique simples (PostMessage de WM_LBUTTONDOWN/UP)
    2 = clique com "ativação falsa" (avisa a janela que ela está ativa antes)
    3 = tecla (PostMessage de WM_KEYDOWN/UP), padrão: espaço
"""

import argparse
import ctypes
import sys
import time
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# --- Assinaturas da API do Windows -------------------------------------------
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
user32.EnumChildWindows.argtypes = [wintypes.HWND, WNDENUMPROC, wintypes.LPARAM]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL
user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
user32.MapVirtualKeyW.restype = wintypes.UINT
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

# --- Constantes ---------------------------------------------------------------
WM_ACTIVATE = 0x0006
WM_SETFOCUS = 0x0007
WM_ACTIVATEAPP = 0x001C
WM_NCACTIVATE = 0x0086
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
MK_LBUTTON = 0x0001
WA_ACTIVE = 1
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

TECLAS = {"space": 0x20, "enter": 0x0D, "up": 0x26, "w": 0x57, "z": 0x5A, "x": 0x58}


# --- Janelas ------------------------------------------------------------------
def titulo(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def classe(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def processo(hwnd):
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


def area_cliente(hwnd):
    r = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    return r.right - r.left, r.bottom - r.top


def janelas_visiveis():
    resultado = []

    @WNDENUMPROC
    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0:
            resultado.append(hwnd)
        return True

    user32.EnumWindows(cb, 0)
    return resultado


def filhas(hwnd):
    resultado = []

    @WNDENUMPROC
    def cb(h, _):
        resultado.append(h)
        return True

    user32.EnumChildWindows(hwnd, cb, 0)
    return resultado


def encontrar(nome):
    nome = nome.lower()
    achadas = [h for h in janelas_visiveis() if nome in titulo(h).lower()]
    if not achadas:
        sys.exit(f'Nenhuma janela visível com "{nome}" no título. Use --listar.')
    if len(achadas) > 1:
        print("Aviso: mais de uma janela encontrada, usando a primeira:")
        for h in achadas:
            print(f"   {h:#x}  {titulo(h)!r}")
    return achadas[0]


def descrever(hwnd):
    pid, exe = processo(hwnd)
    w, h = area_cliente(hwnd)
    print(f"Janela:   {titulo(hwnd)!r}")
    print(f"HWND:     {hwnd:#x}   classe: {classe(hwnd)}")
    print(f"Processo: {exe} (PID {pid})")
    print(f"Área:     {w} x {h} px   minimizada: {bool(user32.IsIconic(hwnd))}")
    for f in filhas(hwnd):
        print(f"  filha {f:#x}  classe: {classe(f)}  título: {titulo(f)!r}")


# --- Envio de mensagens -------------------------------------------------------
def post(hwnd, msg, wparam, lparam):
    if not user32.PostMessageW(hwnd, msg, wparam, lparam):
        err = ctypes.get_last_error()
        dica = " (acesso negado: o jogo roda como administrador? Rode este script como admin)" if err == 5 else ""
        sys.exit(f"PostMessage falhou, erro {err}{dica}")


def lparam_xy(x, y):
    return ((y & 0xFFFF) << 16) | (x & 0xFFFF)


def fingir_ativa(hwnd):
    post(hwnd, WM_ACTIVATEAPP, 1, 0)
    post(hwnd, WM_NCACTIVATE, 1, 0)
    post(hwnd, WM_ACTIVATE, WA_ACTIVE, 0)
    post(hwnd, WM_SETFOCUS, 0, 0)


def clicar(hwnd, x, y):
    lp = lparam_xy(x, y)
    post(hwnd, WM_MOUSEMOVE, 0, lp)
    post(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lp)
    time.sleep(0.02)
    post(hwnd, WM_LBUTTONUP, 0, lp)


def tecla(hwnd, vk):
    scan = user32.MapVirtualKeyW(vk, 0)
    post(hwnd, WM_KEYDOWN, vk, 1 | (scan << 16))
    time.sleep(0.02)
    post(hwnd, WM_KEYUP, vk, 1 | (scan << 16) | (1 << 30) | (1 << 31))


def rodar_metodo(hwnd, metodo, cliques, intervalo, x, y, vk):
    nomes = {1: "clique simples", 2: "clique com ativação falsa", 3: "tecla"}
    print(f"\n>>> Método {metodo}: {nomes[metodo]} — {cliques}x a cada {intervalo} ms. Observe o jogo!")
    for _ in range(cliques):
        if metodo == 1:
            clicar(hwnd, x, y)
        elif metodo == 2:
            fingir_ativa(hwnd)
            clicar(hwnd, x, y)
        else:
            tecla(hwnd, vk)
        time.sleep(intervalo / 1000)
    print(f">>> Método {metodo} terminou.")


def main():
    p = argparse.ArgumentParser(description="Teste de clique em segundo plano")
    p.add_argument("--listar", action="store_true", help="lista janelas visíveis e sai")
    p.add_argument("--janela", default="Idle Slayer", help="parte do título da janela")
    p.add_argument("--metodo", default="todos", choices=["1", "2", "3", "todos"])
    p.add_argument("--cliques", type=int, default=20)
    p.add_argument("--intervalo", type=int, default=150, help="ms entre cliques")
    p.add_argument("--pos", help="x,y dentro da janela (padrão: centro)")
    p.add_argument("--tecla", default="space", choices=sorted(TECLAS))
    p.add_argument("--info", action="store_true", help="só mostra dados da janela")
    a = p.parse_args()

    if a.listar:
        for h in janelas_visiveis():
            pid, exe = processo(h)
            print(f"{h:#010x}  {exe:<25} {titulo(h)!r}")
        return

    hwnd = encontrar(a.janela)
    descrever(hwnd)
    if a.info:
        return

    w, h = area_cliente(hwnd)
    if a.pos:
        x, y = (int(v) for v in a.pos.split(","))
    else:
        x, y = w // 2, h // 2
    print(f"Ponto do clique: ({x}, {y})")

    metodos = [1, 2, 3] if a.metodo == "todos" else [int(a.metodo)]
    print("\nDeixe o jogo visível, atrás de outra janela (não minimizado).")
    for s in (3, 2, 1):
        print(f"Começando em {s}...")
        time.sleep(1)

    for i, m in enumerate(metodos):
        rodar_metodo(hwnd, m, a.cliques, a.intervalo, x, y, TECLAS[a.tecla])
        if i < len(metodos) - 1:
            print("Pausa de 4 s antes do próximo método...")
            time.sleep(4)

    print("\nFim. Qual método fez o jogo reagir (1, 2, 3 ou nenhum)?")


if __name__ == "__main__":
    main()
