"""Pokus session-K4 (okno): zastaralý řez v hlavním okně přes skutečné akce a pole.

Okno běží offscreen s pomocným procesem. Náhradní prohlížeč vychází z testovacího
(tests/test_gui.py se jen čte), ale stejně jako skutečný OccViewer si NEDRŽÍ zobrazené
objekty Part (skutečný drží jen AIS tvar) – pamatuje si jen objem naposledy ukázaného dílu.
Deska 100 x 60 x t, řez kolmo na Y uprostřed: správně ukázaný objem = 100 * 30 * t.
  O1: řez zapnutý (R) -> do pole t napsat 0 (model bez tělesa) -> opravit na jinou hodnotu.
  O2: řez zapnout (R) -> vypnout (R) -> dvě úpravy t -> zapnout (R).
"""
import os
import sys
import time
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(SCRATCH / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.dont_write_bytecode = True

PLATE = SCRATCH / "session-K4-modely" / "deska-10.json"  # zapsal session-K4.py


def main() -> None:
    sys.path.insert(0, "/home/user/SkodaCAD/tests")
    from PySide6 import QtWidgets
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QMessageBox

    from skodacad.gui.main_window import MainWindow
    from skodacad.worker import BackgroundRebuilder
    from test_gui import FakeViewer

    class LeanViewer(FakeViewer):
        """Jako skutečný prohlížeč: žádný odkaz na objekt Part, jen co je vidět (objem)."""

        def show_part(self, part, fit=False, accent=None, transparent=None):
            super().show_part(part, fit, accent, transparent)
            self.parts.clear()
            self.accent = []
            self.shown_volume = None if part is None else round(part.volume)

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    shown: list[str] = []
    QMessageBox.warning = staticmethod(lambda *a, **k: shown.append(f"{a[1]}: {a[2]}"))
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)
    user_dir = SCRATCH / "home" / "okno-K4"
    user_dir.mkdir(parents=True, exist_ok=True)
    runner = BackgroundRebuilder()
    window = MainWindow(viewer_factory=LeanViewer, examples_dir=Path("examples"),
                        user_dir=user_dir, runner=runner)

    def settle(timeout: float = 60.0) -> None:
        end = time.monotonic() + timeout
        while window.session.computing and time.monotonic() < end:
            QTest.qWait(30)
        assert not window.session.computing, "přepočet na pozadí nedoběhl"
        QTest.qWait(30)

    def edit_t(value) -> None:
        field = window._param_fields["t"]
        field.setText(str(value))
        field.editingFinished.emit()  # jako Enter v poli parametru
        settle()

    def section_on() -> bool:
        return window.session.section_settings is not None

    try:
        window.show()
        assert window.open_model(PLATE)
        settle()
        for value in range(11, 23):  # běžná práce před pokusem
            edit_t(value)
        print("=== O1: řez zapnutý -> t = 0 -> oprava na jinou hodnotu ===")
        window.section_action.trigger()  # řez zapnout (klávesa R)
        settle()
        print(f"  řez zapnutý: {section_on()}, rovina {window.session.section_plane}")
        stale = 0
        t = 30
        for attempt in range(6):
            edit_t(t)
            before = window.viewer.shown_volume
            edit_t(0)
            problem = window.session.model_problem
            middle = window.viewer.shown_volume
            edit_t(t + 3)
            got, expected = window.viewer.shown_volume, 100 * 30 * (t + 3)
            wrong = got != expected
            stale += wrong
            print(f"  pokus {attempt + 1}: t {t} -> 0 -> {t + 3}; v okně vidět objem řezu "
                  f"{before} -> {middle} -> {got}, správně {expected} -> "
                  f"{'ZASTARALÝ ŘEZ' if wrong else 'správně'}"
                  f"{'' if attempt else f' (při t=0: {problem!r})'}")
            t += 5
        print(f"  O1: zastaralý řez v okně {stale}× z 6; plocha řezu v panelu: "
              f"{window.section_info.text()!r}")
        window.section_action.trigger()  # řez vypnout
        settle()
        print("=== O2: řez zapnout -> vypnout -> 2 úpravy t -> zapnout ===")
        stale = 0
        t = 70
        for attempt in range(6):
            edit_t(t)
            window.section_action.trigger()  # zapnout
            settle()
            before = window.viewer.shown_volume
            window.section_action.trigger()  # vypnout
            settle()
            edit_t(t + 1)
            edit_t(t + 2)
            window.section_action.trigger()  # zapnout znovu
            settle()
            got, expected = window.viewer.shown_volume, 100 * 30 * (t + 2)
            wrong = got != expected
            stale += wrong
            print(f"  pokus {attempt + 1}: t {t} -> {t + 1} -> {t + 2}; řez při t={t}: {before}, "
                  f"po opětovném zapnutí vidět {got}, správně {expected} -> "
                  f"{'ZASTARALÝ ŘEZ' if wrong else 'správně'}")
            window.section_action.trigger()  # vypnout
            settle()
            t += 5
        print(f"  O2: zastaralý řez v okně {stale}× z 6")
        print(f"  varování zobrazená oknem: {shown[:3]}")
    finally:
        window.session.cancel()
        window.session.dirty = False
        window.close()
        runner.close()
        app.processEvents()


if __name__ == "__main__":
    main()
