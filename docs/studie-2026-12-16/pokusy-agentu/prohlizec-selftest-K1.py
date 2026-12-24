"""prohlizec-selftest-K1: zanechá nativní pád v běžném provozu stopu v skodacad.log?

Spouští skutečné skodacad.gui.app.main() (offscreen, vlastní profil ve scratchpadu) a v běžící
smyčce událostí vyvolá:
  pad              – skutečný SIGSEGV v nativním kódu (ctypes.string_at(0)), nic navíc
  vyjimka          – kontrola: obyčejná výjimka Pythonu v obsluze časovače
  pad-faulthandler – kontrola: týž SIGSEGV, ale s faulthandler.enable(...) jako v self-testu
  selftest-zapina  – kontrola: run_self_test() s nahrazeným tělem; je uvnitř faulthandler zapnutý?
Nic z toho nemění repozitář; pomocné procesy se po pádu samy ukončí (hlídám to).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOMES = HERE / "home" / "prohlizec-selftest-K1"
REPO = Path("/home/user/SkodaCAD")


def child(variant: str) -> int:
    import ctypes
    import faulthandler
    import logging
    import multiprocessing

    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from skodacad.gui import app as appmod

    info_path = Path(os.environ["K1_INFO"])

    if variant == "selftest-zapina":
        seen = {}

        def fake(lines):  # místo celého self-testu jen zjistit stav faulthandleru
            seen["uvnitr_self_testu"] = faulthandler.is_enabled()
            lines.append("(pokus K1: tělo self-testu nahrazeno)")
            return 0

        appmod._run_self_test = fake
        seen["pred"] = faulthandler.is_enabled()
        code = appmod.run_self_test(Path(os.environ["K1_REPORT"]))
        seen["po"] = faulthandler.is_enabled()
        seen["navrat"] = code
        info_path.write_text(json.dumps(seen, ensure_ascii=False), encoding="utf-8")
        return 0

    qapp = QApplication(sys.argv[:1])
    state = {"n": 0, "dialog": None}
    timer = QTimer()

    if variant == "pad-faulthandler":  # totéž, co dělá app.py:153 pro self-test
        stream = open(Path(os.environ["SKODACAD_HOME"]) / "skodacad.log", "a", encoding="utf-8")
        faulthandler.enable(stream, all_threads=True)

    def close_dialog() -> None:
        box = QApplication.activeModalWidget()
        state["dialog"] = None if box is None else (type(box).__name__, box.windowTitle(),
                                                    getattr(box, "text", lambda: "")())
        info = json.loads(info_path.read_text(encoding="utf-8"))
        info["dialog"] = state["dialog"]
        info_path.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        if box is not None:
            box.close()
        QTimer.singleShot(0, qapp.quit)

    def step() -> None:
        state["n"] += 1
        wins = [w for w in QApplication.topLevelWidgets() if type(w).__name__ == "MainWindow"]
        win = wins[0] if wins else None
        ready = (win is not None and win.session.result is not None
                 and not win.session.computing)
        if not ready and state["n"] < 300:  # nejdéle 60 s
            return
        timer.stop()
        hook = sys.excepthook
        info = {
            "varianta": variant,
            "okno": type(win).__name__ if win else None,
            "model": win.session.document.name if win and win.session.document else None,
            "prepocet_hotov": ready,
            "objem_mm3": round(win.session.result.part.volume, 1) if ready else None,
            "runner": type(getattr(win.session, "_runner", None)).__name__ if win else None,
            "faulthandler.is_enabled": faulthandler.is_enabled(),
            "sys.excepthook": f"{hook.__module__}.{hook.__qualname__}",
            "3D": (bool(win.viewer.ready), getattr(win.viewer, "failed_stage", None)) if win else None,
            "pomocne_procesy": [p.pid for p in multiprocessing.active_children()],
        }
        info_path.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        logging.getLogger("skodacad").info("K1: okno běží, teď přijde vyvolaná událost (%s)", variant)
        if variant in ("pad", "pad-faulthandler"):
            ctypes.string_at(0)  # čtení z adresy 0 v nativním kódu = SIGSEGV jako pád knihovny
        elif variant == "vyjimka":
            QTimer.singleShot(1500, close_dialog)
            raise RuntimeError("pokus K1: výjimka Pythonu v obsluze časovače")

    timer.timeout.connect(step)
    timer.start(200)
    return appmod.main([])  # běžný start: okno + ukázka příruby, jako u uživatele


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:  # zombie se počítá jako ukončený
        return Path(f"/proc/{pid}/stat").read_text().split()[2] != "Z"
    except OSError:
        return False


def run(variant: str) -> None:
    home = HOMES / variant
    home.mkdir(parents=True, exist_ok=True)
    log = home / "skodacad.log"
    info = home / "info.json"
    for path in (log, info, home / "self-test.txt"):
        path.unlink(missing_ok=True)
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", SKODACAD_HOME=str(home),
               K1_INFO=str(info), K1_REPORT=str(home / "self-test.txt"))
    env.pop("PYTHONFAULTHANDLER", None)
    started = time.monotonic()
    done = subprocess.run([sys.executable, str(Path(__file__).resolve()), "child", variant],
                          env=env, cwd=REPO, capture_output=True, text=True, timeout=110)
    print(f"\n===== varianta {variant} =====")
    print(f"návratový kód procesu: {done.returncode}"
          f"{' (= signál SIGSEGV)' if done.returncode == -11 else ''}, {time.monotonic() - started:.1f} s")
    print(f"stdout: {done.stdout.strip()[-400:]!r}")
    noise = ("This plugin does not support", "resource_tracker", "warnings.warn(")
    rest = [row for row in done.stderr.splitlines() if row.strip() and not any(n in row for n in noise)]
    print(f"stderr: {len(done.stderr)} znaků, z toho mimo hlášky offscreen pluginu Qt a "
          f"resource_trackeru {len(rest)} řádků: {rest[:6]!r}; "
          f"'Segmentation' {done.stderr.count('Segmentation')}×, 'Fatal' {done.stderr.count('Fatal')}×")
    data = json.loads(info.read_text(encoding="utf-8")) if info.exists() else None
    print("stav těsně před událostí:", json.dumps(data, ensure_ascii=False))
    if log.exists():
        text = log.read_text(encoding="utf-8")
        rows = text.splitlines()
        print(f"skodacad.log: {len(rows)} řádků, {len(text)} znaků")
        for row in rows[:40]:
            print("   |", row[:230])
        if len(rows) > 40:
            print(f"   | … (dalších {len(rows) - 40} řádků)")
        low = text.lower()
        marks = {word: low.count(word.lower()) for word in
                 ("Segmentation fault", "Fatal Python error", "SIGSEGV", "Neočekávaná chyba",
                  "Traceback", "string_at", "pád")}
        print("výskyty v logu:", json.dumps(marks, ensure_ascii=False))
    else:
        print("skodacad.log: nevznikl")
    report = home / "self-test.txt"
    if report.exists():
        print("zpráva self-testu:", report.read_text(encoding="utf-8").strip()[:300])
    other = sorted(p.name for p in home.iterdir())
    print("soubory v profilu:", other)
    pids = (data or {}).get("pomocne_procesy") or []
    time.sleep(1.5)
    left = [pid for pid in pids if alive(pid)]
    print(f"pomocné procesy {pids}: po skončení ještě běží {left}")
    for pid in left:  # jen moje vlastní pomocné procesy
        os.kill(pid, 15)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "child":
        raise SystemExit(child(sys.argv[2]))
    for name in (sys.argv[1:] or ["selftest-zapina", "pad", "vyjimka", "pad-faulthandler"]):
        run(name)
