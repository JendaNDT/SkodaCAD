"""Průzkum pro session-K4: jak se opakují adresy (id) dílu při opakovaných přepočtech."""
import os
import sys
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(SCRATCH / "home")
sys.dont_write_bytecode = True

from skodacad.session import ModelSession  # noqa: E402
from skodacad.worker import BackgroundRebuilder  # noqa: E402


def sequence(s, wait, edits, name="t", start=10):
    ids, names = [], {}
    for step in range(edits):
        s.set_parameter(name, str(start + step))
        if wait:
            assert s.wait(60)
        ids.append(names.setdefault(id(s.result.part), len(names)))
    return ids


if __name__ == "__main__":
    plate = SCRATCH / "session-K4-modely" / "deska-10.json"
    s = ModelSession()
    s.open(plate)
    print("synchronně, deska, 40 úprav t:", sequence(s, False, 40))
    s = ModelSession()
    s.open_template("examples/priruba.json")
    print("synchronně, příruba, 30 úprav t:", sequence(s, False, 30, start=18))
    s = ModelSession()
    s.open_template("examples/krabicka.json")
    print("synchronně, krabička, 30 úprav H:", sequence(s, False, 30, name="H", start=30))
    runner = BackgroundRebuilder()
    try:
        s = ModelSession(runner)
        s.open(plate)
        assert s.wait(120)
        print("s pomocným procesem, deska, 40 úprav t:", sequence(s, True, 40))
        s.open_template("examples/priruba.json")
        assert s.wait(120)
        print("s pomocným procesem, příruba, 30 úprav t:", sequence(s, True, 30, start=18))
    finally:
        runner.close()
