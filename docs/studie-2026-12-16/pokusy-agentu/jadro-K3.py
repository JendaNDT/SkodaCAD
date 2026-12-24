"""Pokus jadro-K3: je AI nástroj set_parameters atomický?

1) příruba: AI (přehraná odpověď, žádná síť) pošle {"D": 200, "t": "tloustka_desky * 2"} –
   druhý parametr odkazuje na neexistující název. Co zůstane v modelu a co se dozví Claude?
2) pořadí v objektu u dvojice parametrů, které na sebe odkazují.
3) neplatný název nového parametru až jako druhý.
"""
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


def scenario_1():
    from skodacad.assistant import AssistantSettings, ModelTools, new_assistant, offline_client
    from skodacad.session import ModelSession

    print("=== 1) částečné selhání uprostřed set_parameters (rozhovor přes offline_client) ===")
    session = ModelSession()
    session.open_template(REPO / "examples" / "priruba.json")
    before = dict(session.document.parameters)
    volume_before = session.result.part.volume
    print("PŘED: D =", before["D"], "| t =", before["t"], "| objem =", round(volume_before, 1),
          "| kroků Zpět:", len(session._undo))
    requests = []
    tools = ModelTools(session)
    assistant = new_assistant(AssistantSettings(), tools, None, client=offline_client([
        ([text("Zvětším přírubu."),
          tool("set_parameters", {"values": {"D": 200, "t": "tloustka_desky * 2"}})], "tool_use"),
        ([text("Změna se nepovedla, model zůstal beze změny.")], "end_turn"),
        ([text("Průměr D je 165 mm.")], "end_turn"),
    ], requests))
    events = []
    answer = ask(assistant, tools, session, "zvětši D na 200 a zdvojnásob tloušťku", events)
    after = dict(session.document.parameters)
    print("odpověď AI:", answer)
    print("události:", [e for e in events if e[0] in ("tool", "result")])
    result = requests[1]["body"]["messages"][-1]["content"][0]
    print("výsledek nástroje pro Claude:", repr(result["content"]))
    print("   is_error:", result.get("is_error", False),
          "| obsahuje souhrn přepočtu:", "Přepočet:" in result["content"])
    print("PO:   D =", after["D"], "| t =", after["t"], "| objem =",
          round(session.result.part.volume, 1), "| přepočet ok:", session.result.ok,
          "| dirty:", session.dirty, "| kroků Zpět:", len(session._undo))
    print("ZMĚNĚNÉ PARAMETRY navzdory „model je beze změny“:",
          {k: (before[k], after[k]) for k in before if before[k] != after[k]})
    print("assistant.seen má D =", assistant.seen["parameters"]["D"],
          "| seen == aktuální model:",
          assistant.seen == __import__("skodacad.assistant", fromlist=["_ai_document"])
          ._ai_document(session.document.to_dict()))

    # Další dotaz: pošle se Claudovi změněný model znovu?
    ask(assistant, tools, session, "jaký je teď průměr D?", events)
    last = requests[2]["body"]["messages"][-1]
    print("další dotaz – poslední zpráva uživatele:", repr(last["content"]))
    print("   obsahuje <model>:", "<model>" in str(last["content"]))
    whole = str(requests[2]["body"]["messages"])
    print("   kde všude Claude v historii viděl D: \"D\": 165 →", '"D\\": 165' in whole
          or '"D": 165' in whole, "| \"D\": 200 jako stav modelu →",
          '"D\\": 200' in whole or '"D": 200,' in whole)
    session.undo()
    print("PO ZPĚT: D =", session.document.parameters["D"], "| t =",
          session.document.parameters["t"])


def scenario_2():
    from skodacad.assistant import ModelTools
    from skodacad.session import ModelSession

    print()
    print("=== 2) pořadí v objektu rozhoduje ===")
    for label, values in (("a před b", {"a": "b + 1", "b": 5}),
                          ("b před a", {"b": 5, "a": "b + 1"})):
        session = ModelSession()
        session.new_document()
        output = ModelTools(session).run("set_parameters", {"values": values})
        print(f"nové parametry, {label}: is_error={output.is_error} |",
              output.content.splitlines()[0], "| parametry po:", session.document.parameters)
    for label, values in (("x před y", {"x": "y + 1", "y": 3}),
                          ("y před x", {"y": 3, "x": "y + 1"})):
        session = ModelSession()
        session.new_document()
        session.add_parameter("x", "10")
        session.add_parameter("y", "x + 1")
        output = ModelTools(session).run("set_parameters", {"values": values})
        print(f"prohození závislosti (x=10, y=x+1), {label}: is_error={output.is_error} |",
              output.content.splitlines()[0], "| parametry po:", session.document.parameters)


def scenario_3():
    from skodacad.assistant import ModelTools
    from skodacad.session import ModelSession

    print()
    print("=== 3) neplatný název nového parametru jako druhý ===")
    session = ModelSession()
    session.open_template(REPO / "examples" / "priruba.json")
    output = ModelTools(session).run("set_parameters", {"values": {"D": 180, "2x": 5}})
    print("is_error:", output.is_error, "| changed:", output.changed)
    print("text pro Claude:", repr(output.content))
    print("D po:", session.document.parameters["D"], "(před 165) | parametr 2x v modelu:",
          "2x" in session.document.parameters)


if __name__ == "__main__":
    sys.path.insert(0, str(REPO / "src"))
    scenario_1()
    scenario_2()
    scenario_3()
