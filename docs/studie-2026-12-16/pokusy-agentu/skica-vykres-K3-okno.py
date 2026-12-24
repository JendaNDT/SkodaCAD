"""Pokus skica-vykres-K3: náhled a export výkresu běží ve vlákně okna a nejde zastavit.

Okno offscreen s náhradním 3D prohlížečem (tests/test_gui.py) a se skutečným pomocným
procesem přepočtu (BackgroundRebuilder) – jako aplikace. Díl: ukázka examples/cep.json
(kopie ve scratchpadu), volitelně s více příčnými dírami (argument = počet děr).

Měří se: doba akce „Náhled výkresu“, počet tiků časovače Qt (20 ms) během ní, vlákno,
ve kterém běží promítání pohledů, a zda šlo výpočet zastavit akcí „Zastavit přepočet“.
"""

import json
import os
import sys
import threading
import time
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
REPO = Path("/home/user/SkodaCAD")
sys.path.insert(0, str(REPO / "tests"))


def main() -> None:
    holes = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

    from test_gui import FakeViewer

    from skodacad import drawing_sheet
    from skodacad.gui import drawing_preview
    from skodacad.gui.main_window import MainWindow
    from skodacad.worker import BackgroundRebuilder

    data = json.loads((REPO / "examples" / "cep.json").read_text(encoding="utf-8"))
    for feature in data["features"]:
        if feature["id"] == "zavlacka":
            feature["positions"] = [[32 - 8 * i, 0] for i in range(holes)]
    model = HERE / f"skica-vykres-K3-cep-{holes}.json"
    model.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    qt = QApplication.instance() or QApplication([])
    boxes = []
    for name in ("critical", "warning", "information"):
        setattr(QMessageBox, name, staticmethod(
            lambda _p, title, text, *a, _n=name, **k: boxes.append((_n, title, text))
            or QMessageBox.StandardButton.Ok))
    shown = []
    drawing_preview.DrawingPreviewDialog.exec = lambda self: shown.append(self) or 0

    runner = BackgroundRebuilder()
    user = HERE / "home" / "k3-okno"
    user.mkdir(parents=True, exist_ok=True)
    window = MainWindow(viewer_factory=FakeViewer, examples_dir=REPO / "examples",
                        user_dir=user, runner=runner)
    try:
        window.show()
        started = time.monotonic()
        window.open_model(model)
        while window.session.computing and time.monotonic() - started < 120:
            qt.processEvents()
            time.sleep(0.01)
        print(f"model otevřen a přepočítán na pozadí za {time.monotonic() - started:.2f} s; "
              f"ok={window.session.result.ok}, computing={window.session.computing}")

        ticks = []
        timer = QTimer()
        timer.timeout.connect(lambda: ticks.append(time.monotonic()))
        timer.start(20)

        # kontrola: běžná smyčka událostí tiká
        mark = time.monotonic()
        while time.monotonic() - mark < 0.5:
            qt.processEvents()
            time.sleep(0.005)
        print(f"kontrola: za 0,5 s běžné smyčky událostí {len(ticks)} tiků časovače")

        # záznam z nitra výpočtu pohledů
        seen = []
        original = drawing_sheet.project_view

        def spy(part, name, scale=1.0):
            seen.append({"pohled": name,
                         "hlavni_vlakno": threading.current_thread() is threading.main_thread(),
                         "session.computing": window.session.computing,
                         "Zastavit povoleno": window.stop_action.isEnabled(),
                         "Zastavit vidět": window.stop_button.isVisible()})
            return original(part, name, scale)

        drawing_sheet.project_view = spy

        stops = []

        def try_stop() -> None:  # uživatel by chtěl po 0,2 s zastavit
            stops.append((time.monotonic(), window.stop_action.isEnabled(),
                          window.session.cancel()))

        QTimer.singleShot(200, try_stop)
        ticks.clear()
        begin = time.monotonic()
        window.drawing_preview_action.trigger()
        took = time.monotonic() - begin
        during = len(ticks)
        print(f"NÁHLED VÝKRESU: akce trvala {took:.2f} s; tiků časovače během ní: {during}; "
              f"náhled otevřen: {len(shown)}; okna s chybou: {boxes}")
        for record in seen:
            print("   uvnitř výpočtu:", record)
        mark = time.monotonic()
        while time.monotonic() - mark < 0.5:
            qt.processEvents()
            time.sleep(0.005)
        if stops:
            print(f"   pokus o zastavení naplánovaný na 0,20 s se provedl až za "
                  f"{stops[0][0] - begin:.2f} s od spuštění; akce Zastavit povolená="
                  f"{stops[0][1]}, session.cancel() vrátil {stops[0][2]}")
        else:
            print("   pokus o zastavení se neprovedl vůbec")
        seen.clear()
        boxes.clear()

        # export PDF stejnou cestou okna
        target = HERE / f"skica-vykres-K3-cep-{holes}.pdf"
        if target.exists():
            target.unlink()
        QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(target), "PDF"))
        ticks.clear()
        begin = time.monotonic()
        window.drawing_export_action.trigger()
        took = time.monotonic() - begin
        size = target.stat().st_size if target.exists() else 0
        head = target.read_bytes()[:5] if target.exists() else b""
        print(f"EXPORT PDF: akce trvala {took:.2f} s; tiků časovače během ní: {len(ticks)}; "
              f"soubor {size} bajtů, začátek {head!r}; okna: {boxes}; stav: "
              f"{window.statusBar().currentMessage()!r}")
        print("   výpočtů pohledů při exportu:", len(seen),
              "| všechny v hlavním vlákně:", all(r["hlavni_vlakno"] for r in seen))
        timer.stop()
    finally:
        window.session.dirty = False
        window.close()
        runner.close()


if __name__ == "__main__":
    main()
