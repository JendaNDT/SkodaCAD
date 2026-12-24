"""panely-K1: náhled varianty v panelu „Konstrukční návrh“ přepočítává díl v hlavním vlákně okna.

Okno jako v aplikaci (pomocný proces pro přepočty = BackgroundRebuilder, prohlížeč náhradní).
Model = kopie ukázky svařených plechů (RT studie objemu svaru, hrubší síť kvůli délce pokusu);
ve variantě „pomalý díl“ navíc vymodelovaný závit M6 × 8 v plechu (přepočet dílu ~4 s).
Měří se: kde a jak dlouho běží rebuild při kliknutí na řádek tabulky, jak dlouho stojí smyčka
událostí okna, zda je vidět čekací kurzor / ukazatel průběhu / Zastavit, kolikrát rebuild spustí
export zprávy, a kurzor při odhadu ze Spustit návrh a z Odhad doby.
"""
import copy
import inspect
import json
import os
import sys
import threading
import time

import panely_spolecne as ps

DESIGN = {"study": "s2", "parameters": [{"name": "B", "values": [100, 110, 120]}],
          "options": {"verify": False, "rejected": False}}
THREAD = {"id": "zavit", "type": "hole", "name": "Závit pro 3D tisk", "kind": "tapped",
          "size": "M6", "plane": "XY", "offset": "t", "positions": [[-100, -30]], "depth": 8,
          "modeled_thread": True}


def run(label: str, slow: bool) -> None:
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

    import skodacad.gui.design_panel as dp
    from skodacad.session import ModelSession
    from skodacad.worker import BackgroundRebuilder

    print(f"\n=== {label} ===", flush=True)
    folder = ps.profile("panely/K1-" + ("pomaly" if slow else "rychly"))
    data = json.loads((ps.EXAMPLES / "ndt" / "cilove_objemy" / "tupy_svar_objem.json")
                      .read_text(encoding="utf-8"))
    data = copy.deepcopy(data)
    for study in data["ndt"]["studies"]:
        if study["id"] == "s2":
            study["rt"]["step_mm"] = 6        # hrubší síť = kratší pokus
            study["rt"]["image_step_mm"] = 20
    if slow:
        data["features"].append(copy.deepcopy(THREAD))
    model = folder / "svar.json"
    model.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    runner = BackgroundRebuilder()
    window = ps.make_window(folder, runner=runner)
    session = window.session
    try:
        t0 = time.perf_counter()
        assert window.open_model(model)
        ps.settle(window)
        print(f"otevření dílu (přepočet v pomocném procesu): {time.perf_counter() - t0:.2f} s; "
              f"ploch {len(session.result.part.faces())}, objem {session.result.part.volume:.1f}",
              flush=True)
        for record in list(session.ndt_studies):
            if record.state == "stale":
                session.confirm_ndt_study(record.id)
                ps.settle(window)
        session.set_ndt_design(DESIGN)
        ps.settle(window)
        window.show()
        window.show_design()
        window._refresh_all()
        QTest.qWait(200)
        panel = window.design_panel

        # --- záznamníky (jen pozorují, chování nemění) --------------------------------
        main_thread, main_pid = threading.main_thread(), os.getpid()
        rebuilds: list[dict] = []
        original_rebuild = dp.rebuild

        def recording_rebuild(*args, **kwargs):
            cursor = QApplication.overrideCursor()
            names = [frame.function for frame in inspect.stack()[1:12]]
            info = {"v hlavním vlákně okna": threading.current_thread() is main_thread
                    and os.getpid() == main_pid,
                    "volá": "export" if "export" in names else "preview",
                    "čekací kurzor": cursor.shape().name if cursor is not None else None,
                    "session.computing": session.computing,
                    "Zastavit povoleno": window.stop_action.isEnabled(),
                    "ukazatel průběhu vidět": window.progress_bar.isVisible()}
            start = time.perf_counter()
            try:
                return original_rebuild(*args, **kwargs)
            finally:
                info["s"] = round(time.perf_counter() - start, 2)
                rebuilds.append(info)

        dp.rebuild = recording_rebuild
        estimates: list[tuple] = []
        original_estimate = session.ndt_design_estimate

        def recording_estimate(*args, **kwargs):
            cursor = QApplication.overrideCursor()
            names = [frame.function for frame in inspect.stack()[1:8]]
            start = time.perf_counter()
            try:
                return original_estimate(*args, **kwargs)
            finally:
                estimates.append(("Spustit návrh" if "start" in names else "Odhad doby",
                                  cursor.shape().name if cursor is not None else None,
                                  round(time.perf_counter() - start, 2)))

        session.ndt_design_estimate = recording_estimate
        temporary: list[dict] = []
        original_init = ModelSession.__init__
        original_draw = ModelSession._rt_volume_drawing

        def recording_init(self, *args, **kwargs):
            names = [frame.function for frame in inspect.stack()[1:6]]
            temporary.append({"ModelSession() z": names[0]})
            original_init(self, *args, **kwargs)

        def recording_draw(self, *args, **kwargs):
            temporary.append({"_rt_volume_drawing na dočasné session": self is not session,
                              "má pomocný proces": self._runner is not None})
            return original_draw(self, *args, **kwargs)

        ModelSession.__init__ = recording_init
        ModelSession._rt_volume_drawing = recording_draw
        asked: list[str] = []
        QMessageBox.question = staticmethod(
            lambda *a, **k: (asked.append(a[2].splitlines()[-1]),
                             QMessageBox.StandardButton.Yes)[1])
        ticks: list[float] = []
        ticker = QTimer()
        ticker.setInterval(10)
        ticker.timeout.connect(lambda: ticks.append(time.perf_counter()))
        ticker.start()

        def longest_gap(since: float) -> float:
            marks = [since] + [t for t in ticks if t >= since] + [time.perf_counter()]
            return max(b - a for a, b in zip(marks, marks[1:]))

        # --- Odhad doby × Spustit návrh ------------------------------------------------
        QTest.qWait(100)
        mark = time.perf_counter()
        QTimer.singleShot(0, panel.estimate_action.trigger)
        QTest.qWait(300)
        gap_estimate = longest_gap(mark)
        QTest.qWait(100)
        mark = time.perf_counter()
        QTimer.singleShot(0, panel.run_action.trigger)
        QTest.qWait(300)
        gap_start = longest_gap(mark)
        print("odhad (kdo, čekací kurzor, s):", estimates)
        print(f"  okno nereagovalo: Odhad doby {gap_estimate:.2f} s, Spustit návrh "
              f"{gap_start:.2f} s; dotaz před spuštěním: {asked}")
        t0 = time.perf_counter()
        ps.settle(window, 200)
        QTest.qWait(200)
        outcome = session.ndt_design
        print(f"výpočet návrhu v pomocném procesu: {time.perf_counter() - t0:.1f} s; varianty:",
              [(v.label, v.status, v.values) for v in outcome.variants], flush=True)
        print("  řádků tabulky:", panel.table.rowCount(), "| rebuildů v okně zatím:",
              len(rebuilds))

        # --- kliknutí myší na řádek varianty --------------------------------------------
        rebuilds.clear()
        temporary.clear()
        shown_before = len(window.viewer.parts)
        item = panel.table.item(1, 0)
        position = panel.table.visualItemRect(item).center()

        def click():
            QTest.mouseClick(panel.table.viewport(), Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.NoModifier, position)

        QTest.qWait(100)
        mark = time.perf_counter()
        QTimer.singleShot(0, click)
        QTest.qWait(300)
        gap_click = longest_gap(mark)
        if not panel.preview_banner.text():
            print("  (klik myší řádek nevybral – vybírám řádek programově)")
            mark = time.perf_counter()
            QTimer.singleShot(0, lambda: panel.table.selectRow(1))
            QTest.qWait(300)
            gap_click = longest_gap(mark)
        print(f"KLIK na řádek „{item.text()}“: banner=„{panel.preview_banner.text()}“")
        print("  rebuild při kliknutí:", rebuilds)
        print(f"  smyčka událostí okna stála {gap_click:.2f} s (časovač 10 ms netikal)")
        print("  v prohlížeči je jiný díl než session.result.part:",
              len(window.viewer.parts) > shown_before
              and window.viewer.parts[-1][0] is not session.result.part,
              "| model beze změny: B =", session.document.parameters["B"],
              "| kroků Zpět:", len(session._undo))
        print("  dočasné objekty při náhledu:", temporary)

        # --- export zprávy ------------------------------------------------------------
        rebuilds.clear()
        output = folder / "zprava"
        output.mkdir()
        QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: str(output))
        QTest.qWait(100)
        mark = time.perf_counter()
        QTimer.singleShot(0, panel.export_action.trigger)
        QTest.qWait(300)
        gap_export = longest_gap(mark)
        print(f"EXPORT zprávy: {len(rebuilds)} rebuildů v hlavním vlákně "
              f"(volá: {[r['volá'] for r in rebuilds]}, s: {[r['s'] for r in rebuilds]}), "
              f"okno nereagovalo {gap_export:.2f} s; soubory: "
              f"{sorted(p.name for p in output.iterdir())}")
        print("  čekací kurzor / ukazatel průběhu / Zastavit během exportu:",
              sorted({(r['čekací kurzor'], r['ukazatel průběhu vidět'], r['Zastavit povoleno'])
                      for r in rebuilds}))
        ticker.stop()
    finally:
        dp.rebuild = original_rebuild if "original_rebuild" in locals() else dp.rebuild
        if "original_init" in locals():
            ModelSession.__init__ = original_init
            ModelSession._rt_volume_drawing = original_draw
        session.dirty = False
        window.close()
        runner.close()


def main() -> None:
    ps.qt_app()
    errors = ps.record_slot_errors()
    shown = ps.record_messages()
    which = sys.argv[1] if len(sys.argv) > 1 else "oba"
    if which in ("rychly", "oba"):
        run("Rychlý díl (ukázka tupy_svar_objem.json, RT objem svaru)", slow=False)
    if which in ("pomaly", "oba"):
        run("Pomalý díl (totéž + vymodelovaný závit M6 × 8)", slow=True)
    print("\nhlášky oken:", shown)
    print("chyby slotů:", [repr(e) for e in errors])


if __name__ == "__main__":
    main()
