"""Pokus skica-vykres-K4: změna jen výkresu / uloženého měření / nastavení mapy spustí
plný přepočet dílu.

Díl: deska 40 x 40 x 8 s jedním vymodelovaným závitem M5 (přepočet trvá několik sekund),
jedno uložené měření tloušťky. Nic se nečte ani nepíše do repozitáře.

Část A (ModelSession bez pomocného procesu): počítám skutečná volání jádra
``rebuild`` (obal kolem ``skodacad.session.rebuild``), dobu, otisk geometrie
(``model_signature``) a zda vzniklo nové těleso.

Část B (ModelSession se skutečným pomocným procesem ``BackgroundRebuilder``): po změně
jen popisového pole se ptám na kóty výkresu a zkouším přidat kótu – a měřím, jak dlouho
se čeká.
"""

import json
import os
import sys
import time
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")

MODEL = {
    "format": "skodacad", "version": 9, "name": "K4 deska se závitem", "material": "ocel",
    "parameters": {},
    "features": [
        {"id": "s", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "rectangle", "width": 40, "height": 40}]},
        {"id": "e", "type": "extrude", "sketch": "s", "distance": 8},
        {"id": "d", "type": "hole", "kind": "tapped", "size": "M5", "plane": "top",
         "positions": [[0, 0]], "through_all": True, "modeled_thread": True},
    ],
    "measurements": [
        {"id": "m1", "name": "Tloušťka desky", "kind": "thickness",
         "a": {"face": {"at": [15, 15, 8], "normal": [0, 0, 1], "type": "plane"}}},
    ],
}


def part_a(model: Path) -> None:
    import skodacad.session as session_module
    from skodacad.document import DocumentError
    from skodacad.rebuild import model_signature
    from skodacad.session import ModelSession

    calls = []
    original = session_module.rebuild

    def counting(document, *args, **kwargs):
        started = time.monotonic()
        result = original(document, *args, **kwargs)
        calls.append((time.monotonic() - started, kwargs.get("with_map", False)))
        return result

    session_module.rebuild = counting
    try:
        session = ModelSession()
        started = time.monotonic()
        session.open(model)
        print(f"A0 otevření: {time.monotonic() - started:.2f} s, volání rebuild: {len(calls)}, "
              f"ok={session.result.ok}, objem={session.result.part.volume:.2f} mm3, "
              f"mapa zapnutá={session.map_visible}")
        print(f"   uložené měření: {[(m.id, m.text) for m in session.measurements]}")

        def step(label, action):
            before_calls = len(calls)
            before_signature = model_signature(session.document)
            before_result = session.result
            before_part = session.result.part
            before_volume = before_part.volume
            started = time.monotonic()
            try:
                action()
                error = ""
            except DocumentError as exc:
                error = f" CHYBA: {exc}"
            took = time.monotonic() - started
            same_signature = model_signature(session.document) == before_signature
            print(f"{label}: {took:.2f} s | plných přepočtů jádra: {len(calls) - before_calls} | "
                  f"otisk geometrie stejný: {same_signature} | "
                  f"nový výsledek: {session.result is not before_result} | "
                  f"nové těleso: {session.result.part is not before_part} | "
                  f"objem {before_volume:.2f} -> {session.result.part.volume:.2f}{error}")

        step("A1 popisové pole (jen výkres)", lambda: session.set_drawing_title_block(
            "V-001", "A", "Autor", "16. 12. 2026"))
        step("A2 stejné popisové pole znovu (žádná změna)",
             lambda: session.set_drawing_title_block("V-001", "A", "Autor", "16. 12. 2026"))
        step("A3 nová kóta celkového rozměru X",
             lambda: session.add_drawing_dimension("overall", axis="x"))
        step("A4 posun kóty d1 (umístění)",
             lambda: session.set_drawing_dimension_placement("d1", "front", "low", 12))
        step("A5 odchylky kóty d1",
             lambda: session.set_drawing_dimension_tolerance("d1", 0.1, -0.1))
        step("A6 list A3 a měřítko 2:1", lambda: session.set_drawing_sheet("A3", 2))
        step("A7 přejmenování uloženého měření",
             lambda: session.rename_measurement("m1", "Tloušťka u rohu"))
        step("A8 mez mapy tloušťky 4 mm (mapa vypnutá)",
             lambda: session.set_map_setting("limit", "4"))
        step("A9 kontrola – změna geometrie (deska 8 -> 9 mm)",
             lambda: session.update_feature(
                 "e", {"id": "e", "type": "extrude", "sketch": "s", "distance": 9}))
        print(f"   celkem volání jádra rebuild: {len(calls)}; doby: "
              f"{', '.join(f'{t:.2f}' for t, _ in calls)} s")
    finally:
        session_module.rebuild = original


def part_b(model: Path) -> None:
    from skodacad.document import DocumentError
    from skodacad.session import ModelSession
    from skodacad.worker import BackgroundRebuilder

    runner = BackgroundRebuilder()
    try:
        session = ModelSession(runner=runner)
        started = time.monotonic()
        session.open(model)
        while session.computing and time.monotonic() - started < 120:
            session.poll()
            time.sleep(0.02)
        print(f"B0 otevření na pozadí: {time.monotonic() - started:.2f} s, "
              f"computing={session.computing}, ok={session.result.ok}")
        session.add_drawing_dimension("overall", axis="x")
        started = time.monotonic()
        while session.computing and time.monotonic() - started < 120:
            session.poll()
            time.sleep(0.02)
        print(f"B1 přidaná kóta d1 – čekání na přepočet: {time.monotonic() - started:.2f} s; "
              f"kóty: {[(d.id, d.value) for d in session.drawing_dimensions()]}")

        before = session.result
        started = time.monotonic()
        session.set_drawing_title_block("V-001", "A", "Autor", "16. 12. 2026")
        print(f"B2 změna jen popisového pole: volání trvalo {time.monotonic() - started:.3f} s, "
              f"computing={session.computing}, model_problem={session.model_problem!r}")
        for label, action in (
                ("vyhodnocení kót", session.drawing_dimensions),
                ("přidání kóty Y", lambda: session.add_drawing_dimension("overall", axis="y")),
                ("uložení měření", lambda: session.add_measurement([], "thickness"))):
            try:
                print(f"   {label}: prošlo -> {action()!r}")
            except DocumentError as exc:
                print(f"   {label}: ODMÍTNUTO: {exc}")
        while session.computing and time.monotonic() - started < 120:
            session.poll()
            time.sleep(0.02)
        waited = time.monotonic() - started
        print(f"B3 přepočet po změně popisového pole doběhl za {waited:.2f} s; "
              f"nový výsledek: {session.result is not before}; stejný otisk geometrie: "
              f"{session.result.model_signature == before.model_signature}; objem "
              f"{before.part.volume:.2f} -> {session.result.part.volume:.2f}")
        print(f"   teď kóty: {[(d.id, d.value) for d in session.drawing_dimensions()]}")

        started = time.monotonic()
        session.set_drawing_dimension_placement("d1", "front", "low", 15)
        try:
            session.set_drawing_dimension_placement("d1", "front", "low", 16)
            second = "přijato (předchozí přepočet se zrušil a začal nový)"
        except DocumentError as exc:
            second = f"ODMÍTNUTO: {exc}"
        print(f"B4 dva posuny kóty hned po sobě: druhý {second}; computing={session.computing}")
        while session.computing and time.monotonic() - started < 120:
            session.poll()
            time.sleep(0.02)
        print(f"   oba posuny doběhly za {time.monotonic() - started:.2f} s")
    finally:
        runner.close()


def main() -> None:
    model = HERE / "skica-vykres-K4-model.json"
    model.write_text(json.dumps(MODEL, ensure_ascii=False, indent=1), encoding="utf-8")
    which = sys.argv[1] if len(sys.argv) > 1 else "ab"
    if "a" in which:
        part_a(model)
    if "b" in which:
        part_b(model)


if __name__ == "__main__":
    main()
