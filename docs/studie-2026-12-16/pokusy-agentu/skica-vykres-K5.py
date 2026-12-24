"""Pokus skica-vykres-K5: neošetřené výjimky ve skicáři mimo EditError / SolveError.

Část 1 (jádro): čára smrsklá do bodu vazbami vodorovně + svisle (skutečným řešičem),
pak kóta vzdálenosti bodu od té čáry přes profile_edit.constraints_for.
Část 2 (jádro): odkaz vazby / čáry zapsaný jako seznam (ručně upravený soubor) –
ModelSession.solve_profile a přepočet dílu.
Část 3 (okno skicáře offscreen): stejné kroky tlačítky skicáře; neočekávané chyby jdou
přes skutečný handler aplikace, QMessageBox a QInputDialog jsou nahrazené záznamem.

Nic se nečte ani nepíše do repozitáře.
"""

import copy
import os
import sys
import traceback
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"

PROFILE = {
    "shape": "profile",
    "points": {"A": [0, 0], "B": [40, 0], "C": [40, 30], "D": [0, 30],
               "P": [10, 10], "Q": [20, 13]},
    "segments": {
        "s1": {"type": "line", "start": "A", "end": "B"},
        "s2": {"type": "line", "start": "B", "end": "C"},
        "s3": {"type": "line", "start": "C", "end": "D"},
        "s4": {"type": "line", "start": "D", "end": "A"},
        "h": {"type": "line", "start": "P", "end": "Q", "construction": True},
    },
    "constraints": [{"type": "coincident", "point": "A", "on": "origin"}],
}


def attempt(label, action):
    try:
        value = action()
        print(f"{label}: prošlo -> {value!r}")
        return value
    except Exception as exc:  # noqa: BLE001 – pokus zapisuje, co opravdu vyletělo
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        print(f"{label}: VÝJIMKA {type(exc).__name__}: {exc}  "
              f"[{Path(frame.filename).name}:{frame.lineno} {frame.name}]")
        return exc


def part_1() -> None:
    from skodacad import profile_edit as edit
    from skodacad.session import ModelSession

    print("=== Část 1: kóta bodu od čáry smrsklé do bodu (jádro) ===")
    session = ModelSession()
    profile = copy.deepcopy(PROFILE)
    attempt("1a kontrola – kóta A–h před smrsknutím",
            lambda: edit.constraints_for(profile, "dimension", ["A", "h"]))
    profile["constraints"] += [{"type": "horizontal", "segment": "h"},
                               {"type": "vertical", "segment": "h"}]
    solution = session.solve_profile(profile)
    print(f"1b řešič po vazbách vodorovně + svisle na čáře h: ok={solution.ok}, "
          f"zbývá určit {solution.dof}, zpráva={solution.message!r}")
    for name, (x, y) in solution.points.items():  # stejně jako SketcherDialog._resolve
        profile["points"][name] = [round(x, 6) + 0.0, round(y, 6) + 0.0]
    print(f"   body čáry h: P={profile['points']['P']}  Q={profile['points']['Q']}")
    attempt("1c kóta A–h po smrsknutí (constraints_for)",
            lambda: edit.constraints_for(profile, "dimension", ["A", "h"]))
    attempt("1d kóta h–A (obrácené pořadí výběru)",
            lambda: edit.constraints_for(profile, "dimension", ["h", "A"]))
    attempt("1e kontrola – délka smrsklé čáry h",
            lambda: edit.constraints_for(profile, "dimension", ["h"]))


def part_2() -> None:
    from skodacad.document import Document
    from skodacad.rebuild import rebuild
    from skodacad.session import ModelSession

    print("=== Část 2: odkaz zapsaný jako seznam (ručně upravený soubor) ===")
    session = ModelSession()
    base = copy.deepcopy(PROFILE)
    del base["segments"]["h"], base["points"]["P"], base["points"]["Q"]
    base["constraints"].append({"type": "horizontal", "segment": "s1"})
    good = attempt("2a kontrola – správný obrys přes solve_profile",
                   lambda: session.solve_profile(base))
    if not isinstance(good, Exception):
        print(f"   ok={good.ok}, zpráva={good.message!r}")

    variants = {}
    variant = copy.deepcopy(base)
    variant["constraints"][1]["segment"] = ["s1"]
    variants["2b vazba vodorovně: \"segment\": [\"s1\"]"] = variant
    variant = copy.deepcopy(base)
    variant["segments"]["s1"]["start"] = ["A"]
    variants["2c čára s1: \"start\": [\"A\"]"] = variant
    variant = copy.deepcopy(base)
    variant["constraints"][0] = {"type": "coincident", "point": {"bod": "A"}, "on": "origin"}
    variants["2d vazba bod na bodě: \"point\": {\"bod\": \"A\"}"] = variant
    variant = copy.deepcopy(base)
    variant["constraints"][1] = {"type": "horizontal", "points": [["A"], "B"]}
    variants["2e vazba vodorovně: \"points\": [[\"A\"], \"B\"]"] = variant
    variant = copy.deepcopy(base)
    variant["constraints"][1]["segment"] = "neni"
    variants["2f kontrola – odkaz na neexistující čáru (text)"] = variant

    for label, profile in variants.items():
        found = attempt(f"{label} -> solve_profile", lambda p=profile: session.solve_profile(p))
        if not isinstance(found, Exception):
            print(f"   ok={found.ok}, zpráva={found.message!r}")
        data = {"format": "skodacad", "version": 6, "name": "K5", "material": "ocel",
                "parameters": {},
                "features": [{"id": "s", "type": "sketch", "plane": "XY", "elements": [profile]},
                             {"id": "e", "type": "extrude", "sketch": "s", "distance": 5}]}
        try:
            document = Document.from_dict(data)
        except Exception as exc:  # noqa: BLE001
            print(f"   načtení souboru: odmítnuto {type(exc).__name__}: {exc}")
            continue
        result = rebuild(document)
        print(f"   načtení souboru: přijato; přepočet ok={result.ok}; stavy: "
              f"{[(s.id, s.status, s.message) for s in result.statuses]}")


def part_3() -> None:
    from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox

    from skodacad.gui import app as gui_app
    from skodacad.gui.sketcher import SketcherDialog
    from skodacad.session import ModelSession

    print("=== Část 3: okno skicáře (offscreen) ===")
    qt = QApplication.instance() or QApplication([])
    boxes = []
    for name in ("critical", "warning", "information"):
        setattr(QMessageBox, name, staticmethod(
            lambda _p, title, text, *a, _n=name, **k: boxes.append((_n, title, text))
            or QMessageBox.StandardButton.Ok))
    asked = []
    QInputDialog.getText = staticmethod(
        lambda *a, **k: asked.append(k.get("text")) or ("7", True))
    log_path = HERE / "home" / "skodacad-K5.log"
    gui_app._install_error_handler(log_path)

    session = ModelSession()
    dialog = SketcherDialog(copy.deepcopy(PROFILE), session.solve_profile)
    dialog.show()
    qt.processEvents()
    print("3a po otevření:", _plain(dialog.status.text()))

    # kontrola: kóta bodu od čáry, dokud čára má délku
    dialog.select(["A", "h"])
    dialog.dimension_action.trigger()
    qt.processEvents()
    print(f"3b kontrola – Kóta… pro A + h před smrsknutím: dotaz na hodnotu {asked}, "
          f"vazeb {len(dialog.profile['constraints'])}, okna {boxes}")
    dialog.undo()
    qt.processEvents()
    asked.clear()

    for kind in ("horizontal", "vertical"):
        dialog.select(["h"])
        dialog.apply_constraint(kind)
        qt.processEvents()
    print("3c po vazbách vodorovně + svisle na čáře h:", _plain(dialog.status.text()))
    print(f"   body čáry h: P={dialog.profile['points']['P']}  Q={dialog.profile['points']['Q']}")

    before = len(dialog.profile["constraints"])
    dialog.select(["A", "h"])
    dialog.dimension_action.trigger()
    qt.processEvents()
    print(f"3d tlačítko Kóta… pro bod A + smrsklou čáru h: dotaz na hodnotu {asked}; "
          f"vazeb před/po {before}/{len(dialog.profile['constraints'])}")
    print("   zobrazená okna:", boxes)
    print("   stav skicáře:", _plain(dialog.status.text())[:200])
    dialog.close()


def _plain(html: str) -> str:
    import re

    return re.sub(r"<[^>]+>", " ", html).replace("  ", " ").strip()


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "123"
    if "1" in which:
        part_1()
    if "2" in which:
        part_2()
    if "3" in which:
        part_3()


if __name__ == "__main__":
    main()
