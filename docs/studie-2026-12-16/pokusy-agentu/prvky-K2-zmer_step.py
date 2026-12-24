"""Pomůcka pokusů: změří jednu izolovanou kontrolu STEP (StepTask) pro zadaný soubor.

Použití: zmer_step.py soubor.step [čekat_s]
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SKODACAD_HOME", str(Path(__file__).resolve().parent / "home"))


def main() -> None:
    path = Path(sys.argv[1])
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 100.0
    from skodacad.step_task import StepTask

    data = path.read_bytes()
    started = time.monotonic()
    task = StepTask(data)
    try:
        while (outcome := task.poll()) is None and time.monotonic() - started < limit:
            time.sleep(0.02)
    finally:
        task.cancel()
    elapsed = time.monotonic() - started
    if outcome is None:
        print(f"{path.name}: do {limit:g} s bez výsledku")
    elif outcome.error:
        print(f"{path.name} ({len(data) / 1024 / 1024:.2f} MiB): chyba po {elapsed:.1f} s: "
              f"{outcome.error}")
    else:
        print(f"{path.name} ({len(data) / 1024 / 1024:.2f} MiB): převod {elapsed:.1f} s, "
              f"objem {outcome.facts.volume_mm3:.3f} mm³, těles {outcome.facts.solids}, "
              f"převedený tvar {len(outcome.shape_bytes) / 1024 / 1024:.2f} MiB")


if __name__ == "__main__":
    main()
