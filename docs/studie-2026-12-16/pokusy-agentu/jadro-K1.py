"""Pokus jadro-K1: AI nástroj replace_model a práce uživatele mimo NDT a výkres.

A) trubka.json (uložená měření, nastavení mapy tloušťky, popis) + materiál hliník;
   AI (přehraná odpověď, žádná síť) pošle replace_model jen s name/parameters/features.
B) díl s importem STEP: AI dostane model bez „data“ a týž model vrátí v replace_model.
"""
import copy
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("SKODACAD_HOME",
                      "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home")
os.environ.pop("ANTHROPIC_API_KEY", None)

REPO = Path("/home/user/SkodaCAD")


def text(value):
    return {"type": "text", "text": value}


def tool(name, data, tool_id="toolu_1"):
    return {"type": "tool_use", "id": tool_id, "name": name, "input": data}


def ask(assistant, tools, session, prompt, events):
    from skodacad.assistant import build_report

    session.begin_group()
    try:
        return assistant.ask(prompt, session.document.to_dict(), build_report(session),
                             tools.run, lambda kind, value: events.append((kind, value)),
                             lambda: session.document.to_dict())
    finally:
        session.end_group()


def part_a():
    from skodacad.assistant import (AssistantSettings, ModelTools, model_json, new_assistant,
                                    offline_client)
    from skodacad.session import ModelSession

    print("=== A) měření, mapa tloušťky, popis, materiál ===")
    session = ModelSession()
    session.open_template(REPO / "examples" / "trubka.json")  # jen čtení, bez cesty k uložení
    session.set_info(material="hlinik")  # uživatel zvolil jiný než výchozí materiál
    session.set_drawing_sheet("A3", 1)  # a založil výkres (ten má AI zachovat)
    before = session.document
    print("PŘED: měření:", [m["id"] for m in before.measurements],
          "| mapa:", before.thickness_map, "| materiál:", before.material,
          "| popis:", len(before.description), "znaků | výkres:", before.drawing)
    print("PŘED: spočítaná měření:", [m.text for m in session.result.measurements])

    seen = json.loads(model_json(session))  # přesně to, co AI o modelu dostane
    print("AI dostane v modelu klíče:", sorted(seen))
    # AI „složí model znovu“: jen název, parametry (delší trubka) a prvky – zbytek neuvede.
    model = {"name": seen["name"], "parameters": {**seen["parameters"], "L": 350},
             "features": seen["features"]}
    requests = []
    tools = ModelTools(session)
    assistant = new_assistant(AssistantSettings(), tools, None, client=offline_client([
        ([text("Prodloužím trubku."), tool("replace_model", {"model": model})], "tool_use"),
        ([text("Hotovo, trubka má 350 mm.")], "end_turn"),
    ], requests))
    events = []
    answer = ask(assistant, tools, session, "prodluž trubku na 350 mm", events)
    after = session.document
    print("odpověď AI:", answer)
    print("události:", [e for e in events if e[0] in ("tool", "result")])
    result = requests[1]["body"]["messages"][-1]["content"][0]
    print("výsledek nástroje pro Claude (1. řádek):", result["content"].splitlines()[0],
          "| is_error:", result.get("is_error", False))
    print("zmínka o měření/mapě ve výsledku nástroje:",
          any(word in result["content"].lower() for word in ("měřen", "mapa", "mapy")))
    print("PO:   měření:", [m["id"] for m in after.measurements],
          "| mapa:", after.thickness_map, "| materiál:", after.material,
          "| popis:", repr(after.description), "| výkres:", after.drawing)
    print("PO:   přepočet ok:", session.result.ok, "| spočítaná měření:",
          session.result.measurements, "| L =", after.parameters["L"])
    lost = {"measurements": before.measurements != after.measurements,
            "thickness_map": before.thickness_map != after.thickness_map,
            "description": before.description != after.description,
            "material": before.material != after.material,
            "drawing": before.drawing != after.drawing}
    print("ZTRACENO:", lost)
    session.undo()
    back = session.document
    print("PO ZPĚT: měření:", [m["id"] for m in back.measurements], "| mapa:",
          back.thickness_map, "| materiál:", back.material, "| popis:",
          len(back.description), "znaků | shodné s původním:", back == before)

    # Kontrola: když AI vrátí celý model, jak ho dostala, nic se neztratí.
    session2 = ModelSession()
    session2.open_template(REPO / "examples" / "trubka.json")
    session2.set_info(material="hlinik")
    whole = json.loads(model_json(session2))
    whole["parameters"]["L"] = 350
    output = ModelTools(session2).run("replace_model", {"model": whole})
    doc2 = session2.document
    print("KONTROLA (AI vrátí celý model): ", output.content.splitlines()[0], "| měření:",
          [m["id"] for m in doc2.measurements], "| mapa:", doc2.thickness_map,
          "| materiál:", doc2.material, "| popis:", len(doc2.description), "znaků")

    # Srovnání: NDT a výkres se zachovají, i když je AI neuvede.
    session3 = ModelSession()
    session3.open_template(REPO / "examples" / "ndt" / "deska.json")
    doc3 = session3.document
    studies_before = len((doc3.ndt or {}).get("studies", []))
    seen3 = json.loads(model_json(session3))
    model3 = {"name": seen3["name"], "parameters": seen3["parameters"],
              "features": seen3["features"]}
    first = seen3["features"][0]
    model3["features"] = [dict(first, name="Přejmenováno AI"), *seen3["features"][1:]]
    output3 = ModelTools(session3).run("replace_model", {"model": model3})
    print("SROVNÁNÍ NDT:", output3.content.splitlines()[0], "| studií před:", studies_before,
          "| po:", len((session3.document.ndt or {}).get("studies", [])),
          "| popis po:", repr(session3.document.description)[:40],
          "| materiál před/po:", doc3.material, "/", session3.document.material)


def part_b():
    from skodacad.assistant import (AssistantSettings, ModelTools, model_json, new_assistant,
                                    offline_client)
    from skodacad.session import ModelSession

    print()
    print("=== B) díl s importem STEP ===")
    step = (REPO / "tests" / "fixtures" / "step" / "01-jedno-teleso.step").read_bytes()
    session = ModelSession()
    session.new_document("Importovaný kvádr")
    session.add_step_import(step, "kvadr.step")
    print("PŘED: ok:", session.result.ok, "| objem:", round(session.result.part.volume, 3),
          "| klíče prvku:", sorted(session.document.features[0]))
    seen = json.loads(model_json(session))
    print("AI dostane prvek s klíči:", sorted(seen["features"][0]),
          "| obsahuje data:", "data" in seen["features"][0])
    # AI vrátí model přesně tak, jak ho viděla, jen s jiným názvem dílu.
    model = copy.deepcopy(seen)
    model["name"] = "Kvádr z importu (přejmenováno AI)"
    requests = []
    tools = ModelTools(session)
    assistant = new_assistant(AssistantSettings(), tools, None, client=offline_client([
        ([text("Přejmenuji díl."), tool("replace_model", {"model": model})], "tool_use"),
        ([text("Hotovo.")], "end_turn"),
    ], requests))
    events = []
    answer = ask(assistant, tools, session, "přejmenuj díl", events)
    print("odpověď AI:", answer)
    print("události:", [e for e in events if e[0] in ("tool", "result")])
    result = requests[1]["body"]["messages"][-1]["content"][0]
    print("výsledek nástroje pro Claude:")
    print("   " + result["content"].replace("\n", "\n   "))
    print("   is_error:", result.get("is_error", False))
    feature = session.document.features[0]
    print("PO:   klíče prvku:", sorted(feature), "| obsahuje data:", "data" in feature)
    print("PO:   přepočet ok:", session.result.ok, "| díl:", session.result.part)
    for status in session.result.statuses:
        print("PO:   stav prvku:", status.id, status.status, "–", status.message)
    print("PO:   model_problem:", session.model_problem)
    session.undo()
    print("PO ZPĚT: ok:", session.result.ok, "| objem:",
          round(session.result.part.volume, 3) if session.result.part else None,
          "| obsahuje data:", "data" in session.document.features[0])


if __name__ == "__main__":
    sys.path.insert(0, str(REPO / "src"))
    part_a()
    part_b()
