"""Pokus skica-vykres-K5 (hlavní okno): ručně upravený soubor, ve kterém je odkaz vazby
obrysu zapsaný jako seznam.

Okno offscreen s náhradním 3D prohlížečem (tests/test_gui.py, jen čtení), bez pomocného
procesu. Sleduji: co okno ukáže po otevření souboru a co se stane, když se nad obrysem
otevře skicář (MainWindow.edit_profile – totéž volá tlačítko „Upravit ve skicáři…“).
Neočekávané chyby jdou přes skutečný handler aplikace; QMessageBox je nahrazený záznamem.
"""

import json
import os
import sys
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
REPO = Path("/home/user/SkodaCAD")
sys.path.insert(0, str(REPO / "tests"))

PROFILE = {
    "shape": "profile",
    "points": {"A": [0, 0], "B": [40, 0], "C": [40, 30], "D": [0, 30]},
    "segments": {
        "s1": {"type": "line", "start": "A", "end": "B"},
        "s2": {"type": "line", "start": "B", "end": "C"},
        "s3": {"type": "line", "start": "C", "end": "D"},
        "s4": {"type": "line", "start": "D", "end": "A"},
    },
    "constraints": [{"type": "coincident", "point": "A", "on": "origin"},
                    {"type": "horizontal", "segment": ["s1"]}],  # ruční překlep: seznam
}
MODEL = {"format": "skodacad", "version": 6, "name": "K5 ruční úprava", "material": "ocel",
         "parameters": {},
         "features": [{"id": "s", "type": "sketch", "plane": "XY", "elements": [PROFILE]},
                      {"id": "e", "type": "extrude", "sketch": "s", "distance": 5}]}


def main() -> None:
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QMessageBox

    from test_gui import FakeViewer

    from skodacad.gui import app as gui_app
    from skodacad.gui.main_window import MainWindow

    model = HERE / "skica-vykres-K5-rucni.json"
    model.write_text(json.dumps(MODEL, ensure_ascii=False, indent=1), encoding="utf-8")

    qt = QApplication.instance() or QApplication([])
    boxes = []
    for name in ("critical", "warning", "information"):
        setattr(QMessageBox, name, staticmethod(
            lambda _p, title, text, *a, _n=name, **k: boxes.append((_n, title, text))
            or QMessageBox.StandardButton.Ok))
    gui_app._install_error_handler(HERE / "home" / "skodacad-K5-okno.log")

    user = HERE / "home" / "k5-okno"
    user.mkdir(parents=True, exist_ok=True)
    window = MainWindow(viewer_factory=FakeViewer, examples_dir=REPO / "examples",
                        user_dir=user)
    try:
        window.show()
        opened = window.open_model(model)
        qt.processEvents()
        print(f"1) otevření souboru: vrátilo {opened!r}; okna: {boxes}")
        result = window.session.result
        print("   stavy prvků:", [(s.id, s.status, s.message) for s in result.statuses])
        rows = []
        for i in range(window.tree.topLevelItemCount()):
            item = window.tree.topLevelItem(i)
            rows.append((item.text(0), item.toolTip(0)))
        print("   řádky stromu (text, bublina):", rows)
        boxes.clear()

        entered = []
        window._exec_dialog = lambda dialog: entered.append(type(dialog).__name__) or 0
        profile = window.session.document.features[0]["elements"][0]
        returned = []
        QTimer.singleShot(0, lambda: returned.append(window.edit_profile(profile)))
        for _ in range(20):
            qt.processEvents()
        print(f"2) otevření skicáře nad obrysem: skicář se otevřel: {entered}; "
              f"edit_profile vrátil: {returned}")
        print("   zobrazená okna:", boxes)
    finally:
        window.session.dirty = False
        window.close()


if __name__ == "__main__":
    main()
