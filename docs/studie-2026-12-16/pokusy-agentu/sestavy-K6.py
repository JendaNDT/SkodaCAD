"""K6: sestava z N různých souborů dílů v okně – kolikrát se sestaví a kolik to stojí."""
import json, os, sys, tempfile, time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
REPO = Path("/home/user/SkodaCAD")
sys.path.insert(0, str(REPO / "tests"))


def main():
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    from skodacad import assembly_build
    from skodacad.gui.assembly_window import AssemblyWindow
    from skodacad.worker import BackgroundRebuilder
    from test_gui import FakeViewer

    QMessageBox.warning = staticmethod(lambda *a, **k: None)
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)
    part = json.loads((REPO / "examples/sestavy/dily/nozicka.json").read_text(encoding="utf-8"))
    counts = {"read_source": 0, "locate": 0}
    orig_read, orig_locate = assembly_build.read_source, assembly_build.locate

    def read_source(file):
        counts["read_source"] += 1
        return orig_read(file)

    def locate(folder, relative):
        counts["locate"] += 1
        return orig_locate(folder, relative)

    assembly_build.read_source, assembly_build.locate = read_source, locate  # jen v tomto procesu

    runner = BackgroundRebuilder()
    sizes = [int(x) for x in sys.argv[1:]] or [5, 10, 20, 40]
    print("N | sestavení(rebuild) | read_source | locate | _refresh | čas rebuild s | čas _refresh s | celkem s")
    try:
        for n in sizes:
            work = Path(tempfile.mkdtemp(prefix=f"k6-{n}-", dir=Path(__file__).parent))
            components = []
            for i in range(n):
                p = dict(part, parameters={"D": 8 + i * 0.01, "h": 3})  # různý recept i soubor
                (work / f"dil_{i}.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
                components.append({"id": f"k{i}", "name": f"K{i}", "source": {"path": f"dil_{i}.json"},
                                   "placement": {"position": [(i % 10) * 12, (i // 10) * 12, 0],
                                                 "rotation": [0, 0, 0]}})
            file = work / "sestava.json"
            file.write_text(json.dumps({"format": "skodacad", "kind": "assembly", "version": 29,
                                        "name": f"N{n}", "units": "mm", "parameters": {},
                                        "components": components}, ensure_ascii=False), encoding="utf-8")
            w = AssemblyWindow(FakeViewer, runner=runner, user_dir=work)
            stat = {"rebuild": 0, "t_rebuild": 0.0, "refresh": 0, "t_refresh": 0.0}
            session_rebuild, window_refresh = w.session.rebuild, w._refresh

            def rebuild(session_rebuild=session_rebuild, stat=stat):
                t = time.perf_counter()
                try:
                    return session_rebuild()
                finally:
                    stat["rebuild"] += 1
                    stat["t_rebuild"] += time.perf_counter() - t

            def refresh(*a, window_refresh=window_refresh, stat=stat, **k):
                t = time.perf_counter()
                try:
                    return window_refresh(*a, **k)
                finally:
                    stat["refresh"] += 1
                    stat["t_refresh"] += time.perf_counter() - t

            w.session.rebuild, w._refresh = rebuild, refresh
            counts["read_source"] = counts["locate"] = 0
            start = time.perf_counter()
            assert w.open_assembly(file)
            w.show()
            for _ in range(2500):
                if not w.computing:
                    break
                QTest.qWait(20)
            total = time.perf_counter() - start
            assert not w.computing and w.session.result.complete, "nedoběhlo"
            print(f"{n} | {stat['rebuild']} | {counts['read_source']} | {counts['locate']} | {stat['refresh']} | "
                  f"{stat['t_rebuild']:.3f} | {stat['t_refresh']:.3f} | {total:.2f}")
            w.session.dirty = False
            w.close()
    finally:
        runner.close()


if __name__ == "__main__":
    main()
