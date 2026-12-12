"""
Start-up screen in the terminal: a loading bar while the models train, then a big
COSTRA with a colour sweep and a short summary.

Shown only when stdout is an interactive terminal, and only in the process that
serves requests (not the debug reloader's watcher). Set COSTRA_NO_BANNER=1 to turn
it off, or NO_COLOR=1 for plain text.
"""

from __future__ import annotations

import os
import sys
import threading
import time

# ANSI Shadow lettering, one list of rows per letter.
_LETTERS = {
    "C": [" ██████╗", "██╔════╝", "██║     ", "██║     ", "╚██████╗", " ╚═════╝"],
    "O": [" ██████╗ ", "██╔═══██╗", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
    "S": ["███████╗", "██╔════╝", "███████╗", "╚════██║", "███████║", "╚══════╝"],
    "T": ["████████╗", "╚══██╔══╝", "   ██║   ", "   ██║   ", "   ██║   ", "   ╚═╝   "],
    "R": ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██║  ██║", "╚═╝  ╚═╝"],
    "A": [" █████╗ ", "██╔══██╗", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"],
}
ART = ["".join(_LETTERS[ch][row] for ch in "COSTRA") for row in range(6)]
WIDTH = max(len(r) for r in ART)

# Design-system colours: accent sky-700 -> sky-400, ink greys, budget green.
_FROM, _TO = (3, 105, 161), (56, 189, 248)
_GREY, _DIM, _GREEN, _RED = (100, 116, 139), (148, 163, 184), (34, 197, 94), (239, 68, 68)

ESC = "\x1b["
RESET, BOLD, HIDE, SHOW, CLEAR_LINE = ESC + "0m", ESC + "1m", ESC + "?25l", ESC + "?25h", ESC + "2K"
INDENT = "  "


def _enable_windows_ansi() -> bool:
    """Turn on ANSI escape handling in the Windows console. True if it is available."""
    if os.name != "nt":
        return True
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))  # VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        return False


def _rgb(c: tuple[int, int, int]) -> str:
    return f"{ESC}38;2;{c[0]};{c[1]};{c[2]}m"


def _mix(t: float) -> tuple[int, int, int]:
    return tuple(round(a + (b - a) * t) for a, b in zip(_FROM, _TO))  # type: ignore[return-value]


def _paint_row(row: str, upto: int, glow: int | None = None) -> str:
    """One row of the lettering, revealed up to column ``upto``; blocks get the gradient."""
    out = []
    for x, ch in enumerate(row.ljust(WIDTH)):
        if x >= upto or ch == " ":
            out.append(" ")
            continue
        if ch == "█":
            colour = (255, 255, 255) if glow is not None and abs(x - glow) <= 1 else _mix(x / (WIDTH - 1))
            out.append(BOLD + _rgb(colour) + ch)
        else:  # the box-drawing "shadow"
            out.append(RESET + _rgb(_GREY) + ch)
    return "".join(out) + RESET


def _w(s: str) -> None:
    sys.stdout.write(s)
    sys.stdout.flush()


def should_show() -> bool:
    if os.environ.get("COSTRA_NO_BANNER"):
        return False
    try:
        return sys.stdout.isatty()
    except Exception:
        return False


def is_reloader_watcher() -> bool:
    """True in the debug reloader's watcher process, which never serves requests."""
    debug = os.environ.get("FLASK_DEBUG", "").lower() in ("1", "true", "yes", "on")
    return debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true" and "--no-reload" not in sys.argv


def _url() -> str:
    host = os.environ.get("FLASK_RUN_HOST", "127.0.0.1")
    port = os.environ.get("FLASK_RUN_PORT", "5000")
    args = sys.argv
    for i, a in enumerate(args):
        if a in ("--port", "-p") and i + 1 < len(args):
            port = args[i + 1]
        elif a.startswith("--port="):
            port = a.split("=", 1)[1]
        elif a in ("--host", "-h") and i + 1 < len(args):
            host = args[i + 1]
        elif a.startswith("--host="):
            host = a.split("=", 1)[1]
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    return f"http://{host}:{port}"


def _plain(training: threading.Thread, summary) -> None:
    print("COSTRA  loading: training cost models...", flush=True)
    training.join()
    for line in summary():
        print("  " + line[1], flush=True)


def show(training: threading.Thread, summary) -> None:
    """
    Play the start-up screen while ``training`` runs, then print ``summary()``:
    a list of (status, text) pairs where status is "ok", "fail" or "info".
    """
    if os.environ.get("NO_COLOR") or not _enable_windows_ansi():
        return _plain(training, summary)
    try:
        _animate(training, summary)
    except UnicodeEncodeError:
        _w(RESET + SHOW + "\n")
        _plain(training, summary)
    except KeyboardInterrupt:
        _w(RESET + SHOW + "\n")
        raise
    finally:
        _w(RESET + SHOW)


def _animate(training: threading.Thread, summary) -> None:
    _w(HIDE + "\n")

    # 1. "costra  LOADING" with a sweeping bar until the models are trained.
    started, frame, bar = time.monotonic(), 0, 16
    while training.is_alive() or time.monotonic() - started < 1.4:
        pos = frame % (bar * 2 - 2)
        pos = pos if pos < bar else bar * 2 - 2 - pos
        cells = "".join(
            _rgb(_mix(i / (bar - 1))) + "▰" if abs(i - pos) <= 2 else _rgb((51, 65, 85)) + "▱" for i in range(bar)
        )
        word = "".join(
            (BOLD + _rgb(_TO) if i == (frame // 2) % 7 else BOLD + _rgb(_FROM)) + ch for i, ch in enumerate("LOADING")
        )
        elapsed = time.monotonic() - started
        _w(f"\r{CLEAR_LINE}{INDENT}{BOLD}{_rgb(_DIM)}costra{RESET}  {word}{RESET}  {cells}{RESET}  "
           f"{_rgb(_GREY)}training models {elapsed:4.1f}s{RESET}")
        frame += 1
        time.sleep(0.07)
    _w(f"\r{CLEAR_LINE}")

    # 2. The big COSTRA, swept in left to right with a bright leading edge.
    for row in ART:
        _w("\n")
    step = 3
    for upto in list(range(0, WIDTH + step, step)) + [WIDTH]:
        _w(f"{ESC}{len(ART)}A\r")
        for row in ART:
            _w(INDENT + _paint_row(row, upto, glow=upto - 1 if upto < WIDTH else None) + "\n")
        time.sleep(0.022)

    # 3. Tagline and summary.
    _w(f"{INDENT}{_rgb(_DIM)}Cost Optimization through Smart Trend & Risk Analytics{RESET}\n\n")
    time.sleep(0.12)
    marks = {"ok": (_GREEN, "✓"), "fail": (_RED, "✗"), "info": (_TO, "→")}
    for status, text in summary():
        colour, mark = marks.get(status, marks["info"])
        label, _, rest = text.partition("  ")
        _w(f"{INDENT}{BOLD}{_rgb(colour)}{mark}{RESET} {BOLD}{label:<7}{RESET} {_rgb(_DIM)}{rest}{RESET}\n")
        time.sleep(0.08)
    _w("\n")


def startup_summary(app_url: str | None = None):
    """Build the summary lines once the models are trained (or failed)."""
    from costra.ml import models as ml
    from costra.services import store

    def lines():
        out = []
        try:
            m = ml.meta()
            what = "effort" if m["kind"] == "effort" else "cost"
            out.append(("ok", f"Models  {m['name']} predicts {what} · R² {m['r2']:.3f} on {m['tested_on']} held-out projects"))
            out.append(("ok", f"Data  {m['total']} real projects ({m['source']})"))
        except Exception as e:  # training failed: estimates fall back to the parametric model
            out.append(("fail", f"Models  could not train ({e.__class__.__name__}: {e})"))
        try:
            n = len(store.list_estimates())
            out.append(("ok", f"Saved  {n} estimate{'s' if n != 1 else ''} in instance/costra.db"))
        except Exception:
            pass
        out.append(("info", f"Open  {app_url or _url()}"))
        return out

    return lines
