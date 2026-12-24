"""Pokus jadro-K4: popis prvku (describe) mimo ochranu _run_feature.

Recept se špatným typem pole (positions jako číslo, section jako seznam):
1) přímo Document.from_dict -> rebuild,
2) synchronní ModelSession (replace_document, AI nástroje add_feature / replace_model),
3) příkazová řádka skodacad build (soubor jen ve scratchpadu),
4) kontrola: tentýž recept, když se describe obalí – chyba jen u jednoho prvku,
5) přepočet na pozadí (pomocný proces).
"""
import copy
import io
import json
import os
import sys
import traceback
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ.setdefault("SKODACAD_HOME", str(HERE / "home"))
os.environ.pop("ANTHROPIC_API_KEY", None)
REPO = Path("/home/user/SkodaCAD")

BOX = [
    {"id": "obrys", "type": "sketch", "plane": "XY",
     "elements": [{"shape": "rectangle", "width": 60, "height": 40}]},
    {"id": "kvadr", "type": "extrude", "sketch": "obrys", "distance": 20},
]
BAD = {
    "díra, positions = 5": {"id": "dira", "type": "hole", "kind": "clearance", "size": "M4",
                            "plane": "top", "positions": 5, "through_all": True},
    "normalizovaný díl, positions = 5": {"id": "sroub", "type": "standard",
                                         "kind": "socket_screw", "size": "M6", "length": 20,
                                         "plane": "top", "positions": 5},
    "tažení, section = seznam": {"id": "tyc", "type": "sweep", "profile": "steel",
                                 "section": ["IPE 100"], "path": [[0, 0, 0], [0, 0, 100]],
                                 "operation": "add"},
}
GOOD_HOLE = {"id": "dira", "type": "hole", "kind": "clearance", "size": "M4", "plane": "top",
             "positions": [[0, 0]], "through_all": True}


def model(feature):
    return {"format": "skodacad", "version": 38, "name": "K4", "parameters": {},
            "features": [*copy.deepcopy(BOX), copy.deepcopy(feature)]}


def last_frame(exc):
    frame = traceback.extract_tb(exc.__traceback__)[-1]
    return f"{Path(frame.filename).name}:{frame.lineno} ({frame.name})"


def in_rebuild(exc):
    return [f"{Path(f.filename).name}:{f.lineno} ({f.name})"
            for f in traceback.extract_tb(exc.__traceback__)
            if "skodacad" in f.filename]


def part_1():
    from skodacad.document import Document
    from skodacad.rebuild import rebuild

    print("=== 1) Document.from_dict -> rebuild ===")
    result = rebuild(Document.from_dict(model(GOOD_HOLE)))
    print("kontrola (positions = [[0, 0]]):", [(s.id, s.status) for s in result.statuses])
    for label, feature in BAD.items():
        try:
            document = Document.from_dict(model(feature))
        except Exception as exc:  # noqa: BLE001
            print(f"{label}: from_dict odmítl – {type(exc).__name__}: {exc}")
            continue
        try:
            result = rebuild(document)
        except Exception as exc:  # noqa: BLE001
            print(f"{label}: from_dict přijal, rebuild VYHODIL {type(exc).__name__}: {exc}")
            print("     zásobník:", " <- ".join(reversed(in_rebuild(exc))))
        else:
            print(f"{label}: rebuild vrátil výsledek:",
                  [(s.id, s.status, s.message[:70]) for s in result.statuses])


def part_2():
    from skodacad.assistant import ModelTools
    from skodacad.session import ModelSession

    print()
    print("=== 2) synchronní ModelSession ===")
    session = ModelSession()
    session.new_document("K4")
    session.replace_document(model(GOOD_HOLE))
    good = session.document
    print("PŘED: ok:", session.result.ok, "| objem:", round(session.result.part.volume, 2),
          "| prvky:", [f["id"] for f in good.features], "| kroků Zpět:", len(session._undo))
    bad = model(BAD["díra, positions = 5"])
    try:
        session.replace_document(bad)
    except Exception as exc:  # noqa: BLE001
        print("replace_document VYHODIL", f"{type(exc).__name__}: {exc}", "|", last_frame(exc))
    else:
        print("replace_document prošel:", [(s.id, s.status) for s in session.result.statuses])
    print("PO:   dokument přijat (positions v modelu):",
          session.document.features[-1].get("positions"),
          "| dokument == původní:", session.document == good,
          "| kroků Zpět:", len(session._undo), "| dirty:", session.dirty)
    print("PO:   result patří dokumentu:", session._computed == session.document,
          "| stavy ve výsledku:", [(s.id, s.status) for s in session.result.statuses])
    print("PO:   model_problem:", session.model_problem)
    try:
        session.rebuild()
    except Exception as exc:  # noqa: BLE001
        print("další session.rebuild() VYHODIL", f"{type(exc).__name__}: {exc}")
    session.undo()
    print("PO ZPĚT: ok:", session.result.ok, "| dokument == původní:", session.document == good)

    print("--- AI nástroje (ModelTools.run, bez sítě) ---")
    tools = ModelTools(session)
    hole = {k: v for k, v in BAD["díra, positions = 5"].items() if k != "id"}
    hole["positions"] = 5
    for name, data in (
            ("update_feature", {"id": "dira", "changes": {"positions": 5}}),
            ("replace_model", {"model": {"name": "K4", "features": bad["features"]}}),
            ("add_feature", {"feature": {**hole, "id": "dira2"}})):
        before = copy.deepcopy(session.document)
        try:
            output = tools.run(name, data)
        except Exception as exc:  # noqa: BLE001
            print(f"{name}: VYHODIL {type(exc).__name__}: {exc} (nástroj nevrátil odpověď "
                  "pro Claude) | dokument změněn:", session.document != before)
            session.undo()
        else:
            print(f"{name}: is_error={output.is_error} |", str(output.content)[:160])
            if session.document != before:
                session.undo()
    print("po pokusech: ok:", session.result.ok, "| dokument == původní:",
          session.document == good)


def part_3():
    from skodacad import cli

    print()
    print("=== 3) příkazová řádka: skodacad build ===")
    path = HERE / "jadro-K4-dira.json"
    path.write_text(json.dumps(model(BAD["díra, positions = 5"]), ensure_ascii=False, indent=1),
                    encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["build", str(path), "-o", str(HERE / "out-K4"), "--format", "svg"])
    except Exception as exc:  # noqa: BLE001
        print("cli.main VYHODIL", f"{type(exc).__name__}: {exc}", "|", last_frame(exc))
    else:
        print("cli.main vrátil kód", code)
    print("stdout:", repr(out.getvalue()[:300]))
    print("stderr:", repr(err.getvalue()[:300]))
    print("vznikla složka exportů:", (HERE / "out-K4").exists())

    from skodacad.session import ModelSession

    print("--- otevření téhož souboru v ModelSession (bez pomocného procesu) ---")
    session = ModelSession()
    try:
        session.open(path)
    except Exception as exc:  # noqa: BLE001
        print("session.open VYHODIL", f"{type(exc).__name__}: {exc}", "|", last_frame(exc))
    else:
        print("session.open prošel:", [(s.id, s.status) for s in session.result.statuses])
    print("po otevření: dokument nastaven:", session.document is not None,
          "| result:", session.result, "| cesta:", session.path.name if session.path else None)
    print("model_problem:", session.model_problem)


def part_4():
    import importlib

    from skodacad.document import Document

    # balík skodacad vystavuje funkci rebuild pod stejným jménem jako modul
    importlib.import_module("skodacad.rebuild")
    rebuild_module = sys.modules["skodacad.rebuild"]

    print()
    print("=== 4) kontrola: describe obalený jen v paměti tohoto pokusu ===")
    original = rebuild_module.describe

    def safe(feature, params=None):
        try:
            return original(feature, params)
        except Exception as exc:  # noqa: BLE001
            return f"(popis selhal: {type(exc).__name__})"

    rebuild_module.describe = safe
    try:
        for label, feature in BAD.items():
            result = rebuild_module.rebuild(Document.from_dict(model(feature)))
            print(f"{label}:", [(s.id, s.status) for s in result.statuses])
            print("     chyba prvku:", result.first_error.message[:200]
                  if result.first_error else None)
    finally:
        rebuild_module.describe = original


def part_5():
    import time

    from skodacad.session import ModelSession
    from skodacad.worker import BackgroundRebuilder

    print()
    print("=== 5) přepočet na pozadí (pomocný proces, jako v okně) ===")
    runner = BackgroundRebuilder()
    try:
        session = ModelSession(runner)
        session.new_document("K4")
        session.wait(60)
        session.replace_document(model(GOOD_HOLE))
        session.wait(60)
        print("PŘED: ok:", session.result.ok, "| failure:", repr(session.failure))
        started = time.monotonic()
        try:
            session.replace_document(model(BAD["díra, positions = 5"]))
            finished = session.wait(60)
        except Exception as exc:  # noqa: BLE001
            print("replace_document/wait VYHODIL", f"{type(exc).__name__}: {exc}")
        else:
            print("dokončeno:", finished, f"za {time.monotonic() - started:.1f} s",
                  "| failure:", repr(session.failure))
            print("stavy ve výsledku (patří předchozímu modelu?):",
                  [(s.id, s.status) for s in session.result.statuses] if session.result else None,
                  "| result patří dokumentu:", session._computed == session.document)
            print("model_problem:", session.model_problem)
    finally:
        runner.close()


def part_6():
    from skodacad.assistant import (AssistantSettings, ModelTools, build_report, new_assistant,
                                    offline_client)
    from skodacad.session import ModelSession

    print()
    print("=== 6) celý rozhovor s AI (offline_client, žádná síť) ===")
    session = ModelSession()
    session.new_document("K4")
    session.replace_document(model(GOOD_HOLE))
    good = session.document
    hole = {**BAD["díra, positions = 5"], "id": "dira2"}
    tools = ModelTools(session)
    assistant = new_assistant(AssistantSettings(), tools, None, client=offline_client([
        ([{"type": "text", "text": "Přidám díru."},
          {"type": "tool_use", "id": "toolu_1", "name": "add_feature",
           "input": {"feature": hole}}], "tool_use"),
        ([{"type": "text", "text": "Hotovo."}], "end_turn"),
    ], []))
    session.begin_group()
    try:
        answer = assistant.ask("přidej díru M4", session.document.to_dict(),
                               build_report(session), tools.run, None,
                               lambda: session.document.to_dict())
    except Exception as exc:  # noqa: BLE001
        print("assistant.ask VYHODIL", f"{type(exc).__name__}: {exc}", "|", last_frame(exc))
    else:
        print("assistant.ask vrátil:", answer)
    finally:
        session.end_group()
    last = assistant.messages[-1]
    kinds = [getattr(b, "type", None) or b.get("type") for b in last["content"]] \
        if isinstance(last["content"], list) else last["content"]
    print("poslední zpráva historie: role", last["role"], "| bloky:", kinds,
          "| následuje tool_result:", last["role"] == "user")
    print("model po pokusu: prvky", [f["id"] for f in session.document.features],
          "| positions nové díry:", session.document.features[-1].get("positions"),
          "| dokument == původní:", session.document == good)


if __name__ == "__main__":
    sys.path.insert(0, str(REPO / "src"))
    part_1()
    part_2()
    part_3()
    part_4()
    part_5()
    part_6()
