# Background Auto Clicker

A Windows auto clicker that sends keys **straight to a game window in the background**, so you can keep using your PC while the game runs behind other windows. Built for idle/clicker games such as *Idle Slayer* (Unity).

## Features

- Sends keys to a specific window with `PostMessage`: no mouse movement, no focus stealing.
- Works with Unity games: sends a "fake activation" before each key so the game doesn't ignore input after losing focus.
- Global hotkeys: **F6** starts, **F7** stops (the program stays open).
- Simple GUI: the window turns green while running, grey when stopped.
- **Profiles**: each one has a target window and 3 keys, each with its own interval, and each can be turned on or off.
- Changes apply immediately, even while running.
- Minimizes to the system tray and keeps working there.

## Running

Download `AutoClicker.exe` (or build it, see below) and run it. Keep the game **behind other windows but not minimized**: Unity games stop processing input while minimized.

Settings and profiles are saved to `settings.json` next to the executable.

## Building

Requires Python 3.10+ on Windows.

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

This creates a virtual environment, installs the dependencies (`pystray`, `pillow`, `pyinstaller`) and produces `dist\AutoClicker.exe`.

To run from source:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe gui.py
```

## Command-line version

`main.py` does the same without a GUI (no dependencies needed):

```powershell
py main.py --tecla space:100 --tecla lshift:3000 --tecla r:10000
```

Run `py main.py --help` for all options.

## Notes

- Unity games ignore the generic Shift/Ctrl/Alt keys sent this way; use the Left/Right variants (the GUI only offers those).
- Mouse clicks sent via `PostMessage` don't work reliably in Unity games, so this tool sends keys only.
- Use it in single-player games. Automating input in online games usually breaks their terms of service.

## Project layout

| Path | Purpose |
|---|---|
| `gui.py` | GUI (tkinter + system tray) |
| `main.py` | Command-line version |
| `autoclicker/motor.py` | Engine thread: hotkeys, timing, sending keys |
| `autoclicker/perfis.py` | Profiles and `settings.json` |
| `autoclicker/teclas.py` | Sending keys with `PostMessage` |
| `autoclicker/janela.py` | Finding the target window |
| `autoclicker/atalhos.py` | Global hotkeys |
| `teste_clique.py` | Diagnostic script to test which input methods a game accepts |
| `build.ps1` | Builds the executable |
