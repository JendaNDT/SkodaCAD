"""Pokus session-K4 (skutečný zásah): zastaralý řez kvůli klíči id(dílu) v mezipaměti řezu.

Sezení s pomocným procesem (jako okno). Veřejné metody ModelSession, žádný zásah do stavu:
  E1: řez zapnout -> vypnout -> dvě úpravy parametru t -> řez zapnout znovu (stejná rovina).
  E2: řez zapnutý -> úprava, po které model nemá těleso (t = 0) -> oprava na jinou hodnotu.
Zastaralý zásah = ``session.section`` vrátí pro nový díl řez starého dílu (jiný objem).
Deska 100 x 60 x t, řez kolmo na Y uprostřed: správný objem řezu = 100 * 30 * t.
"""
import os
import sys
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(SCRATCH / "home")
sys.dont_write_bytecode = True

from skodacad.session import ModelSession  # noqa: E402
from skodacad.worker import BackgroundRebuilder  # noqa: E402

PLATE = SCRATCH / "session-K4-modely" / "deska-10.json"  # zapsal session-K4.py


def edit(s: ModelSession, t: float) -> int | None:
    s.set_parameter("t", str(t))
    assert s.wait(60)
    part = s.result.part if s.result is not None else None
    return id(part) if part is not None else None


def e1(s: ModelSession, attempts: int) -> None:
    print("=== E1: řez zapnout -> vypnout -> 2 úpravy t -> řez zapnout ===")
    stale = 0
    t = 30.0
    for attempt in range(attempts):
        id0 = edit(s, t)
        v0 = s.set_section_axis("Y").part.volume  # řez stavu S0 (uprostřed dílu, y = 0)
        s.clear_section()  # vypnutí řezu (v okně klávesa R)
        id1 = edit(s, t + 1)
        id2 = edit(s, t + 2)
        got = s.set_section_axis("Y").part.volume  # opětovné zapnutí řezu
        expected = 100 * 30 * (t + 2)
        wrong = abs(got - expected) > 1
        stale += wrong
        print(f"  pokus {attempt + 1}: t {t:g} -> {t + 1:g} -> {t + 2:g}; id dílu S0==S2: "
              f"{id0 == id2} (S0==S1: {id0 == id1}); objem řezu po zapnutí {got:.0f}, "
              f"správně {expected:.0f}, řez S0 měl {v0:.0f} -> "
              f"{'ZASTARALÝ ŘEZ' if wrong else 'správně'}")
        s.clear_section()
        t += 5
    print(f"  E1: zastaralý řez {stale}× z {attempts}")


def e2(s: ModelSession, attempts: int) -> None:
    print("=== E2: řez zapnutý -> t = 0 (model bez tělesa) -> oprava na jinou hodnotu ===")
    stale = 0
    t = 80.0
    s.set_section_axis("Y", 0.0)
    for attempt in range(attempts):
        id0 = edit(s, t)
        v0 = s.section.part.volume
        id1 = edit(s, 0)  # chybná hodnota: vysunutí o 0 mm
        state = [status.status for status in s.result.statuses]
        middle = s.section  # okno se ptá i teď
        id2 = edit(s, t + 3)
        got = s.section.part.volume
        expected = 100 * 30 * (t + 3)
        wrong = abs(got - expected) > 1
        stale += wrong
        print(f"  pokus {attempt + 1}: t {t:g} -> 0 -> {t + 3:g}; stavy prvků při t=0: {state}, "
              f"těleso: {'žádné' if id1 is None else 'je'}, řez při t=0: "
              f"{'žádný' if middle is None else 'je'}; id dílu S0==S2: {id0 == id2}; "
              f"objem řezu {got:.0f}, správně {expected:.0f}, řez S0 měl {v0:.0f} -> "
              f"{'ZASTARALÝ ŘEZ' if wrong else 'správně'}")
        del middle
        t += 5
    s.clear_section()
    print(f"  E2: zastaralý řez {stale}× z {attempts}")


if __name__ == "__main__":
    runner = BackgroundRebuilder()
    try:
        session = ModelSession(runner)
        session.open(PLATE)
        assert session.wait(120)
        for value in range(11, 23):  # běžná práce před pokusem: 12 úprav
            edit(session, value)
        e1(session, 8)
        e2(session, 8)
    finally:
        runner.close()
