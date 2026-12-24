"""Pokus prvky-K1: zůstane synchronní import STEP viset, když příjem odpovědi selže jinou
výjimkou než EOFError/OSError?

Režimy (první argument):
  kontrola   – běžný synchronní přepočet modelu s vloženým STEP (bez zásahu)
  pamet      – odpověď pomocného procesu dorazí, ale její převzetí skončí MemoryError
               (vyvolaná uměle v Connection.recv rodiče = „nedostatek paměti“)
  rozbaleni  – odpověď nejde v rodiči rozbalit (skutečná chyba pickle: třída StepFacts
               v modulu rodiče chybí = „chyba rozbalení“)
Druhý argument = kolik sekund čekat na dokončení přepočtu (výchozí 20).
Zásahy jsou jen v paměti tohoto procesu; kód programu se nemění.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("SKODACAD_HOME", str(Path(__file__).resolve().parent / "home"))

REPO = Path("/home/user/SkodaCAD")
STEP = REPO / "tests/fixtures/step/01-jedno-teleso.step"


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "kontrola"
    wait_s = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0

    import skodacad.step_probe as step_probe
    import skodacad.step_task as step_task
    from skodacad.document import Document
    from skodacad.rebuild import rebuild
    from skodacad.step_source import source_record

    document = Document(features=[{"id": "step1", "type": "step_import", "name": "Kvádr",
                                   **source_record(STEP.read_bytes(), "kvadr.step")}])

    tasks: list = []
    original_init = step_task.StepTask.__init__

    def recording_init(self, *args, **kwargs):  # jen si zapamatuje vzniklou úlohu
        original_init(self, *args, **kwargs)
        tasks.append(self)

    step_task.StepTask.__init__ = recording_init

    thread_errors: list[str] = []

    def hook(args):  # výjimka, která ukončila některé vlákno
        thread_errors.append(f"vlákno „{args.thread.name}“ skončilo výjimkou "
                             f"{args.exc_type.__name__}: {args.exc_value}")

    threading.excepthook = hook

    if mode == "pamet":
        from multiprocessing import connection

        real_recv = connection.Connection.recv

        def failing_recv(self):
            real_recv(self)  # zpráva z pomocného procesu opravdu dorazila
            raise MemoryError("uměle: nedostatek paměti při převzetí odpovědi")

        connection.Connection.recv = failing_recv
    elif mode == "rozbaleni":
        del step_probe.StepFacts  # rodič pak odpověď (StepFacts, bajty) nerozbalí
    elif mode != "kontrola":
        raise SystemExit(f"neznámý režim {mode}")

    outcome: dict = {}

    def work() -> None:
        started = time.monotonic()
        try:
            result = rebuild(document)
            error = result.first_error
            outcome["text"] = (f"přepočet skončil za {time.monotonic() - started:.1f} s: "
                               f"ok={result.ok}"
                               + (f", objem {result.part.volume:g} mm³" if result.part else "")
                               + (f", chyba: {error.message}" if error else ""))
        except BaseException as exc:  # noqa: BLE001 – výsledek pokusu
            outcome["text"] = (f"přepočet skončil výjimkou za {time.monotonic() - started:.1f} s: "
                               f"{type(exc).__name__}: {exc}")

    print(f"=== režim {mode}, čekám nejvýš {wait_s:g} s", flush=True)
    worker = threading.Thread(target=work, daemon=True, name="pokus-prepocet")
    started = time.monotonic()
    worker.start()
    worker.join(wait_s)
    waited = time.monotonic() - started
    if not worker.is_alive():
        print("  ", outcome["text"])
    else:
        print(f"   PŘEPOČET PO {waited:.1f} s STÁLE BĚŽÍ (rebuild se nevrátil)")
    for line in thread_errors:
        print("  ", line)
    for task in tasks:
        names = {t.name for t in threading.enumerate()}
        print(f"   stav úlohy StepTask: výsledek zveřejněn (_done)={task._done.is_set()}, "
              f"pomocný proces běží={task._process.is_alive()} "
              f"(exitcode={task._process.exitcode}), "
              f"vlákno dohledu žije={'step-monitor' in names}, "
              f"čtecí vlákno žije={'step-result' in names}, "
              f"do časového limitu úlohy zbývá {task._deadline - time.monotonic():.1f} s")
        if worker.is_alive():
            print(f"   task.poll() teď vrací: {task.poll()!r}")
    sys.stdout.flush()
    os._exit(0)  # visící vlákno přepočtu jinak nejde ukončit


if __name__ == "__main__":
    main()
