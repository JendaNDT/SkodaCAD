"""Pokus session-K4 (okno, hledání okamžiku): řez zapnout -> vypnout -> úpravy t -> zapnout.

V okně (offscreen, pomocný proces) se adresy dílu opakují nepravidelně. Po každé úpravě proto
jen PŘEČTU id aktuálního dílu (bez zásahu do stavu) a řez znovu zapnu (akce R) ve chvíli, kdy
se shoduje s id dílu, pro který je v mezipaměti starý řez. Pak čtu, co okno opravdu ukázalo.
Deska 100 x 60 x t, řez kolmo na Y uprostřed: správně ukázaný objem = 100 * 30 * t.
"""
import os
import sys
import time
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(SCRATCH / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.dont_write_bytecode = True

PLATE = SCRATCH / "session-K4-modely" / "deska-10.json"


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
    QMessageBox.warning = staticmethod(lambda *a, **k: None)
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)
    user_dir = SCRATCH / "home" / "okno-K4"
    user_dir.mkdir(parents=True, exist_ok=True)
    runner = BackgroundRebuilder()
    window = MainWindow(viewer_factory=LeanViewer, examples_dir=Path("examples"),
                        user_dir=user_dir, runner=runner)

    def settle(timeout: float = 60.0) -> None:
        end = time.monotonic() + timeout
        while window.session.computing and time.monotonic() < end:
            QTest.qWait(20)
        assert not window.session.computing
        QTest.qWait(20)

    def edit_t(value) -> None:
        field = window._param_fields["t"]
        field.setText(str(value))
        field.editingFinished.emit()
        settle()

    def toggle() -> None:
        window.section_action.trigger()  # klávesa R
        settle()

    started = time.monotonic()
    try:
        window.show()
        assert window.open_model(PLATE)
        settle()
        t = 10
        rounds = matches = stale = edits = 0
        while time.monotonic() - started < 170 and rounds < 40:
            rounds += 1
            t += 1
            edit_t(t)
            toggle()  # řez zapnout: mezipaměť = řez tohoto stavu
            t0, v0 = t, window.viewer.shown_volume
            cached = id(window.session.result.part)
            toggle()  # řez vypnout
            for _ in range(30):
                t += 1
                edit_t(t)
                edits += 1
                if id(window.session.result.part) == cached:  # jen čtení adresy
                    matches += 1
                    toggle()  # řez zapnout znovu
                    got, expected = window.viewer.shown_volume, 100 * 30 * t
                    wrong = got != expected
                    stale += wrong
                    print(f"  kolo {rounds}: řez při t={t0} ukázal {v0}; po {t - t0} úpravách "
                          f"(t={t}) má díl stejnou adresu -> po zapnutí řezu okno ukázalo "
                          f"{got}, správně {expected} -> "
                          f"{'ZASTARALÝ ŘEZ' if wrong else 'správně'}; panel: "
                          f"{window.section_info.text()!r}")
                    toggle()
                    break
        print(f"  celkem {rounds} kol, {edits} úprav, shoda adresy {matches}×, "
              f"zastaralý řez v okně {stale}×, čas {time.monotonic() - started:.0f} s")
    finally:
        window.session.cancel()
        window.session.dirty = False
        window.close()
        runner.close()
        app.processEvents()


if __name__ == "__main__":
    main()
