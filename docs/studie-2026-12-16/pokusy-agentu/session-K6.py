"""Pokus session-K6: odeslání úlohy pomocnému procesu bez pojistky.

Část A (ModelSession): záložní pomocný proces mého vlastního BackgroundRebuilderu ukončím
(napodobení jeho pádu) a udělám běžnou úpravu parametru. Jaká výjimka přijde a v jakém
stavu zůstane dokument, historie a přepočet?

Část A2 (okno offscreen): totéž přes pole parametru v hlavním okně se zapojeným
zachytávačem neočekávaných chyb aplikace (gui/app._install_error_handler); QMessageBox
je nahrazený záznamem, aby nic nečekalo na kliknutí.

Část B: odpověď, kterou nejde zabalit (pickle). Přirozený vstup, který by ji vyrobil,
neznám – proto UMĚLÁ závada: v mém vlastním pomocném procesu zaměním
``skodacad.worker.encode_result`` za funkci vracející lambda. Co ohlásí okno/sezení?

Nic se nezapisuje do repozitáře; ukončuji jen procesy, které jsem sám spustil.
"""
import os
import sys
import threading
import time
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(SCRATCH / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.dont_write_bytecode = True

from skodacad.document import DocumentError  # noqa: E402
from skodacad.session import ModelSession  # noqa: E402
from skodacad.worker import BackgroundRebuilder, _Worker  # noqa: E402


def state(s: ModelSession) -> str:
    shown = s.result.parameters.get("t") if s.result is not None else None
    return (f"dokument t={s.document.parameters['t']}, kroků Zpět {len(s._undo)}, "
            f"dirty={s.dirty}, computing={s.computing}, těleso spočítané pro t={shown:g}, "
            f"_computed je aktuální dokument: {s._computed == s.document}, failure={s.failure!r}")


def kill_spare(runner: BackgroundRebuilder) -> None:
    spare = runner._idle[0]  # záložní proces, který dostane příští úlohu (_idle.pop(0))
    print(f"  připravené procesy: {[(w.process.pid, w.process.is_alive()) for w in runner._idle]}")
    spare.process.terminate()  # můj vlastní podproces – napodobení jeho pádu
    spare.process.join(10)
    print(f"  záložní proces {spare.process.pid} ukončen: žije={spare.process.is_alive()}, "
          f"kód={spare.process.exitcode}")


def part_a() -> None:
    print("=== Část A: mrtvý záložní proces, úprava přes ModelSession ===")
    runner = BackgroundRebuilder()
    try:
        s = ModelSession(runner)
        s.open_template("examples/priruba.json")
        assert s.wait(120)
        print("  před úpravou:", state(s))
        kill_spare(runner)
        try:
            s.set_parameter("t", "20")
            print("  set_parameter('t', '20'): bez výjimky")
        except DocumentError as exc:
            print(f"  set_parameter('t', '20') → DocumentError: {exc}")
        except Exception as exc:  # noqa: BLE001 – právě to zjišťujeme
            print(f"  set_parameter('t', '20') → {type(exc).__module__}.{type(exc).__name__}: {exc}"
                  f"  (je DocumentError: {isinstance(exc, DocumentError)}, "
                  f"je OSError: {isinstance(exc, OSError)})")
        print("  po výjimce:", state(s))
        print(f"  model_problem: {s.model_problem!r}")
        try:
            s.export(SCRATCH / "session-K6-export.step")
            print("  export: zapsán")
        except DocumentError as exc:
            print(f"  export → DocumentError: {exc}")
        print(f"  čeká sezení na výsledek? wait(3) vrátil {s.wait(3)}, computing={s.computing}")
        # Zotavení: další úprava (použije druhý, živý proces).
        try:
            s.set_parameter("t", "22")
            print("  další úprava t=22: přijata, wait:", s.wait(120), "|", state(s))
        except Exception as exc:  # noqa: BLE001
            print(f"  další úprava t=22 → {type(exc).__name__}: {exc}")
        print(f"  historie Zpět (t): {[d.parameters['t'] for d in s._undo]}")
    finally:
        runner.close()


def part_a2() -> None:
    print("=== Část A2: totéž v hlavním okně (offscreen) ===")
    sys.path.insert(0, "/home/user/SkodaCAD/tests")
    from PySide6 import QtWidgets
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QMessageBox

    from skodacad.gui import app as gui_app
    from skodacad.gui.main_window import MainWindow
    from test_gui import FakeViewer

    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    shown: list[str] = []
    QMessageBox.warning = staticmethod(lambda *a, **k: shown.append(f"warning | {a[1]} | {a[2]}"))
    QMessageBox.critical = staticmethod(lambda *a, **k: shown.append(f"critical | {a[1]} | {a[2]}"))
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)
    old_hook = sys.excepthook
    gui_app._install_error_handler(SCRATCH / "home" / "skodacad.log")  # jako app.main()

    user_dir = SCRATCH / "home" / "okno-K6"
    user_dir.mkdir(parents=True, exist_ok=True)
    runner = BackgroundRebuilder()
    window = MainWindow(viewer_factory=FakeViewer, examples_dir=Path("examples"),
                        user_dir=user_dir, runner=runner)

    def settle(timeout: float = 60.0) -> bool:
        end = time.monotonic() + timeout
        while window.session.computing and time.monotonic() < end:
            QTest.qWait(50)
        return not window.session.computing

    try:
        window.show()
        assert window.open_model(Path("examples/priruba.json"), template=True)
        assert settle()
        print("  před úpravou:", state(window.session))
        kill_spare(runner)
        field = window._param_fields["t"]
        field.setText("20")
        field.editingFinished.emit()  # jako Enter v poli parametru
        QTest.qWait(300)
        print(f"  hlášení okna (QMessageBox): {shown}")
        print(f"  stavový řádek: {window.statusBar().currentMessage()!r}")
        print("  po úpravě v okně:", state(window.session))
        print(f"  pole t v okně: {field.text()!r}; ukazatel přepočtu vidět: "
              f"{window.stop_action.isEnabled()}; titulek: {window.windowTitle()!r}")
    finally:
        sys.excepthook = old_hook
        window.session.cancel()
        window.session.dirty = False
        window.close()
        runner.close()
        application.processEvents()


def _faulty_worker(conn, phase) -> None:
    """Pomocný proces s umělou závadou: výsledek přepočtu nejde zabalit (pickle)."""
    import skodacad.worker as worker

    worker.encode_result = lambda result: {"part": lambda: None}
    worker._worker_main(conn, phase)


class FaultyRebuilder(BackgroundRebuilder):
    def _spawn(self) -> _Worker:
        parent, child = self._context.Pipe()
        phase = self._context.Event()
        process = self._context.Process(target=_faulty_worker, args=(child, phase), daemon=True,
                                        name="pokus-session-K6")
        process.start()
        child.close()
        worker = _Worker(process, parent, phase)
        threading.Thread(target=worker.guard_step, daemon=True).start()
        return worker


def part_b() -> None:
    print("=== Část B: odpověď, která nejde zabalit (UMĚLÁ závada v mém procesu) ===")
    runner = FaultyRebuilder()
    try:
        s = ModelSession(runner)
        s.open_template("examples/priruba.json")
        done = s.wait(120)
        print(f"  wait: {done}; computing={s.computing}; výsledek: {s.result}")
        print(f"  failure sezení: {s.failure!r}")
        print(f"  model_problem: {s.model_problem!r}")
    finally:
        runner.close()


if __name__ == "__main__":
    started = time.perf_counter()
    part_a()
    part_a2()
    part_b()
    print(f"celkem {time.perf_counter() - started:.1f} s")
