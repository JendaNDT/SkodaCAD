"""Pokus prvky-K1 (okno): co udělá dialog importu STEP, když rodič odpověď nerozbalí.

Skutečné hlavní okno (offscreen, náhradní prohlížeč). Odpověď pomocného procesu nejde
rozbalit (v rodiči chybí třída StepFacts → AttributeError z pickle v Connection.recv).
Po zadané době pokus stiskne v dialogu „Zrušit“ a vypíše, zda dialog do té doby sám skončil.
Použití: prvky-K1-okno.py čekat_s
"""
from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault("SKODACAD_HOME", str(HERE / "home"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
REPO = Path("/home/user/SkodaCAD")
STEP = REPO / "tests/fixtures/step/01-jedno-teleso.step"

if __name__ == "__main__":
    wait_s = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
    sys.path.insert(0, str(REPO / "tests"))
    from PySide6 import QtWidgets
    from PySide6.QtCore import QTimer

    import skodacad.step_probe as step_probe
    import skodacad.step_task as step_task
    from skodacad.gui.main_window import MainWindow
    from test_gui import FakeViewer

    thread_errors: list[str] = []
    threading.excepthook = lambda args: thread_errors.append(
        f"vlákno „{args.thread.name}“ skončilo výjimkou {args.exc_type.__name__}: "
        f"{args.exc_value}")
    tasks: list = []
    original_init = step_task.StepTask.__init__

    def recording_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        tasks.append(self)

    step_task.StepTask.__init__ = recording_init
    del step_probe.StepFacts  # rodič odpověď nerozbalí

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = MainWindow(viewer_factory=FakeViewer, user_dir=HERE / "home")
    window.session.new_document()
    window._reload_all()
    before = window.session.document.to_dict()
    QtWidgets.QFileDialog.getOpenFileName = staticmethod(lambda *a, **kw: (str(STEP), ""))
    questions: list[str] = []
    QtWidgets.QMessageBox.question = staticmethod(
        lambda *a: (questions.append(a[2]), QtWidgets.QMessageBox.StandardButton.Yes)[1])
    errors: list[tuple[str, str]] = []
    window._error = lambda title, message: errors.append((title, message))
    seen: dict = {}
    started = time.monotonic()

    def cancel_dialog() -> None:
        dialogs = window.findChildren(QtWidgets.QProgressDialog)
        seen["open"] = bool(dialogs) and dialogs[-1].isVisible()
        seen["text"] = dialogs[-1].labelText() if dialogs else ""
        seen["at"] = time.monotonic() - started
        seen["done"] = tasks[0]._done.is_set() if tasks else None
        seen["alive"] = tasks[0]._process.is_alive() if tasks else None
        dialogs[-1].cancel()
        dialogs[-1].canceled.emit()  # programové cancel() nevyšle signál na všech platformách

    QTimer.singleShot(int(wait_s * 1000), cancel_dialog)
    window.import_step_dialog()
    elapsed = time.monotonic() - started
    print(f"=== okno, import STEP s nerozbalitelnou odpovědí; „Zrušit“ stisknuto po {wait_s:g} s")
    for line in thread_errors:
        print("  ", line)
    print(f"   po {seen.get('at', 0):.1f} s: dialog „{seen.get('text')}“ stále otevřený="
          f"{seen.get('open')}, výsledek úlohy zveřejněn={seen.get('done')}, "
          f"pomocný proces běží={seen.get('alive')}")
    print(f"   import_step_dialog se vrátil po {elapsed:.1f} s (až po zrušení); hlášené chyby okna: "
          f"{errors}; dotaz na vložení: {len(questions)}×; model beze změny: "
          f"{window.session.document.to_dict() == before}")
    window.session.dirty = False
    window.close()
    app.processEvents()
    sys.stdout.flush()
    os._exit(0)
