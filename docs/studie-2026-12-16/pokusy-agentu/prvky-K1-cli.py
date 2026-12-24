"""Pokus prvky-K1 (příkazová řádka): `skodacad build` modelu s vloženým STEP.

Použití: prvky-K1-cli.py kontrola|rozbaleni
  kontrola  – běžný běh příkazu build (výstupy do složky pokusů)
  rozbaleni – stejný příkaz, ale rodič odpověď pomocného procesu nerozbalí
              (chybí třída StepFacts → výjimka AttributeError z pickle v Connection.recv)
Spouštět pod vnějším `timeout`; návratový kód 124 = příkaz se sám neukončil.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault("SKODACAD_HOME", str(HERE / "home"))
REPO = Path("/home/user/SkodaCAD")
STEP = REPO / "tests/fixtures/step/01-jedno-teleso.step"

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "kontrola"
    from skodacad.document import Document
    from skodacad.step_source import source_record

    model = HERE / "prvky-K1-model-step.json"
    Document(name="STEP kvádr", features=[
        {"id": "step1", "type": "step_import", "name": "Kvádr",
         **source_record(STEP.read_bytes(), "kvadr.step")}]).save(model)
    if mode == "rozbaleni":
        import skodacad.step_probe as step_probe
        import skodacad.step_task  # noqa: F401 – načíst dřív, než třída z modulu zmizí

        del step_probe.StepFacts
    from skodacad.cli import main

    print(f"=== skodacad build {model.name} -o {HERE / 'out'} --format step (režim {mode})",
          flush=True)
    code = main(["build", str(model), "-o", str(HERE / "out"), "--format", "step"])
    print(f"=== příkaz skončil, návratový kód {code}", flush=True)
    sys.stdout.flush()
    os._exit(code)
