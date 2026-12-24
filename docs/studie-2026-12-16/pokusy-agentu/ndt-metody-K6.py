"""Pokus ndt-metody-K6: vynucuje načtení čísla verzí 19–22 (pt / mt / rt / ndt.design)?

1) Malý model s jedním z klíčů pt, mt, rt, ndt.design a číslem verze 1 až 23 ->
   Document.from_dict přijme, nebo odmítne? Pro srovnání klíče, které verzi hlídají
   (step_import < 24, drawing < 25).
2) Dodané ukázky examples/ndt (jen čtení): číslo verze v souboru proti nejnižší verzi,
   kterou podle komentáře v document.py jejich klíče vyžadují; jdou načíst?
3) Uložení (do scratchpadu): jaké číslo verze zapíše dnešní aplikace.
"""

from __future__ import annotations

import copy
import glob
import json
import os
import sys

HOME = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
OUT = "/tmp/claude-0/s/881969570313/scratchpad/pokusy"
os.environ.setdefault("SKODACAD_HOME", HOME)

TOP = {"kind": "faces", "faces": [
    {"face": {"at": [0, 0, 10], "normal": [0, 0, 1], "type": "plane"}}]}
BASE = {
    "format": "skodacad", "name": "K6 kvádr", "units": "mm", "material": "ocel",
    "parameters": {"A": 60, "B": 40, "H": 10},
    "features": [
        {"id": "obrys", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "rectangle", "width": "A", "height": "B"}]},
        {"id": "blok", "type": "extrude", "sketch": "obrys", "distance": "H"},
    ],
}
KEYS = {  # klíč: (verze podle document.py, sekce ndt)
    "pt": (19, {"studies": [{"id": "s1", "name": "PT", "method": "PT", "target": TOP,
                             "pt": {"tool_mm": 10}}]}),
    "mt": (20, {"studies": [{"id": "s1", "name": "MT", "method": "MT", "target": TOP,
                             "mt": {"spacing_mm": 100}}]}),
    "rt": (21, {"studies": [{"id": "s1", "name": "RT", "method": "RT", "target": TOP,
                             "rt": {"class": "B", "projections": [
                                 {"name": "P1", "aim": [0, 0, 10], "direction": [0, 0, 1]}]}}]}),
    "ndt.design": (22, {"studies": [{"id": "s1", "name": "PT", "method": "PT", "target": TOP}],
                        "design": {"study": "s1",
                                   "parameters": [{"name": "A", "values": [70]}]}}),
}
NEEDS = (("design", 22), ("rt", 21), ("mt", 20), ("pt", 19), ("plan", 18), ("zones", 18),
         ("material", 17))


def accepted(data: dict) -> str:
    from skodacad.document import Document, DocumentError

    try:
        Document.from_dict(data)
        return "přijato"
    except DocumentError as exc:
        return f"ODMÍTNUTO ({exc})"


def required(data: dict) -> tuple[int, str]:
    """Nejnižší verze, kterou podle komentáře v document.py žádají klíče sekce ndt."""
    ndt = data.get("ndt") or {}
    best, why = 13 if ndt else 1, "ndt" if ndt else ""
    if "design" in ndt:
        best, why = 22, "ndt.design"
    for study in ndt.get("studies", []):
        for key, version in NEEDS:
            if key in study and version > best:
                best, why = version, f"{study['id']}.{key}"
        if (study.get("target") or {}).get("kind") in ("volume", "weld") and best < 16:
            best, why = 16, f"{study['id']}.target"
        if "device" in study and best < 14:
            best, why = 14, f"{study['id']}.device"
    return best, why


def main() -> int:
    from skodacad.document import SUPPORTED_VERSIONS, VERSION, Document

    print(f"VERSION = {VERSION}, podporované {SUPPORTED_VERSIONS[0]}–{SUPPORTED_VERSIONS[-1]}")
    print("\n== 1) klíč × číslo verze souboru (1 až 23)")
    for key, (since, ndt) in KEYS.items():
        outcomes = {}
        for version in range(1, 24):
            data = {**copy.deepcopy(BASE), "version": version, "ndt": copy.deepcopy(ndt)}
            outcomes[version] = accepted(data)
        ok = [v for v, text in outcomes.items() if text == "přijato"]
        bad = [v for v, text in outcomes.items() if text != "přijato"]
        print(f"klíč {key} (formát {since}): přijato u verzí {ok[0]}–{ok[-1]} "
              f"({len(ok)} z 23), odmítnuto u: {bad if bad else 'žádné'}")
        low = [v for v in ok if v < since]
        print(f"    z toho verze nižší než {since}: {len(low)} (např. verze 1: {outcomes[1]})")
    print("kontrola, že se klíč opravdu načetl a zkontroloval (verze 1):")
    for key, (since, ndt) in KEYS.items():
        data = {**copy.deepcopy(BASE), "version": 1, "ndt": copy.deepcopy(ndt)}
        loaded = Document.from_dict(data).to_dict()["ndt"]
        if key == "ndt.design":
            kept = loaded.get("design") == ndt["design"]
        else:
            kept = loaded["studies"][0].get(key) == ndt["studies"][0][key]
        print(f"    {key}: hodnota po načtení zachována beze změny: {kept}")
    wrong = {**copy.deepcopy(BASE), "version": 1, "ndt": copy.deepcopy(KEYS["pt"][1])}
    wrong["ndt"]["studies"][0]["pt"] = {"tool_mm": -5}
    print("    pt s nesmyslnou hodnotou (tool_mm = -5), verze 1:", accepted(wrong)[:150])
    wrong = {**copy.deepcopy(BASE), "version": 1, "ndt": copy.deepcopy(KEYS["rt"][1])}
    wrong["ndt"]["studies"][0]["method"] = "PT"
    print("    klíč rt u PT studie, verze 1:", accepted(wrong)[:150])
    print("srovnání – klíče, které číslo verze hlídají:")
    step = {**copy.deepcopy(BASE), "version": 23}
    step["features"] = [{"id": "imp", "type": "step_import"}]
    print("    step_import ve verzi 23:", accepted(step))
    drawing = {**copy.deepcopy(BASE), "version": 24, "drawing": {}}
    print("    drawing ve verzi 24:", accepted(drawing))

    print("\n== 2) dodané ukázky examples/ndt (jen čtení)")
    mismatched = 0
    for path in sorted(glob.glob("examples/ndt/**/*.json", recursive=True)):
        with open(path, encoding="utf-8") as stream:
            data = json.load(stream)
        need, why = required(data)
        mark = "" if data["version"] >= need else "  <-- číslo neodpovídá"
        mismatched += bool(mark)
        print(f"{path}: verze v souboru {data['version']}, klíče žádají {need} ({why}); "
              f"načtení: {accepted(data)}{mark}")
    print("ukázek s nižším číslem, než žádají jejich klíče:", mismatched)

    print("\n== 3) co zapíše uložení (do scratchpadu, ukázka se nemění)")
    source = "examples/ndt/otvor.json"
    before = open(source, "rb").read()
    document = Document.load(source)
    target = f"{OUT}/ndt-metody-K6-otvor-ulozeny.json"
    document.save(target)
    with open(target, encoding="utf-8") as stream:
        saved = json.load(stream)
    print(f"{source}: verze v souboru {json.loads(before)['version']} -> po uložení "
          f"{saved['version']}; klíč rt zůstal: {'rt' in saved['ndt']['studies'][1]}")
    for key, (since, ndt) in KEYS.items():
        data = {**copy.deepcopy(BASE), "version": 1, "ndt": copy.deepcopy(ndt)}
        print(f"model verze 1 s klíčem {key}: to_dict() zapíše verzi "
              f"{Document.from_dict(data).to_dict()['version']}")
    plain = {**copy.deepcopy(BASE), "version": 1}
    print("model verze 1 bez NDT: to_dict() zapíše verzi",
          Document.from_dict(plain).to_dict()["version"])
    print("ukázka beze změny:", open(source, "rb").read() == before)
    return 0


if __name__ == "__main__":
    sys.exit(main())
