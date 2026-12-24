"""Pokus skica-vykres-K1 (okno): co ukáže panel Mapa tloušťky pro díl s neměřitelnými body.

Okno offscreen s náhradním 3D prohlížečem (tests/test_gui.py, jen čtení), bez pomocného
procesu. Model: deska s V-drážkou z pokusu skica-vykres-K1.py (mez 5 mm, krok 2 mm).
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
    from PySide6.QtWidgets import QApplication, QMessageBox

    from test_gui import FakeViewer

    from skodacad.gui.main_window import MainWindow

    qt = QApplication.instance() or QApplication([])
    boxes = []
    for name in ("critical", "warning", "information"):
        setattr(QMessageBox, name, staticmethod(
            lambda _p, title, text, *a, _n=name, **k: boxes.append((_n, title, text))
            or QMessageBox.StandardButton.Ok))
    user = HERE / "home" / "k1-okno"
    user.mkdir(parents=True, exist_ok=True)
    window = MainWindow(viewer_factory=FakeViewer, examples_dir=REPO / "examples",
                        user_dir=user)
    try:
        window.show()
        assert window.open_model(HERE / "skica-vykres-K1-model.json"), boxes
        window.thickness_map_action.trigger()  # uživatel zapne mapu tloušťky
        qt.processEvents()
        found = window.session.thickness_map
        missing = sum(1 for value in found.values if value is None)
        print(f"mapa: {len(found.values)} bodů, nezměřených {missing}")
        print("text panelu Mapa tloušťky:")
        for line in window.map_summary.text().splitlines():
            print("   |", line)
        print("okna s chybou:", boxes)
    finally:
        window.session.dirty = False
        window.close()


if __name__ == "__main__":
    main()
