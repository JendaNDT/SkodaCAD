"""K5: kontrola na pozadí čte díly znovu z disku; okno převezme nálezy pro jinou geometrii."""
import json, os, sys, tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
REPO = Path("/home/user/SkodaCAD")
sys.path.insert(0, str(REPO / "tests"))


def main():
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    from skodacad.assembly_check import check
    from skodacad.gui.assembly_window import AssemblyWindow
    from skodacad.worker import BackgroundRebuilder
    from test_gui import FakeViewer

    shown = []
    QMessageBox.warning = staticmethod(lambda *a, **k: shown.append((a[1], a[2])))
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)

    work = Path(tempfile.mkdtemp(prefix="k5-", dir=Path(__file__).parent))
    part = json.loads((REPO / "examples/sestavy/dily/nozicka.json").read_text(encoding="utf-8"))
    part_file = work / "valec.json"
    part_file.write_text(json.dumps(part, ensure_ascii=False), encoding="utf-8")  # D = 10
    assembly = {"format": "skodacad", "kind": "assembly", "version": 29, "name": "Dva válce",
                "units": "mm", "parameters": {},
                "components": [
                    {"id": "a", "name": "A", "source": {"path": "valec.json"},
                     "placement": {"position": [0, 0, 0], "rotation": [0, 0, 0]}},
                    {"id": "b", "name": "B", "source": {"path": "valec.json"},
                     "placement": {"position": [12, 0, 0], "rotation": [0, 0, 0]}}]}
    file = work / "dva.json"
    file.write_text(json.dumps(assembly, ensure_ascii=False), encoding="utf-8")

    def wait(condition, what):
        for _ in range(900):
            if condition():
                return
            QTest.qWait(100)
        raise AssertionError("nedoběhlo: " + what)

    def table(w):
        return [[w.findings.item(r, c).text() if w.findings.item(r, c) else "" for c in range(w.findings.columnCount())]
                for r in range(w.findings.rowCount())]

    runner = BackgroundRebuilder()
    w = AssemblyWindow(FakeViewer, runner=runner, user_dir=work)
    try:
        assert w.open_assembly(file)
        w.show()
        wait(lambda: not w.computing, "díly")
        r = w.session.result
        print("okno po otevření: complete", r.complete, "| objem", round(r.volume_mm3, 2),
              "(2 válce D=10, h=3 → 2·π·25·3 = 471,24) | rozteč 12 → mezera 2 mm")
        direct = check(r, w.session.assembly.checks)
        print("kontrola přímo nad geometrií, kterou okno ukazuje:", [(f.kind, f.volume, f.distance) for f in direct.findings])

        # soubor dílu se změní na disku (jiný program, synchronizace…), okno mezitím nic nesestaví
        part["parameters"]["D"] = 30
        part_file.write_text(json.dumps(part, ensure_ascii=False), encoding="utf-8")
        key_before = w.session.check_key()
        w.run_check()
        print("kontrola spuštěna na pozadí:", w.checking, "| dialogy:", shown)
        wait(lambda: not w.checking, "kontrola")
        print("hláška stavového řádku:", repr(w.statusBar().currentMessage()))
        last = w.session.last_check()
        print("okno převzalo výsledek:", last is not None,
              "| klíč okna stejný jako při spuštění:", w.session.check_key() == key_before)
        if last is not None:
            print("převzaté nálezy:", [(f.kind, None if f.volume is None else round(f.volume, 2), f.distance) for f in last.findings])
        print("tabulka nálezů v okně:", table(w))
        r = w.session.result
        print("geometrie, kterou okno pořád ukazuje: objem", round(r.volume_mm3, 2),
              "| objem ve 3D:", round(w.viewer.parts[-1][0].volume, 2))
        print("text panelu kontroly:", w.check_note.text()[:200].replace("\n", " / "))
    finally:
        w.session.dirty = False
        w.close()
        runner.close()


if __name__ == "__main__":
    main()
