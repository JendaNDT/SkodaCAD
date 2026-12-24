"""Pokus skica-vykres-K2 v okně (offscreen, náhradní prohlížeč z tests/test_gui.py).

Díra přes okraj desky (Face.radius = None): klik na válec, klik na válec + horní plochu,
tlačítko „Uložit měření do modelu“, náhled výkresu s kótou průměru.
Neočekávané chyby jdou přes skutečný handler aplikace (gui/app._install_error_handler);
QMessageBox je nahrazený záznamem, aby pokus nečekal na kliknutí.
"""

import os
import sys
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
REPO = Path("/home/user/SkodaCAD")
sys.path.insert(0, str(REPO / "tests"))


def main() -> None:
    from build123d import GeomType
    from PySide6.QtWidgets import QApplication, QMessageBox

    from test_gui import FakeViewer  # náhradní prohlížeč z testů (jen čtení)

    from skodacad.gui import app as gui_app
    from skodacad.gui.main_window import MainWindow

    qt = QApplication.instance() or QApplication([])
    boxes = []

    def record(kind):
        def show(_parent, title, text, *args, **kwargs):
            boxes.append((kind, title, text))
            return QMessageBox.StandardButton.Ok
        return show

    QMessageBox.critical = staticmethod(record("critical"))
    QMessageBox.warning = staticmethod(record("warning"))
    QMessageBox.information = staticmethod(record("information"))
    log_path = HERE / "home" / "skodacad-K2.log"
    gui_app._install_error_handler(log_path)

    user = HERE / "home" / "k2-okno"
    user.mkdir(parents=True, exist_ok=True)
    window = MainWindow(viewer_factory=FakeViewer, examples_dir=REPO / "examples",
                        user_dir=user)
    model = HERE / "skica-vykres-K2-pres-okraj.json"  # vytvořil ho skica-vykres-K2.py
    assert window.open_model(model), boxes
    part = window.session.result.part
    cylinder = next(f for f in part.faces() if f.geom_type == GeomType.CYLINDER)
    top = max((f for f in part.faces() if f.geom_type == GeomType.PLANE),
              key=lambda f: f.center().Z)
    print("Face.radius válce:", repr(cylinder.radius))

    # 1) klik na samotný válec
    window.viewer.click([cylinder])
    qt.processEvents()
    print("1) klik na válec: řádků v panelu Měření =", window.measure_list.count(),
          "| stavový řádek:", repr(window.statusBar().currentMessage()[:60]),
          "| okna s chybou:", boxes)

    # 2) klik na válec + horní plochu, uložit první hodnotu
    window.viewer.click([cylinder, top])
    qt.processEvents()
    rows = [window.measure_list.item(i).text() for i in range(window.measure_list.count())]
    print("2) klik na válec + horní plochu: řádky Měření =", rows)
    window.measure_list.setCurrentRow(0)
    qt.processEvents()
    print("   akce uložit:", repr(window.save_measurement_action.text()),
          "povolená =", window.save_measurement_action.isEnabled())
    before = len(window.session.document.measurements)
    window.save_measurement_action.trigger()
    qt.processEvents()
    print("   uložených měření před/po:", before, "/", len(window.session.document.measurements))
    print("   zobrazená okna:", boxes)
    boxes.clear()

    # 3) kóta průměru na výkresu a náhled listu
    from skodacad.gui import drawing_preview

    shown = []
    drawing_preview.DrawingPreviewDialog.exec = lambda self: shown.append(self) or 0
    did = window.session.add_drawing_dimension("diameter", face=cylinder.wrapped)
    window._refresh_all()
    qt.processEvents()
    print("3) kóta průměru přidána:", did, "| seznam kót v okně:",
          [window.drawing_list.item(i).text() for i in range(window.drawing_list.count())])
    window.show_drawing_preview()
    from PySide6.QtWidgets import QLabel

    for dialog in shown:
        for label in dialog.findChildren(QLabel):
            print("   náhled listu – popisek:", repr(label.text()))
    print("   okna:", boxes)

    window.session.dirty = False
    window.close()
    print("log neočekávaných chyb:", log_path, "existuje =", log_path.exists())


if __name__ == "__main__":
    main()
