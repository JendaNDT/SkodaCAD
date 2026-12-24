"""Pokus prvky-K4: jsou kontroly při načtení souboru jednotné?

1) pojistka verze: prvek v souboru, který hlásí starší verzi, než ve které prvek vznikl
2) kontrola struktury: vadný záznam prvku při načtení vs. až při přepočtu
3) starý soubor (verze 22) s přímými úpravami – načtení, přepočet, uložení
Vše jen v paměti a ve složce pokusů; ukázka z examples/ se jen čte.
"""
from __future__ import annotations

import copy
import json
import os
import warnings
from pathlib import Path

os.environ.setdefault("SKODACAD_HOME", str(Path(__file__).resolve().parent / "home"))

from skodacad.document import Document, DocumentError  # noqa: E402
from skodacad.rebuild import rebuild  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = Path("/home/user/SkodaCAD")
BOX = [
    {"id": "s", "type": "sketch", "plane": "XY",
     "elements": [{"shape": "rectangle", "width": 40, "height": 30}]},
    {"id": "e", "type": "extrude", "sketch": "s", "distance": 20},
]


def doc(version: int, features: list[dict]) -> dict:
    return {"format": "skodacad", "version": version, "name": "pokus", "parameters": {},
            "features": copy.deepcopy(features)}


def load(version: int, features: list[dict]) -> str:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            Document.from_dict(doc(version, features))
        except DocumentError as exc:
            return f"ODMÍTNUTO při načtení: {exc}"
        except Exception as exc:  # noqa: BLE001 – i neočekávaná výjimka je výsledek pokusu
            return f"NEOČEKÁVANÁ VÝJIMKA {type(exc).__name__}: {exc}"
    extra = f" (varování: {[str(w.message) for w in caught]})" if caught else ""
    return "načteno bez chyby" + extra


def load_and_rebuild(version: int, features: list[dict]) -> str:
    try:
        document = Document.from_dict(doc(version, features))
    except DocumentError as exc:
        return f"ODMÍTNUTO při načtení: {exc}"
    result = rebuild(document)
    error = result.first_error
    states = ", ".join(f"{s.id}={s.status}" for s in result.statuses)
    if error is None:
        return f"načteno; přepočet bez chyby ({states})"
    return f"načteno bez chyby; až přepočet: [{states}] chyba prvku „{error.id}“: " \
           f"{error.message[:150]}"


if __name__ == "__main__":
    move = {"id": "m", "type": "move_face", "origin": "e", "distance": -4,
            "face": {"at": [0, 0, 20], "normal": [0, 0, 1], "type": "plane"}}
    diameter = {"id": "d", "type": "face_diameter", "origin": "e", "diameter": 10,
                "face": {"at": [5, 0, 10], "normal": [-1, 0, 0], "type": "cylinder"}}

    print("=== 1) pojistka verze (prvek × hlášená verze souboru o 1 nižší, než kdy prvek vznikl)")
    rows = [
        ("move_face (vznikl ve 23)", 22, [*BOX, move]),
        ("move_face", 1, [*BOX, move]),
        ("face_diameter (23)", 22, [*BOX, diameter]),
        ("face_diameter", 1, [*BOX, diameter]),
        ("step_import (24)", 23, [{"id": "st", "type": "step_import"}]),
        ("variable_fillet (32)", 31, [*BOX, {"id": "v", "type": "variable_fillet"}]),
        ("guided_loft (34)", 33, [{"id": "g", "type": "guided_loft"}]),
        ("draft (35)", 34, [*BOX, {"id": "u", "type": "draft"}]),
        ("rib (36)", 35, [*BOX, {"id": "r", "type": "rib"}]),
        ("boss (36)", 35, [*BOX, {"id": "b", "type": "boss"}]),
        ("split (37)", 36, [*BOX, {"id": "x", "type": "split"}]),
    ]
    for label, version, features in rows:
        print(f"  {label:26s} verze {version:2d}: {load(version, features)}")

    print("\n=== 2) vadný záznam prvku (jen id a type, nic dalšího) v nejnovější verzi 38")
    for kind in ("move_face", "face_diameter", "step_import", "variable_fillet",
                 "guided_loft", "draft", "rib", "boss", "split"):
        base = [] if kind in ("step_import", "guided_loft") else BOX
        print(f"  {kind:16s}: {load_and_rebuild(38, [*base, {'id': 'vadny', 'type': kind}])}")

    print("\n=== 2b) vadné hodnoty (nesmyslné typy polí) ve verzi 38")
    bad = {
        "move_face": {"id": "vadny", "type": "move_face", "face": 5, "origin": 7,
                      "distance": "abc"},
        "face_diameter": {"id": "vadny", "type": "face_diameter", "face": "top",
                          "diameter": -3},
        "step_import": {"id": "vadny", "type": "step_import", "data": 123, "sha256": "x",
                        "size_bytes": "moc", "encoding": "hex"},
        "variable_fillet": {"id": "vadny", "type": "variable_fillet", "edges": 5,
                            "radius_start": "x", "radius_end": [], "direction": "nahoru"},
        "rib": {"id": "vadny", "type": "rib", "points": 5, "thickness": "abc", "side": "up"},
        "split": {"id": "vadny", "type": "split", "keep": "middle"},
        "boss": {"id": "vadny", "type": "boss", "positions": [[0, 0]], "direction": "up"},
    }
    for kind, feature in bad.items():
        base = [] if kind == "step_import" else BOX
        print(f"  {kind:16s}: {load_and_rebuild(38, [*base, feature])}")

    print("\n=== 3) ukázka examples/prime_upravy.json přepsaná v paměti na verzi 22 (a 1)")
    source = json.loads((REPO / "examples/prime_upravy.json").read_text(encoding="utf-8"))
    print(f"  původní soubor hlásí verzi {source['version']}; prvky: "
          f"{[f['type'] for f in source['features']]}")
    reference = rebuild(Document.from_dict(source))
    print(f"  verze 23: přepočet ok={reference.ok}, objem {reference.part.volume:.3f} mm³")
    for old in (22, 1):
        data = dict(copy.deepcopy(source), version=old)
        path = HERE / f"prvky-K4-prime-upravy-v{old}.json"
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                document = Document.load(path)
            except DocumentError as exc:
                print(f"  verze {old}: ODMÍTNUTO: {exc}")
                continue
        result = rebuild(document)
        print(f"  verze {old}: Document.load bez chyby, varování Pythonu: {len(caught)}; "
              f"přepočet ok={result.ok}, objem {result.part.volume:.3f} mm³ "
              f"(shodný s verzí 23: {abs(result.part.volume - reference.part.volume) < 1e-9}); "
              f"stavy {[s.status for s in result.statuses]}; "
              f"uložení by zapsalo verzi {document.to_dict()['version']}")

    print("\n=== 3b) totéž přes ModelSession.open (jako okno / příkazová řádka)")
    from skodacad.session import ModelSession

    session = ModelSession()
    outcome = session.open(HERE / "prvky-K4-prime-upravy-v22.json")
    print(f"  open(verze 22): ok={outcome.ok}, dirty={session.dirty}, "
          f"objem {outcome.part.volume:.3f} mm³")
