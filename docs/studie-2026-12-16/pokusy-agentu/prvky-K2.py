"""Pokus prvky-K2: opakuje se převod STEP při každém přepočtu? Kolikrát běží v okně?
Jak často se spouští `ps`, co se stane bez `ps` a jak dlouho trvá velký soubor?

Režimy (první argument):
  sync      – ModelSession bez pomocného procesu: import malého STEP + 3 změny parametru;
              počítá vzniklé úlohy StepTask, jejich procesy a volání `ps`
  velky     – totéž s větším STEP ze složky pokusů (druhý argument = soubor): doba každého přepočtu
  pozadi    – BackgroundRebuilder (cesta okna): dva přepočty téhož STEP, sleduje fázi převodu
  okno      – skutečné hlavní okno (offscreen, náhradní prohlížeč) + pomocný proces:
              jeden import STEP přes dialog; počítá převody (náhled + přepočet)
  bez-ps    – PATH bez programu `ps`: synchronní import i import na pozadí
Nic v repozitáři nemění; větší STEP si bere ze složky pokusů.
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
SMALL = REPO / "tests/fixtures/step/01-jedno-teleso.step"


class Counter:
    """Zapamatuje si vzniklé úlohy StepTask a volání `ps` (obojí jen obalí, chování nemění)."""

    def __init__(self) -> None:
        import skodacad.step_task as step_task

        self.tasks: list[tuple[float, int]] = []  # (čas vzniku, pid pomocného procesu)
        self.ps: list[float] = []
        original_init = step_task.StepTask.__init__
        counter = self

        def recording_init(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            counter.tasks.append((time.monotonic(), self._process.pid))

        step_task.StepTask.__init__ = recording_init
        real_run = step_task.subprocess.run

        def counting_run(args, *rest, **kwargs):
            if isinstance(args, (list, tuple)) and args and args[0] == "ps":
                counter.ps.append(time.monotonic())
            return real_run(args, *rest, **kwargs)

        step_task.subprocess.run = counting_run

    def since(self, mark: tuple[int, int]) -> tuple[int, int]:
        return len(self.tasks) - mark[0], len(self.ps) - mark[1]

    def mark(self) -> tuple[int, int]:
        return len(self.tasks), len(self.ps)


def timed(counter: Counter, label: str, action) -> None:
    mark = counter.mark()
    started = time.monotonic()
    result = action()
    elapsed = time.monotonic() - started
    tasks, ps = counter.since(mark)
    state = ""
    if result is not None and hasattr(result, "ok"):
        error = result.first_error
        state = (f", ok={result.ok}"
                 + (f", objem {result.part.volume:.1f} mm³" if result.part is not None else "")
                 + (f", chyba: {error.message}" if error else ""))
    rate = f" (≈ {ps / elapsed:.1f} za sekundu)" if elapsed > 0.5 and ps else ""
    print(f"  {label}: {elapsed:.1f} s, nových úloh StepTask {tasks}, volání ps {ps}{rate}{state}",
          flush=True)


def mode_sync(step: Path, changes: int) -> None:
    from skodacad.document import Document
    from skodacad.rebuild import rebuild
    from skodacad.session import ModelSession
    from skodacad.step_source import source_record

    counter = Counter()
    data = step.read_bytes()
    print(f"=== ModelSession bez pomocného procesu, STEP {step.name} "
          f"({len(data) / 1024 / 1024:.2f} MiB)")
    session = ModelSession()
    session.new_document()
    timed(counter, "import STEP (add_step_import)",
          lambda: (session.add_step_import(data, step.name), session.result)[1])
    timed(counter, "přidání parametru A=1 (prvek STEP beze změny)",
          lambda: session.add_parameter("A", "1"))
    for value in range(2, 2 + changes - 1):
        timed(counter, f"změna parametru A={value}",
              lambda value=value: session.set_parameter("A", str(value)))
    pids = [pid for _, pid in counter.tasks]
    print(f"  celkem úloh StepTask {len(pids)}, různých pomocných procesů {len(set(pids))}: {pids}")
    if changes >= 3:
        document = Document(features=[{"id": "step1", "type": "step_import",
                                       **source_record(data, step.name)}])
        print("=== tentýž nezměněný dokument přepočítaný dvakrát za sebou (rebuild)")
        for index in (1, 2):
            timed(counter, f"rebuild č. {index}", lambda: rebuild(document))


def mode_background(step: Path) -> None:
    from skodacad.document import Document
    from skodacad.step_source import source_record
    from skodacad.worker import BackgroundRebuilder

    data = step.read_bytes()
    plain = Document(parameters={"A": 1}, features=[
        {"id": "s", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "rectangle", "width": 40, "height": 30}]},
        {"id": "e", "type": "extrude", "sketch": "s", "distance": 20}])
    imported = Document(parameters={"A": 1}, features=[
        {"id": "step1", "type": "step_import", **source_record(data, step.name)}])
    print(f"=== BackgroundRebuilder (cesta okna), STEP {step.name} "
          f"({len(data) / 1024 / 1024:.2f} MiB)")
    runner = BackgroundRebuilder()
    try:
        def run(label: str, document: Document) -> None:
            phases: list[float] = []
            stop = threading.Event()

            def watch() -> None:  # jak dlouho měl pracující proces zapnutou fázi převodu STEP
                active = 0.0
                last = time.monotonic()
                while not stop.is_set():
                    now = time.monotonic()
                    worker = runner._active
                    if worker is not None and worker.step_phase.is_set():
                        active += now - last
                    last = now
                    time.sleep(0.002)
                phases.append(active)

            started = time.monotonic()
            runner.submit(document.to_dict())
            pid = runner._active.process.pid
            watcher = threading.Thread(target=watch, daemon=True)
            watcher.start()
            outcome = runner.wait(timeout=100)
            elapsed = time.monotonic() - started
            stop.set()
            watcher.join()
            if outcome is None:
                state = "bez výsledku do 100 s"
            elif outcome.error:
                state = f"chyba: {outcome.error}"
            else:
                state = f"ok={outcome.result.ok}, objem {outcome.result.part.volume:.1f} mm³"
            print(f"  {label}: {elapsed:.2f} s (proces {pid}), z toho fáze převodu STEP "
                  f"≈ {phases[0]:.2f} s; {state}", flush=True)

        run("zahřátí – kvádr bez STEP", plain)
        run("kvádr bez STEP, A=2", plain.with_parameters({"A": 2}))
        run("model se STEP, A=1", imported)
        for value in range(2, 1 + (int(sys.argv[3]) if len(sys.argv) > 3 else 3)):
            run(f"model se STEP, A={value} (prvek STEP beze změny)",
                imported.with_parameters({"A": value}))
    finally:
        runner.close()


def mode_window(step: Path) -> None:
    sys.path.insert(0, str(REPO / "tests"))
    from PySide6 import QtWidgets
    from PySide6.QtTest import QTest

    from skodacad.gui.main_window import MainWindow
    from skodacad.worker import BackgroundRebuilder
    from test_gui import FakeViewer

    counter = Counter()
    if os.environ.get("PRVKY_BEZ_PS"):
        empty = HERE / "prvky-K2-prazdna-cesta"
        empty.mkdir(exist_ok=True)
        os.environ["PATH"] = str(empty)
        import shutil

        print(f"    (PATH bez ps: shutil.which('ps') = {shutil.which('ps')})")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    runner = BackgroundRebuilder()
    window = MainWindow(viewer_factory=FakeViewer, user_dir=HERE / "home", runner=runner)
    phases: dict[int, float] = {}
    edges: list[tuple[float, int]] = []
    stop = threading.Event()

    def watch() -> None:  # náběhy fáze převodu STEP v procesech přepočtu
        state: dict[int, bool] = {}
        last = time.monotonic()
        while not stop.is_set():
            now = time.monotonic()
            for worker in [runner._active, *list(runner._idle)]:
                if worker is None:
                    continue
                pid = worker.process.pid
                on = worker.step_phase.is_set()
                if on and not state.get(pid):
                    edges.append((now, pid))
                if on:
                    phases[pid] = phases.get(pid, 0.0) + now - last
                state[pid] = on
            last = now
            time.sleep(0.002)

    try:
        window.session.new_document()
        window._reload_all()
        prompts: list[str] = []
        QtWidgets.QFileDialog.getOpenFileName = staticmethod(lambda *a, **kw: (str(step), ""))

        def confirm(*args):
            prompts.append(args[2])
            return QtWidgets.QMessageBox.StandardButton.Yes

        QtWidgets.QMessageBox.question = staticmethod(confirm)
        errors: list[tuple[str, str]] = []
        window._error = lambda title, message: errors.append((title, message))
        watcher = threading.Thread(target=watch, daemon=True)
        watcher.start()
        print(f"=== hlavní okno (offscreen) s pomocným procesem, STEP {step.name} "
              f"({step.stat().st_size / 1024 / 1024:.2f} MiB)")
        started = time.monotonic()
        window.import_step_dialog()
        dialog_done = time.monotonic() - started
        deadline = time.monotonic() + 90
        while window.session.computing and time.monotonic() < deadline:
            QTest.qWait(50)
        total = time.monotonic() - started
        result = window.session.result
        print(f"  dialog importu (náhled + potvrzení) {dialog_done:.1f} s, hotový přepočet po "
              f"{total:.1f} s; chyby okna: {errors}")
        print(f"  náhled: úloh StepTask {len(counter.tasks)} "
              f"(procesy {[pid for _, pid in counter.tasks]})")
        print(f"  přepočet po potvrzení: náběhů fáze převodu STEP v procesu přepočtu "
              f"{len(edges)} (procesy {[pid for _, pid in edges]}), "
              f"trvání ≈ {sum(phases.values()):.2f} s")
        print(f"  výsledek: ok={result.ok if result else None}, "
              f"objem {result.part.volume:.1f} mm³" if result and result.part
              else f"  výsledek: bez dílu; prvků v modelu {len(window.session.document.features)}")
        print(f"  → převodů téhož souboru při jednom importu: "
              f"{len(counter.tasks) + len(edges)}")
        mark_edges = len(edges)
        started = time.monotonic()
        window.session.add_parameter("A", "1")
        deadline = time.monotonic() + 90
        while window.session.computing and time.monotonic() < deadline:
            QTest.qWait(50)
        print(f"  další změna (přidání parametru A): {time.monotonic() - started:.1f} s, "
              f"nových převodů STEP v procesu přepočtu {len(edges) - mark_edges}, "
              f"nových úloh StepTask {len(counter.tasks) - 1}")
    finally:
        stop.set()
        window.session.dirty = False
        window.close()
        app.processEvents()
        runner.close()


def mode_without_ps(step: Path) -> None:
    import shutil

    empty = HERE / "prvky-K2-prazdna-cesta"
    empty.mkdir(exist_ok=True)
    print(f"=== bez programu ps: před změnou PATH shutil.which('ps') = {shutil.which('ps')}")
    os.environ["PATH"] = str(empty)
    print(f"    po změně PATH={empty}: shutil.which('ps') = {shutil.which('ps')}")
    from skodacad.document import Document
    from skodacad.rebuild import rebuild
    from skodacad.step_source import source_record
    from skodacad.worker import BackgroundRebuilder

    counter = Counter()
    document = Document(features=[{"id": "step1", "type": "step_import",
                                   **source_record(step.read_bytes(), step.name)}])
    for index in (1, 2):
        timed(counter, f"synchronní rebuild č. {index}", lambda: rebuild(document))
    repeats = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    runner = BackgroundRebuilder()
    tally: dict[str, int] = {}
    try:
        for index in range(1, repeats + 1):
            started = time.monotonic()
            runner.submit(document.with_parameters({}).to_dict())
            outcome = runner.wait(timeout=60)
            text = ("bez výsledku" if outcome is None else f"chyba: {outcome.error}"
                    if outcome.error else f"ok={outcome.result.ok}")
            tally[text] = tally.get(text, 0) + 1
            if repeats <= 4:
                print(f"  přepočet na pozadí č. {index}: {time.monotonic() - started:.1f} s; "
                      f"{text}")
        print(f"  přepočet na pozadí, {repeats} pokusů: {tally}")
    finally:
        runner.close()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "sync"
    step = Path(sys.argv[2]) if len(sys.argv) > 2 else SMALL
    if mode == "sync":
        mode_sync(step, 4)
    elif mode == "velky":
        mode_sync(step, 2)
    elif mode == "pozadi":
        mode_background(step)
    elif mode == "okno":
        mode_window(step)
    elif mode == "bez-ps":
        mode_without_ps(step)
    else:
        raise SystemExit(f"neznámý režim {mode}")
    sys.stdout.flush()
    os._exit(0)
