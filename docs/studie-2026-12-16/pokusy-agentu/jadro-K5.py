"""Pokus jadro-K5: vynucuje jádro seznam REPEATABLE_FEATURES?

1) pole a zrcadlení nad prvkem step_import (není v REPEATABLE_FEATURES),
2) totéž přes ModelSession a AI nástroj add_feature (bez sítě),
3) text chybové hlášky u prvku bez záznamu operací,
4) jdou opravdu opakovat tažení, přechod, řízený přechod, normalizovaný díl, žebro a sloupek?
"""
import copy
import json
import os
import sys
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ.setdefault("SKODACAD_HOME", str(HERE / "home"))
os.environ.pop("ANTHROPIC_API_KEY", None)
REPO = Path("/home/user/SkodaCAD")
STEP = REPO / "tests" / "fixtures" / "step" / "01-jedno-teleso.step"


def box_text(part):
    box = part.bounding_box()
    return (f"X {box.min.X:.2f}…{box.max.X:.2f}, Y {box.min.Y:.2f}…{box.max.Y:.2f}, "
            f"Z {box.min.Z:.2f}…{box.max.Z:.2f}")


def show(label, result):
    states = [(s.id, s.status) for s in result.statuses]
    print(f"{label}: ok={result.ok} | stavy: {states}")
    for status in result.statuses:
        if status.message:
            print(f"     [{status.id}] {status.status}: {status.message}")
    if result.part is not None:
        print(f"     objem {result.part.volume:.3f} mm³ | těles {len(result.part.solids())} | "
              f"platné {result.part.is_valid} | {box_text(result.part)}")


def part_1():
    from skodacad.document import Document
    from skodacad.features import REPEATABLE_FEATURES
    from skodacad.rebuild import rebuild
    from skodacad.step_source import source_record

    print("=== 1) pole a zrcadlení nad importem STEP (jádro: Document -> rebuild) ===")
    print("REPEATABLE_FEATURES:", REPEATABLE_FEATURES)
    print("step_import v REPEATABLE_FEATURES:", "step_import" in REPEATABLE_FEATURES)
    source = {"id": "step1", "type": "step_import", "name": "Kvádr",
              **source_record(STEP.read_bytes(), "kvadr.step")}
    show("jen import", rebuild(Document(features=[copy.deepcopy(source)])))
    pattern = {"id": "pole", "type": "pattern", "name": "Pole importu", "features": ["step1"],
               "kind": "linear", "direction": "X", "count": 3, "spacing": 100}
    document = Document.from_dict(Document(features=[copy.deepcopy(source), pattern]).to_dict())
    print("verze uloženého modelu:", document.to_dict()["version"])
    show("import + pole 3 ks po 100 mm v X", rebuild(document))
    circular = {"id": "pole", "type": "pattern", "features": ["step1"], "kind": "circular",
                "axis": "Z", "center": [-50, 0, 0], "count": 4}
    show("import + pole dokola 4 ks", rebuild(Document(features=[copy.deepcopy(source),
                                                                 circular])))
    mirror = {"id": "zrcadlo", "type": "mirror", "features": ["step1"], "plane": "YZ",
              "offset": -30}
    show("import + zrcadlení prvku podle YZ −30", rebuild(Document(
        features=[copy.deepcopy(source), mirror])))


def part_2():
    from skodacad.assistant import ModelTools
    from skodacad.session import ModelSession

    print()
    print("=== 2) ModelSession a AI nástroj add_feature ===")
    session = ModelSession()
    session.new_document("Import v poli")
    session.add_step_import(STEP.read_bytes(), "kvadr.step")
    print("před: objem", round(session.result.part.volume, 3))
    output = ModelTools(session).run("add_feature", {"feature": {
        "id": "pole_importu", "type": "pattern", "features": ["step_import1"],
        "kind": "linear", "direction": "Y", "count": 2, "spacing": 80}})
    print("AI add_feature: is_error:", output.is_error, "|", output.content.splitlines()[0])
    print("   " + "\n   ".join(output.content.splitlines()[2:9]))
    show("po AI kroku", session.result)
    session.undo()
    print("po Zpět: prvky", [f["id"] for f in session.document.features])
    # co nabídne schéma / okno jako výchozí zdroj nového pole
    from skodacad.schema import new_feature

    offered = new_feature("pattern", session.document.features, len(session.document.features))
    print("výchozí nové pole z okna (schema.new_feature) – features:", offered.get("features"))
    session.add_feature("pattern")
    show("session.add_feature('pattern') s výchozími hodnotami", session.result)


def part_3():
    from skodacad.document import Document
    from skodacad.rebuild import rebuild

    print()
    print("=== 3) hláška u prvku, který opakovat nejde ===")
    data = json.loads((REPO / "examples" / "krabicka.json").read_text(encoding="utf-8"))
    data["features"].append({"id": "pole", "type": "pattern", "features": ["dno_zaobleni"],
                             "kind": "linear", "direction": "X", "count": 2, "spacing": 10})
    result = rebuild(Document.from_dict(data))
    print("stav pole:", result.statuses[-1].status)
    print("hláška:", result.statuses[-1].message)
    named = result.statuses[-1].message.split("Opakovat jde", 1)[-1]
    for word in ("vysunutí", "rotace", "díry", "pole", "zrcadlení", "tažení", "přechod",
                 "normalizovan", "žebr", "sloupk", "STEP"):
        print(f"   hláška jmenuje „{word}“:", word in named)


def part_4():
    from skodacad.document import Document
    from skodacad.rebuild import rebuild

    print()
    print("=== 4) co dalšího jde opakovat (pole 2 ks; přírůstek objemu) ===")

    def volumes(label, data, feature_id, direction, spacing):
        base = rebuild(Document.from_dict(data))
        with_pattern = copy.deepcopy(data)
        with_pattern["features"].append({
            "id": "pokus_pole", "type": "pattern", "features": [feature_id],
            "kind": "linear", "direction": direction, "count": 2, "spacing": spacing})
        with_pattern["version"] = max(with_pattern.get("version", 1), 5)
        result = rebuild(Document.from_dict(with_pattern))
        status = result.statuses[-1]
        line = (f"{label} [{feature_id}]: pole {status.status}"
                + (f" – {status.message}" if status.message else ""))
        if base.part is not None and result.part is not None:
            line += (f" | objem {base.part.volume:.2f} → {result.part.volume:.2f} "
                     f"(× {result.part.volume / base.part.volume:.4f}) | těles "
                     f"{len(base.part.solids())} → {len(result.part.solids())} | platné "
                     f"{result.part.is_valid}")
        print(line)
        return base, result

    def example(name):
        return json.loads((REPO / "examples" / f"{name}.json").read_text(encoding="utf-8"))

    volumes("tažení (koleno.json)", example("koleno"), "koleno", "Y", 1000)
    volumes("přechod (vysypka.json)", example("vysypka"), "vysypka", "X", 1000)
    volumes("řízený přechod (rizeny_prechod.json)", example("rizeny_prechod"), "rizeny", "X",
            1000)
    import math

    block = {"format": "skodacad", "version": 38, "name": "sloupek", "parameters": {},
             "features": [
                 {"id": "obrys", "type": "sketch", "plane": "XY",
                  "elements": [{"shape": "rectangle", "width": 60, "height": 30}]},
                 {"id": "blok", "type": "extrude", "sketch": "obrys", "distance": 10},
                 {"id": "sloupek", "type": "boss", "plane": "XY", "offset": 25,
                  "positions": [[-20, 0]], "diameter": 8, "direction": "reverse"}]}
    base, result = volumes("sloupek (blok 60 × 30 × 10 + sloupek Ø8 × 15)", block, "sloupek",
                           "X", 20)
    print(f"   přírůstek polem {result.part.volume - base.part.volume:.3f} mm³, vzorec "
          f"π·4²·15 = {math.pi * 16 * 15:.3f} mm³")
    rib = example("zebro_krabicka")
    without = copy.deepcopy(rib)
    without["features"] = [f for f in rib["features"] if f["id"] != "zebra"]
    one = rebuild(Document.from_dict(without))
    three = rebuild(Document.from_dict(rib))
    print(f"žebro (zebro_krabicka.json, pole „zebra“ 3 ks je už v ukázce): pole "
          f"{three.statuses[-1].status} | objem {one.part.volume:.2f} → {three.part.volume:.2f} "
          f"(přírůstek {three.part.volume - one.part.volume:.2f})")
    box = {"format": "skodacad", "version": 38, "name": "šroub", "parameters": {}, "features": [
        {"id": "obrys", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "rectangle", "width": 80, "height": 40}]},
        {"id": "kvadr", "type": "extrude", "sketch": "obrys", "distance": 30}]}
    only_box = rebuild(Document.from_dict(box))
    screw = copy.deepcopy(box)
    screw["features"].append({"id": "sroub", "type": "standard", "kind": "socket_screw",
                              "size": "M6", "length": 20, "plane": "top",
                              "positions": [[-20, 0]]})
    base, result = volumes("normalizovaný díl (kvádr + imbus M6 × 20)", screw, "sroub", "X", 40)
    head = base.part.volume - only_box.part.volume
    print(f"   hlava jednoho šroubu nad kvádrem {head:.2f} mm³, přírůstek polem "
          f"{result.part.volume - base.part.volume:.2f} mm³")


if __name__ == "__main__":
    sys.path.insert(0, str(REPO / "src"))
    part_1()
    part_2()
    part_3()
    part_4()
