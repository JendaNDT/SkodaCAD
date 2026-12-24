"""Společná příprava pokusů dávky „panely“ (repozitář se jen čte, nic se do něj nezapisuje).

Okno běží offscreen s náhradním prohlížečem z testů projektu (tests/test_gui.py se jen
importuje), profil aplikace i všechny soubory pokusů jsou ve scratchpadu.
"""
import os
import shutil
import sys
from pathlib import Path

POKUSY = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
HOME = POKUSY / "home"
REPO = Path("/home/user/SkodaCAD")
EXAMPLES = REPO / "examples"

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # i pro pomocné procesy (spawn)
os.environ["SKODACAD_HOME"] = str(HOME)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.pop("ANTHROPIC_API_KEY", None)  # žádné volání API
HOME.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(REPO / "tests"))  # jen import pomůcek testů (FakeViewer, action)


def profile(name: str) -> Path:
    """Čistá vlastní podsložka profilu pokusu (uvnitř SKODACAD_HOME)."""
    path = HOME / name
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


def fake_viewer():
    """Náhradní prohlížeč z testů projektu (jen import)."""
    tests = str(REPO / "tests")
    if tests not in sys.path:
        sys.path.insert(0, tests)
    from test_gui import FakeViewer
    return FakeViewer


def qt_app():
    from PySide6 import QtWidgets
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def record_messages() -> list[str]:
    """Nahradí vyskakovací okna QMessageBox záznamem (jinak by pokus čekal na kliknutí)."""
    from PySide6.QtWidgets import QMessageBox

    shown: list[str] = []
    for name in ("information", "about", "warning", "critical"):
        setattr(QMessageBox, name, staticmethod(
            lambda *a, n=name, **k: shown.append(f"{n}: {a[1]} | {a[2]}")))
    return shown


def record_slot_errors() -> list[BaseException]:
    """Výjimky ze slotů Qt (jinak by šly do sys.excepthook = v aplikaci „Neočekávaná chyba“)."""
    import traceback

    errors: list[BaseException] = []

    def hook(kind, value, tb) -> None:
        errors.append(value)
        print("!! výjimka mimo ošetření (v aplikaci by šla do sys.excepthook):", flush=True)
        traceback.print_exception(kind, value, tb, file=sys.stdout)
        sys.stdout.flush()

    sys.excepthook = hook
    return errors


def make_window(user_dir: Path, runner=None):
    from skodacad.gui.main_window import MainWindow

    return MainWindow(viewer_factory=fake_viewer(), examples_dir=EXAMPLES, user_dir=user_dir,
                      runner=runner)


def settle(window, timeout: float = 240.0) -> None:
    """Počká, až doběhne výpočet na pozadí (okno si výsledek převezme samo časovačem)."""
    import time

    from PySide6.QtTest import QTest

    end = time.monotonic() + timeout
    while window.session.computing and time.monotonic() < end:
        QTest.qWait(50)
    if window.session.computing:
        raise TimeoutError("výpočet na pozadí nedoběhl v limitu")
