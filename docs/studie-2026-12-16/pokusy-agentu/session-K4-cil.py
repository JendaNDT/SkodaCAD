"""Pokus session-K4 (náhled objemového cíle NDT): klíč (id(dílu), cíl, rovina).

Sezení s pomocným procesem (jako okno), jen veřejné metody. Deska z examples/ndt/deska.json
(čte se jako šablona), studie s1 dostane hranol 10 x 300 x 10 mm stojící na z = 0, který
z desky vyčnívá: účinný objem náhledu = 10 * 10 * tloušťka desky.
Postup: náhled cíle ve stavu S0 -> dvě úpravy tloušťky bez dotazu na náhled -> náhled znovu.
"""
import os
import sys
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(SCRATCH / "home")
sys.dont_write_bytecode = True

from skodacad.ndt.welds import resolve_target  # noqa: E402
from skodacad.session import ModelSession  # noqa: E402
from skodacad.worker import BackgroundRebuilder  # noqa: E402

PRISM = {"kind": "volume",
         "frame": {"origin": [0, -5, 0], "axis": [0, 1, 0], "across": [1, 0, 0]},
         "length_mm": 10, "profile_mm": [[0, 0], [10, 0], [10, 300], [0, 300]]}


def edit(s: ModelSession, name: str, value: float) -> int:
    s.set_parameter(name, str(value))
    assert s.wait(60)
    return id(s.result.part)


if __name__ == "__main__":
    runner = BackgroundRebuilder()
    try:
        s = ModelSession(runner)
        s.open_template("examples/ndt/deska.json")
        assert s.wait(120)
        name = sys.argv[1] if len(sys.argv) > 1 else "t"
        print("parametry desky:", s.document.parameters, "| měním:", name)
        s.set_ndt_volume_target("s1", PRISM)
        assert s.wait(60)
        target = s.ndt_study("s1")["target"]
        start = float(s.document.parameters[name])
        for step in range(1, 13):  # běžná práce před pokusem
            edit(s, name, start + step * 0.25)
        stale = 0
        value = start + 4
        for attempt in range(16):
            id0 = edit(s, name, value)
            v0 = s.ndt_target_preview("s1")[0].volume  # náhled cíle ve stavu S0
            id1 = edit(s, name, value + 0.5)  # náhled se neptá (např. není vybraná studie)
            id2 = edit(s, name, value + 1)
            got = s.ndt_target_preview("s1")[0].volume
            fresh = resolve_target(s.result.part, target).shape.volume  # nezávislý přepočet
            wrong = abs(got - fresh) > 1e-3
            stale += wrong
            print(f"  pokus {attempt + 1}: {name} {value:g} -> {value + 0.5:g} -> {value + 1:g}; "
                  f"id dílu S0==S2: {id0 == id2}; náhled cíle má objem {got:.1f}, čerstvě "
                  f"spočítaný {fresh:.1f}, náhled S0 měl {v0:.1f} -> "
                  f"{'ZASTARALÝ NÁHLED' if wrong else 'správně'}")
            value += 2
        print(f"  zastaralý náhled cíle {stale}× z 16")
    finally:
        runner.close()
