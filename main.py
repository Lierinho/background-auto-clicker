"""Auto clicker em segundo plano — versão de linha de comando.

Cada --tecla tem o formato  NOME[:INTERVALO_MS[:SEGURAR_MS]]  e pode ser repetida.

Exemplos:
    py main.py                                        # Idle Slayer, espaço a cada 100 ms
    py main.py --tecla space:100 --tecla lshift:3000 --tecla r:10000
    py main.py --tecla space:80 --tecla lshift:3000:500   # segura o Shift por 500 ms
    py main.py --janela "Outro Jogo" --tecla z:200
    py main.py --listar

Jogos Unity (como o Idle Slayer) ignoram "shift"/"ctrl"/"alt" genéricos:
use lshift/rshift, lctrl/rctrl, lalt/ralt.

Atalhos (globais): F6 = iniciar   F7 = parar   Ctrl+C no terminal = sair
"""

import argparse
import sys
import time

from autoclicker import janela
from autoclicker.motor import Motor, ler_tecla


def argumentos():
    p = argparse.ArgumentParser(description="Auto clicker em segundo plano (teclas)")
    p.add_argument("--janela", default="Idle Slayer", help="parte do título da janela alvo")
    p.add_argument("--tecla", action="append", metavar="NOME[:MS[:SEGURAR]]",
                   help="tecla a repetir; pode repetir a opção (padrão: space)")
    p.add_argument("--intervalo", type=int, default=100,
                   help="intervalo padrão em ms, para teclas sem :MS (padrão: 100)")
    p.add_argument("--segurar", type=int, default=20,
                   help="ms padrão que a tecla fica apertada (padrão: 20)")
    p.add_argument("--variacao", type=int, default=0,
                   help="variação aleatória ± ms em cada intervalo (padrão: 0)")
    p.add_argument("--iniciar", default="f6", help="atalho para iniciar (padrão: f6)")
    p.add_argument("--parar", default="f7", help="atalho para parar (padrão: f7)")
    p.add_argument("--sem-ativacao", action="store_true",
                   help="não envia a 'ativação falsa' antes de cada tecla")
    p.add_argument("--ja-ativo", action="store_true", help="começa ligado, sem esperar o atalho")
    p.add_argument("--tempo", type=float, help="encerra sozinho após N segundos")
    p.add_argument("--listar", action="store_true", help="lista as janelas visíveis e sai")
    return p.parse_args()


def main():
    a = argumentos()

    if a.listar:
        for h in janela.janelas_visiveis():
            _, exe = janela.processo(h)
            print(f"{exe:<28} {janela.titulo(h)!r}")
        return

    ultimo = {"texto": None, "erro": None}

    def mostrar(e):
        if e["erro"] and e["erro"] != ultimo["erro"]:
            print(f"\nErro: {e['erro']}")
        ultimo["erro"] = e["erro"]
        status = "EXECUTANDO" if e["ativo"] else "PARADO    "
        jogo = "jogo ok" if e["jogo"] else "aguardando o jogo"
        contagem = "  ".join(f"{k}: {v}" for k, v in e["toques"])
        texto = f"\r[{status}] {jogo} | {contagem}   "
        if texto != ultimo["texto"]:
            print(texto, end="", flush=True)
            ultimo["texto"] = texto

    try:
        lista = [ler_tecla(t, a.intervalo, a.segurar) for t in (a.tecla or ["space"])]
        motor = Motor(a.janela, lista, variacao=a.variacao, ativar=not a.sem_ativacao,
                      atalho_iniciar=a.iniciar, atalho_parar=a.parar, ao_mudar=mostrar)
    except ValueError as e:
        sys.exit(f"Erro: {e}")

    print(f"Alvo: janela com {a.janela!r} no título")
    for t in lista:
        print(f"  {t.nome:<8} a cada {t.intervalo} ms"
              + (f" ± {a.variacao}" if a.variacao else "")
              + f", segurando {t.segurar} ms")
    print(f"Atalhos: {a.iniciar.upper()} = iniciar   {a.parar.upper()} = parar   Ctrl+C = sair")

    motor.start()
    if a.ja_ativo:
        motor.iniciar()
    inicio = time.monotonic()
    try:
        while motor.is_alive():
            if a.tempo and time.monotonic() - inicio >= a.tempo:
                break
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    motor.encerrar()
    motor.join(timeout=2)
    print("\nEncerrado. Toques: " + ", ".join(f"{t.nome} {t.toques}" for t in lista))


if __name__ == "__main__":
    main()
