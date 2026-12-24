"""Pokus skica-vykres-K6: řez modelem po otevření jiného modelu / novém dílu.

Část A: ModelSession bez pomocného procesu – zapnu řez na dílu A, otevřu díl B (a pak
nový díl) a dívám se, co zůstalo z nastavení řezu a co session ukazuje.
Část B: opakované otevírání – hledám, zda nový díl dostane stejnou adresu (id) jako
uvolněný starý a session pak vrátí řez starého dílu (klíč mezipaměti je (id(dílu), rovina)).

Modely jsou malé kvádry zapsané do scratchpadu; ukázky z examples/ se jen čtou.
"""

import gc
import json
import os
import sys
import time
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
REPO = Path("/home/user/SkodaCAD")


def box_model(name: str, width: float, depth: float, height: float, extra: int = 0) -> Path:
    features = [
        {"id": "s", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "rectangle", "width": width, "height": depth}]},
        {"id": "e", "type": "extrude", "sketch": "s", "distance": height},
    ]
    for index in range(extra):  # další prvky = jiná stavba modelu (jiný počet objektů)
        features.append({"id": f"h{index}", "type": "hole", "kind": "clearance", "size": "M3",
                         "plane": "top", "positions": [[-width / 4 + index * 6, 0]],
                         "through_all": True})
    data = {"format": "skodacad", "version": 9, "name": name, "material": "ocel",
            "parameters": {}, "features": features}
    path = HERE / f"skica-vykres-K6-{name}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def describe(session) -> str:
    settings = session.section_settings
    section = session.section
    part = session.result.part if session.result is not None else None
    full = f"{part.volume:.1f}" if part is not None else "žádné těleso"
    shown = session.display_part
    return (f"nastavení řezu={settings}; řez spočítán={section is not None}; "
            f"chyba řezu={session.section_error!r}; objem celého dílu={full}; "
            f"objem zobrazeného dílu="
            f"{'-' if shown is None else format(shown.volume, '.1f')}")


def part_a() -> None:
    from skodacad.session import ModelSession

    print("=== Část A: rovina řezu po otevření jiného modelu ===")
    plate = box_model("A-deska", 80, 50, 10)
    session = ModelSession()
    session.open(plate)
    session.set_section_axis("X", 30.0)
    print("A1 deska 80x50x10, řez kolmo na X v x=30:", describe(session))

    session.open(REPO / "examples" / "cep.json")
    print("A2 po otevření examples/cep.json (jen čtení):", describe(session))
    box = session.result.part.bounding_box()
    print(f"   obálka čepu X {box.min.X:.1f}..{box.max.X:.1f}")

    small = box_model("A-kostka", 20, 20, 20)
    session.open(small)
    print("A3 po otevření kostky 20x20x20 (rovina x=30 leží mimo díl):", describe(session))

    session.open(plate)
    session.set_section_axis("X", 30.0)
    session.new_document("Nový díl")
    print("A4 po Nový díl:", describe(session))
    session.add_feature("sketch", values={"plane": "XY", "elements": [
        {"shape": "rectangle", "width": 100, "height": 40}]})
    sketch_id = session.document.features[-1]["id"]
    session.add_feature("extrude", values={"sketch": sketch_id, "distance": 10})
    print("A5 nový díl 100x40x10 hned po prvním vysunutí:", describe(session))
    print(f"   stavy: {[(s.id, s.status) for s in session.result.statuses]}")


def part_b(trials: int) -> None:
    from skodacad.section import cut as cut_section
    from skodacad.session import ModelSession

    print("=== Část B: stejná adresa (id) nového dílu a řez starého dílu ===")
    scenarios = {
        "stejná stavba, jiné rozměry (80x50x10 -> 30x30x30)":
            (box_model("B1-a", 80, 50, 10), box_model("B1-b", 30, 30, 30)),
        "jiná stavba (deska -> deska se 3 dírami)":
            (box_model("B2-a", 80, 50, 10), box_model("B2-b", 40, 30, 20, extra=3)),
        "deska se 3 dírami -> deska":
            (box_model("B3-a", 40, 30, 20, extra=3), box_model("B3-b", 80, 50, 10)),
    }
    for collect in (False, True):
        for label, (first, second) in scenarios.items():
            same_id = stale = wrong = 0
            started = time.monotonic()
            example = ""
            for _ in range(trials):
                session = ModelSession()
                session.open(first)
                session.set_section_axis("X", 5.0)
                old_id = id(session.result.part)
                old_volume = session.section.part.volume  # naplní mezipaměť řezu
                if collect:
                    gc.collect()
                session.open(second)  # nastavení řezu zůstává, rovina se nezměnila
                new_part = session.result.part
                got = session.section
                expected = cut_section(new_part, session.section_plane)
                if id(new_part) == old_id:
                    same_id += 1
                if abs(got.part.volume - expected.part.volume) > 1e-6:
                    wrong += 1
                    if abs(got.part.volume - old_volume) < 1e-6:
                        stale += 1
                    if not example:
                        example = (f"session.section objem {got.part.volume:.1f} mm3, správný "
                                   f"řez nového dílu {expected.part.volume:.1f} mm3, řez "
                                   f"starého dílu {old_volume:.1f} mm3")
                del new_part, got, expected, session
            took = time.monotonic() - started
            print(f"{'s gc.collect() před otevřením' if collect else 'bez zásahu do paměti':30s}"
                  f" | {label}: pokusů {trials}, stejné id {same_id}x, špatný řez {wrong}x "
                  f"(z toho řez starého dílu {stale}x), {took:.1f} s")
            if example:
                print("   příklad:", example)


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "ab"
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    if "a" in which:
        part_a()
    if "b" in which:
        part_b(trials)


if __name__ == "__main__":
    main()
