"""Perfis salvos em settings.json: cada perfil tem a janela alvo e 3 teclas.

Formato:
{
  "active_profile": "Idle Slayer",
  "profiles": {
    "Idle Slayer": {
      "window": "Idle Slayer",
      "keys": [{"key": "space", "interval": 100, "enabled": true}, ...]
    }
  }
}
"""

import copy
import json

NUM_TECLAS = 3
MIN_MS, MAX_MS = 30, 3_600_000

# (nome mostrado, nome interno usado por autoclicker.teclas)
OPCOES_TECLAS = (
    [("Space", "space"), ("Enter", "enter"), ("Tab", "tab"), ("Esc", "esc"),
     ("Backspace", "backspace"),
     ("Left Shift", "lshift"), ("Right Shift", "rshift"),
     ("Left Ctrl", "lctrl"), ("Right Ctrl", "rctrl"),
     ("Left Alt", "lalt"), ("Right Alt", "ralt"),
     ("Up", "up"), ("Down", "down"), ("Left", "left"), ("Right", "right"),
     ("Insert", "insert"), ("Delete", "delete"), ("Home", "home"), ("End", "end"),
     ("Page Up", "pageup"), ("Page Down", "pagedown")]
    + [(c, c.lower()) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"]
    + [(f"F{i}", f"f{i}") for i in range(1, 13) if i not in (6, 7)]   # F6/F7 são os atalhos
)
ROTULO = {codigo: rotulo for rotulo, codigo in OPCOES_TECLAS}
CODIGO = {rotulo: codigo for rotulo, codigo in OPCOES_TECLAS}

PERFIL_PADRAO_NOME = "Idle Slayer"
PERFIL_PADRAO = {
    "window": "Idle Slayer",
    "keys": [
        {"key": "space", "interval": 100, "enabled": True},
        {"key": "lshift", "interval": 3000, "enabled": True},
        {"key": "r", "interval": 10000, "enabled": True},
    ],
}


def intervalo_valido(ms):
    return isinstance(ms, int) and not isinstance(ms, bool) and MIN_MS <= ms <= MAX_MS


def _normalizar(perfil):
    """Corrige um perfil lido do arquivo; devolve None se for inutilizável."""
    if not isinstance(perfil, dict):
        return None
    janela = str(perfil.get("window", "")).strip() or PERFIL_PADRAO["window"]
    lidas = perfil.get("keys")
    lidas = lidas if isinstance(lidas, list) else []
    teclas = []
    for i in range(NUM_TECLAS):
        padrao = PERFIL_PADRAO["keys"][i]
        s = lidas[i] if i < len(lidas) and isinstance(lidas[i], dict) else None
        if s is None:
            teclas.append({**padrao, "enabled": False})
            continue
        teclas.append({
            "key": s.get("key") if s.get("key") in ROTULO else padrao["key"],
            "interval": s.get("interval") if intervalo_valido(s.get("interval"))
            else padrao["interval"],
            "enabled": bool(s.get("enabled", True)),
        })
    return {"window": janela, "keys": teclas}


def padrao():
    return {"active_profile": PERFIL_PADRAO_NOME,
            "profiles": {PERFIL_PADRAO_NOME: copy.deepcopy(PERFIL_PADRAO)}}


def carregar(caminho):
    cfg = padrao()
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return cfg
    if not isinstance(dados, dict):
        return cfg

    if isinstance(dados.get("profiles"), dict):
        perfis = {}
        for nome, p in dados["profiles"].items():
            p = _normalizar(p)
            if p and str(nome).strip():
                perfis[str(nome).strip()] = p
        if perfis:
            cfg["profiles"] = perfis
            ativo = dados.get("active_profile")
            cfg["active_profile"] = ativo if ativo in perfis else next(iter(perfis))
    elif isinstance(dados.get("intervals"), dict):   # formato da versão anterior
        for s in cfg["profiles"][PERFIL_PADRAO_NOME]["keys"]:
            ms = dados["intervals"].get(s["key"])
            if intervalo_valido(ms):
                s["interval"] = ms
    return cfg


def salvar(caminho, cfg):
    caminho.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
