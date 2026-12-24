"""Pokus session-K2 (okno): Zpět → Zastavit přepočet přes skutečné akce hlavního okna.

Okno běží offscreen s náhradním prohlížečem z testů (tests/test_gui.py se jen čte),
profil okna jde do scratchpadu. Stavy: D0 = t 18, D1 = t 20, D2 = t 24.
"""
import os
import sys
import time
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(SCRATCH / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.dont_write_bytecode = True

NAMES = {18: "D0", 20: "D1", 24: "D2"}


def name(document) -> str:
    return NAMES.get(document.parameters["t"], f"t={document.parameters['t']}")


def main() -> None:
    sys.path.insert(0, "/home/user/SkodaCAD/tests")
    from PySide6 import QtWidgets
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QMessageBox

    from skodacad.gui.main_window import MainWindow
    from skodacad.worker import BackgroundRebuilder
    from test_gui import FakeViewer

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    shown: list[str] = []
    QMessageBox.warning = staticmethod(lambda *a, **k: shown.append(f"{a[1]}: {a[2]}"))
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)

    user_dir = SCRATCH / "home" / "okno-K2"
    user_dir.mkdir(parents=True, exist_ok=True)
    runner = BackgroundRebuilder()
    window = MainWindow(viewer_factory=FakeViewer, examples_dir=Path("examples"),
                        user_dir=user_dir, runner=runner)

    def settle(timeout: float = 60.0) -> None:
        end = time.monotonic() + timeout
        while window.session.computing and time.monotonic() < end:
            QTest.qWait(50)
        assert not window.session.computing, "přepočet na pozadí nedoběhl"

    def state(title: str) -> None:
        s = window.session
        print(f"  [{title}] dokument={name(s.document)}  _undo={[name(d) for d in s._undo]}"
              f"  _redo={[name(d) for d in s._redo]}  pole t v okně={window._param_fields['t'].text()}"
              f"  Zpět povoleno={window.undo_action.isEnabled()}"
              f"  Znovu povoleno={window.redo_action.isEnabled()}"
              f"  Zastavit povoleno={window.stop_action.isEnabled()}")

    def edit_t(text: str) -> None:
        field = window._param_fields["t"]
        field.setText(text)
        field.editingFinished.emit()  # stejně jako Enter v poli parametru
        settle()

    try:
        window.show()
        assert window.open_model(Path("examples/priruba.json"), template=True)
        settle()
        edit_t("20")
        edit_t("24")
        state("D0→D1→D2 hotovo")
        window.undo_action.trigger()  # Zpět (Ctrl+Z) – přepočet D1 běží na pozadí
        print(f"  po Zpět: computing={window.session.computing}")
        state("po akci Zpět")
        window.stop_action.trigger()  # Zastavit přepočet
        print(f"  zpráva okna: {window.statusBar().currentMessage()!r}")
        state("po akci Zastavit přepočet")
        window.undo_action.trigger()  # další Zpět
        settle()
        state("po dalším Zpět")
        print(f"  → další Zpět vede na {name(window.session.document)}"
              f" ({'D1 přeskočeno' if name(window.session.document) != 'D1' else 'D1'})")
        window.redo_action.trigger()
        settle()
        state("po Znovu")
        window.redo_action.trigger()
        settle()
        state("po 2. Znovu")
        window.redo_action.trigger()
        settle()
        state("po 3. Znovu")
        print(f"  varování zobrazená oknem: {shown}")
    finally:
        window.session.cancel()
        window.session.dirty = False
        window.close()
        runner.close()
        app.processEvents()


if __name__ == "__main__":
    main()
