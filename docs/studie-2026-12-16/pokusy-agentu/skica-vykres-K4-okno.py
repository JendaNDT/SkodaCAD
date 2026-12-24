"""Pokus skica-vykres-K4 (okno): po úpravě jen popisového pole výkresu okno čeká na plný
přepočet dílu a náhled i export výkresu mezitím odmítne.

Okno offscreen s náhradním 3D prohlížečem (tests/test_gui.py, jen čtení) a se skutečným
pomocným procesem přepočtu. Model: deska se závitem z pokusu skica-vykres-K4.py.
"""

import os
import sys
import time
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
REPO = Path("/home/user/SkodaCAD")
sys.path.insert(0, str(REPO / "tests"))


def main() -> None:
    from PySide6.QtWidgets import QApplication, QDialog, QLineEdit, QMessageBox

    from test_gui import FakeViewer

    from skodacad.gui import drawing_preview
    from skodacad.gui.main_window import MainWindow
    from skodacad.worker import BackgroundRebuilder

    model = HERE / "skica-vykres-K4-model.json"
    if len(sys.argv) > 1:  # ukázka z examples/ – pracuji s kopií ve scratchpadu
        source = REPO / "examples" / sys.argv[1]
        model = HERE / f"skica-vykres-K4-{sys.argv[1]}"
        model.write_bytes(source.read_bytes())
    print("model:", model.name)
    qt = QApplication.instance() or QApplication([])
    boxes = []
    for name in ("critical", "warning", "information"):
        setattr(QMessageBox, name, staticmethod(
            lambda _p, title, text, *a, _n=name, **k: boxes.append((_n, title, text))
            or QMessageBox.StandardButton.Ok))
    shown = []
    drawing_preview.DrawingPreviewDialog.exec = lambda self: shown.append(self) or 0

    runner = BackgroundRebuilder()
    user = HERE / "home" / "k4-okno"
    user.mkdir(parents=True, exist_ok=True)
    window = MainWindow(viewer_factory=FakeViewer, examples_dir=REPO / "examples",
                        user_dir=user, runner=runner)

    def settle(limit: float = 120) -> float:
        started = time.monotonic()
        while window.session.computing and time.monotonic() - started < limit:
            qt.processEvents()
            time.sleep(0.01)
        qt.processEvents()
        return time.monotonic() - started

    def rows() -> list[str]:
        return [window.drawing_list.item(i).text() for i in range(window.drawing_list.count())]

    try:
        window.show()
        window.open_model(model)
        print(f"model otevřen a přepočítán za {settle():.2f} s; ok={window.session.result.ok}")
        window.session.add_drawing_dimension("overall", axis="x")
        print(f"kóta d1 přidána, přepočet {settle():.2f} s")
        window._refresh_all()
        print("seznam kót v klidu:", rows())
        window.drawing_preview_action.trigger()
        print(f"kontrola – náhled v klidu: otevřen {len(shown)}x, okna s chybou: {boxes}")
        shown.clear()
        boxes.clear()

        # uživatel vyplní popisové pole (skutečný handler okna, dialog potvrzen OK)
        def fill(dialog: QDialog) -> int:
            fields = dialog.findChildren(QLineEdit)
            fields[0].setText("V-001")
            fields[2].setText("Autor")
            return QDialog.DialogCode.Accepted

        window._exec_dialog = fill
        geometry_before = window.session.result.model_signature
        begin = time.monotonic()
        window.edit_drawing_title_block()
        print(f"POPISOVÉ POLE uloženo za {time.monotonic() - begin:.3f} s; "
              f"session.computing={window.session.computing}; "
              f"popisové pole v modelu: {window.session.document.drawing.get('title_block')}")
        print("   seznam kót hned po uložení:", rows())
        print("   stavový řádek:", repr(window.statusBar().currentMessage()))
        window.drawing_preview_action.trigger()
        print(f"   NÁHLED hned poté: otevřen {len(shown)}x; okna: {boxes}")
        boxes.clear()
        window.drawing_export_action.trigger()
        print(f"   EXPORT hned poté: okna: {boxes}")
        boxes.clear()
        waited = settle()
        print(f"   přepočet po změně popisového pole trval ještě {waited:.2f} s "
              f"(celkem {time.monotonic() - begin:.2f} s od uložení); otisk geometrie stejný: "
              f"{window.session.result.model_signature == geometry_before}")
        print("   seznam kót po doběhnutí:", rows())
        window.drawing_preview_action.trigger()
        print(f"   náhled po doběhnutí: otevřen {len(shown)}x; okna: {boxes}")
    finally:
        window.session.dirty = False
        window.close()
        runner.close()


if __name__ == "__main__":
    main()
