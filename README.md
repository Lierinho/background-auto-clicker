# Background Auto Clicker

A Windows auto clicker that sends keys **straight to a game window in the background**, so you can keep using your PC while the game runs behind other windows. Built for idle/clicker games such as *Idle Slayer* (Unity).

![Auto Clicker stopped and running](docs/images/stopped-vs-running.png)

## Features

- Sends keys to a specific window: no mouse movement, no focus stealing.
- Works with Unity games such as Idle Slayer, even when they are not in focus.
- Global hotkeys: **F6** starts, **F7** stops. The program stays open either way.
- The window turns **green** while running and **grey** when stopped.
- **Profiles**: each one has a target window and 3 keys, each with its own interval and its own on/off switch.
- Changes apply immediately, even while running.
- Minimizes to the system tray and keeps working there.
- Doesn't interfere with your typing: accents and dead keys (US-International, ABNT2, …) keep working in other programs.

## Download

Get **AutoClicker.exe** from the [latest release](https://github.com/Lierinho/background-auto-clicker/releases/latest) and run it. No installation or Python needed.

Windows SmartScreen may warn about an unknown publisher: click **More info**, then **Run anyway**.

## How to use

1. Open the game and keep it **behind other windows, but not minimized**. Unity games stop processing input while minimized.
2. Open **AutoClicker.exe**. The top of the window shows **Game found** once it finds the game window.
3. Press **F6** to start. The window turns green and the **Keys sent** counters start going up.
4. Press **F7** to stop. The program stays open, ready for the next F6.
5. Minimize the program to send it to the system tray. A notification tells you it is still running; click the tray icon to open it again.

F6 and F7 work from any window, including while you are playing.

## Setting it up for Idle Slayer

The default profile is ready for Idle Slayer:

| Key | Interval | What it does |
|---|---|---|
| **Space** | 100 ms | Jump |
| **Left Shift** | 3 s | Triggers an in-game ability |
| **R** | 10 s | Triggers another in-game ability |

Tune the intervals to your playstyle. For the abilities, an interval close to their cooldown is a good starting point.

### Change a key

Each of the 3 slots can send any key: letters, numbers, Space, Enter, arrows, Left/Right Shift, Ctrl and Alt, F1–F12 and more. Pick it from the list, then press **Apply & Save**.

![Choosing which key to send](docs/images/choose-key.png)

> Unity games ignore a "generic" Shift, Ctrl or Alt sent this way, so the list only offers the **Left** and **Right** versions. Idle Slayer uses **Left Shift**.

### Turn keys off

Uncheck a slot to stop sending that key. You can turn off one, two or all three. This profile only jumps, faster than the default:

![A profile with only Space enabled](docs/images/disabled-keys.png)

### Profiles

Keep different setups and switch between them from the list. Switching applies immediately, even while running.

![Switching between profiles](docs/images/profiles.png)

- **New**: creates a profile as a copy of the current one.
- **Rename** / **Delete**: act on the current profile. There is always at least one profile.
- **Game window title contains**: the window each profile sends keys to. Change it to use the auto clicker with another game.

Some ideas for Idle Slayer:

| Profile | Space | Left Shift | R |
|---|---|---|---|
| Default | 100 ms | 3 s | 10 s |
| Jump only | 80 ms | off | off |
| Fast abilities | 100 ms | 1.5 s | 5 s |

### Valid values

Intervals are whole numbers from **30 ms** to **3,600,000 ms** (1 hour). Invalid values are highlighted and nothing is applied until they are fixed. Two enabled slots can't use the same key.

![Invalid interval highlighted](docs/images/validation.png)

Profiles are saved to `settings.json`, next to `AutoClicker.exe`. If you move the program, move that file with it.

## Building from source

Requires Python 3.10+ on Windows.

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

This creates a virtual environment, installs the dependencies (`pystray`, `pillow`, `pyinstaller`) and produces `dist\AutoClicker.exe`.

To run from source without building:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe gui.py
```

## Command-line version

`main.py` does the same without a GUI and needs no dependencies:

```powershell
py main.py --tecla space:100 --tecla lshift:3000 --tecla r:10000
```

Run `py main.py --help` for all options.

## How it works

- Keys are delivered to the game window with `SendNotifyMessage`. They don't go through the game's message queue, so Windows never translates them into characters. That translation would consume the dead-key state you share with other programs and break your accents.
- Before each key, the program tells the game window it is active. Unity ignores keyboard input after a window loses focus, and this keeps it accepting keys.
- Mouse clicks sent this way don't work reliably in Unity games, so the tool sends keys only.

## Notes

- Use it in single-player games. Automating input in online games usually breaks their terms of service.

## Project layout

| Path | Purpose |
|---|---|
| `gui.py` | GUI (tkinter + system tray) |
| `main.py` | Command-line version |
| `autoclicker/motor.py` | Engine thread: hotkeys, timing, sending keys |
| `autoclicker/perfis.py` | Profiles and `settings.json` |
| `autoclicker/teclas.py` | Sending keys to the window |
| `autoclicker/janela.py` | Finding the target window |
| `autoclicker/atalhos.py` | Global hotkeys |
| `teste_clique.py` | Diagnostic script to test which input methods a game accepts |
| `build.ps1` | Builds the executable |
| `docs/images/` | Screenshots used in this README |
