"""Pokus prvky-K1 (doplněk): skutečný nedostatek paměti v rodiči při příjmu odpovědi.

Na rozdíl od prvky-K1.py se výjimka nevyvolává uměle v Pythonu. Rodič dostane po spuštění
pomocného procesu tvrdý strop adresního prostoru (RLIMIT_AS = aktuální velikost + rezerva)
a volnou paměť haldy si obsadí; odpověď (převedený tvar, stovky kB) se pak do paměti nevejde.
Sleduje se, zda synchronní přepočet skončí chybou, nebo zůstane viset.

Použití: prvky-K1-pamet-skutecna.py soubor.step rezerva_MiB čekat_s
Strop platí jen pro tento proces (pomocný proces STEP už běží a strop nedědí).
"""
from __future__ import annotations

import os
import resource
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("SKODACAD_HOME", str(Path(__file__).resolve().parent / "home"))


def vm_bytes() -> int:
    with open("/proc/self/statm", encoding="ascii") as stream:
        return int(stream.read().split()[0]) * os.sysconf("SC_PAGE_SIZE")


def main() -> None:
    step = Path(sys.argv[1])
    margin = int(float(sys.argv[2]) * 1024 * 1024)
    wait_s = float(sys.argv[3])

    import skodacad.step_task as step_task
    from skodacad.document import Document
    from skodacad.rebuild import rebuild
    from skodacad.step_source import source_record

    document = Document(features=[{"id": "step1", "type": "step_import",
                                   **source_record(step.read_bytes(), step.name)}])
    tasks: list = []
    info: dict = {}
    hog: list = []
    original_limit = resource.getrlimit(resource.RLIMIT_AS)
    original_init = step_task.StepTask.__init__

    def limiting_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)  # pomocný proces už běží (strop nedědí)
        tasks.append(self)
        size = vm_bytes()
        resource.setrlimit(resource.RLIMIT_AS, (size + margin, original_limit[1]))
        info["limit"] = size + margin
        info["vm"] = size
        # obsadit volnou paměť haldy, aby velký blok neprošel z dřívějších zbytků
        try:
            while True:
                hog.append(bytearray(64 * 1024))
        except MemoryError:
            pass
        freed = hog[-4:]
        del hog[-4:]  # 256 kB zpět pro běžné drobné přidělování (dohled, ps)
        del freed
        info["hog"] = len(hog) * 64 // 1024

    step_task.StepTask.__init__ = limiting_init
    thread_errors: list[str] = []

    def hook(args):
        thread_errors.append(f"vlákno „{args.thread.name}“ skončilo výjimkou "
                             f"{args.exc_type.__name__}: {args.exc_value}")

    threading.excepthook = hook
    outcome: dict = {}

    def work() -> None:
        started = time.monotonic()
        try:
            result = rebuild(document)
            error = result.first_error
            outcome["text"] = (f"přepočet skončil za {time.monotonic() - started:.1f} s: "
                               f"ok={result.ok}" + (f", chyba: {error.message}" if error else ""))
        except BaseException as exc:  # noqa: BLE001 – výsledek pokusu
            outcome["text"] = (f"přepočet skončil výjimkou za {time.monotonic() - started:.1f} s: "
                               f"{type(exc).__name__}: {exc}")

    worker = threading.Thread(target=work, daemon=True, name="pokus-prepocet")
    started = time.monotonic()
    worker.start()
    worker.join(wait_s)
    waited = time.monotonic() - started
    alive = worker.is_alive()
    states = [(task._done.is_set(), task._process.is_alive(), task._process.exitcode)
              for task in tasks]
    names = {t.name for t in threading.enumerate()}
    hog.clear()
    resource.setrlimit(resource.RLIMIT_AS, original_limit)  # strop zrušit kvůli výpisu
    print(f"=== {step.name}: strop adresního prostoru rodiče {info.get('limit', 0) / 2**20:.0f} MiB "
          f"(velikost při nastavení {info.get('vm', 0) / 2**20:.0f} MiB, rezerva "
          f"{margin / 2**20:g} MiB, obsazeno {info.get('hog', 0)} MiB volné haldy)")
    if alive:
        print(f"   PŘEPOČET PO {waited:.1f} s STÁLE BĚŽÍ (rebuild se nevrátil)")
    else:
        print("  ", outcome.get("text"))
    for line in thread_errors:
        print("  ", line)
    for done, process_alive, exitcode in states:
        print(f"   stav úlohy StepTask: výsledek zveřejněn (_done)={done}, pomocný proces "
              f"běží={process_alive} (exitcode={exitcode}), vlákno dohledu žije="
              f"{'step-monitor' in names}, čtecí vlákno žije={'step-result' in names}")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
