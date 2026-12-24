"""Průzkum pro session-K4: jak se v hlavním okně (offscreen) opakují adresy dílu po úpravách."""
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
            QTest.qWait(30)
        assert not window.session.computing
        QTest.qWait(30)

    def edit_t(value) -> None:
        field = window._param_fields["t"]
        field.setText(str(value))
        field.editingFinished.emit()
        settle()

    try:
        window.show()
        assert window.open_model(PLATE)
        settle()
        names: dict[int, int] = {}
        ids = []
        for value in range(11, 51):
            edit_t(value)
            ids.append(names.setdefault(id(window.session.result.part), len(names)))
        print("okno, řez vypnutý, 40 úprav t – adresy dílu:", ids)
        window.section_action.trigger()
        settle()
        names, ids = {}, []
        for value in range(51, 91):
            edit_t(value)
            ids.append(names.setdefault(id(window.session.result.part), len(names)))
        print("okno, řez zapnutý, 40 úprav t – adresy dílu:", ids)
        names, ids = {}, []
        for value in range(91, 111):
            edit_t(value)
            ids.append(names.setdefault(id(window.session.result.part), len(names)))
            edit_t(0)
            ids.append("-")
        print("okno, řez zapnutý, střídavě platná hodnota / 0 – adresy dílu:", ids)
        import gc
        import sys as _sys
        part = window.session.result
        print("počet odkazů na BuildResult v okně:", _sys.getrefcount(window.session.result) - 1,
              "| držitelé:", sorted({type(r).__name__ for r in gc.get_referrers(part)}))
    finally:
        window.session.cancel()
        window.session.dirty = False
        window.close()
        runner.close()
        app.processEvents()


if __name__ == "__main__":
    main()
