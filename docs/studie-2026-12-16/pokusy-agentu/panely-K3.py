"""panely-K3: dialogy s čísly jako text – změní nezměněné OK uložené hodnoty?

A) Nastavení PT, Nastavení MT a Zakázané zóny: hodnota s víc než 6 platnými číslicemi
B) Upravit úsek plánu dráhy: OK s předvyplněným textem na dosud neupraveném plánu
C) Zadání konstrukčního návrhu: uložený rozsah from/to/step a rozsah 100:125:10
Všude se dialog jen otevře a potvrdí (žádná hodnota se nepřepisuje).
"""
import copy
import json
import shutil
import sys

import panely_spolecne as ps


def accept_unchanged():
    """Dialogy okna: otevřít a hned OK. Vrací seznam (třída dialogu, přijato?)."""
    from skodacad.gui.main_window import MainWindow

    seen: list = []

    def exec_dialog(self, dialog):
        dialog.accept()
        seen.append((type(dialog).__name__, bool(dialog.result())))
        return dialog.result()

    MainWindow._exec_dialog = exec_dialog
    return seen


def select_study(panel, study_id: str) -> None:
    from skodacad.gui import ndt_panel

    for row in range(panel.studies.count()):
        if panel.studies.item(row).data(ndt_panel._STUDY_ID) == study_id:
            panel.studies.setCurrentRow(row)
            return
    raise LookupError(study_id)


def part_a() -> None:
    from skodacad.gui.mt_dialog import MtDialog
    from skodacad.gui.pt_dialog import PtDialog
    from skodacad.gui.zone_dialog import ZoneDialog
    from skodacad.ndt.mt import MtSettings
    from skodacad.ndt.pt import PtSettings

    print("\n=== A) čísla předvyplněná na 6 platných číslic (PT, MT, zóny) ===", flush=True)
    # samotné dialogy (bez okna): co vrátí nezměněné OK
    pt = PtSettings(tool_mm=5.159375, view_distance_mm=600.0)
    d = PtDialog(None, pt)
    print(f"PtDialog: uloženo tool_mm={pt.tool_mm!r} → pole „{d.edits['tool_mm'].text()}“ → "
          f"settings().tool_mm={d.settings().tool_mm!r}; shodné={d.settings() == pt}")
    mt = MtSettings(spacing_mm=100.0625)
    d = MtDialog(None, mt)
    print(f"MtDialog: uloženo spacing_mm={mt.spacing_mm!r} → pole "
          f"„{d.edits['spacing_mm'].text()}“ → settings().spacing_mm="
          f"{d.settings().spacing_mm!r}; shodné={d.settings() == mt}")
    zone = {"name": "štítek", "min": [12.3456789, -5.0, 40.0], "max": [1234.5678, 5.0, 45.0]}
    d = ZoneDialog(None, [zone])
    print(f"ZoneDialog: uloženo {zone['min']} / {zone['max']} → zones()={d.zones()[0]['min']} / "
          f"{d.zones()[0]['max']}; shodné={d.zones() == [zone]}")
    # kontrola: běžná hodnota (do 6 číslic) se nemění
    plain = PtSettings(tool_mm=12.5)
    print("KONTROLA běžná hodnota 12.5:", PtDialog(None, plain).settings() == plain,
          "| zóna s běžnými čísly:",
          ZoneDialog(None, [{"name": "z", "min": [0.5, 1.25, 2.0],
                             "max": [10.5, 11.0, 12.0]}]).zones()
          == [{"name": "z", "min": [0.5, 1.25, 2.0], "max": [10.5, 11.0, 12.0]}])

    # v okně: uložená hodnota, pak jen otevřít dialog a OK
    folder = ps.profile("panely/K3-A")
    model = folder / "navrh_kapsa.json"
    shutil.copy(ps.EXAMPLES / "ndt" / "navrh_kapsa.json", model)
    window = ps.make_window(folder)
    seen = accept_unchanged()
    assert window.open_model(model)
    session, panel = window.session, window.ndt_panel
    values = session.ndt_pt_settings("s2").to_dict()
    values["tool_mm"] = 5.159375
    session.set_ndt_pt_settings("s2", values)
    values = session.ndt_mt_settings("s3").to_dict()
    values["spacing_mm"] = 100.0625
    session.set_ndt_mt_settings("s3", values)
    session.set_ndt_zones("s1", [zone])
    session.save()
    window._refresh_all()
    for study_id, what, edit, read in (
            ("s2", "Nastavení PT…", panel.edit_pt_settings,
             lambda: session.ndt_pt_settings("s2").tool_mm),
            ("s3", "Nastavení MT…", panel.edit_mt_settings,
             lambda: session.ndt_mt_settings("s3").spacing_mm),
            ("s1", "Zakázané zóny…", panel.edit_zones,
             lambda: [z.to_dict() for z in session.ndt_zones("s1")][0]["max"][0])):
        select_study(panel, study_id)
        steps, before = len(session._undo), read()
        seen.clear()
        edit()
        print(f"OKNO {what} (studie {study_id}), jen OK: dialog={seen}; hodnota {before!r} → "
              f"{read()!r}; nových kroků Zpět={len(session._undo) - steps}; "
              f"neuloženo={session.dirty}", flush=True)
        if session.dirty:
            session.save()
    session.dirty = False
    window.close()


def part_b() -> None:
    from conftest import face_at
    from PySide6.QtWidgets import QInputDialog

    print("\n=== B) Upravit úsek plánu dráhy – OK s předvyplněným textem ===", flush=True)
    folder = ps.profile("panely/K3-B")
    model = folder / "zebro.json"
    shutil.copy(ps.EXAMPLES / "ndt" / "zebro.json", model)
    window = ps.make_window(folder)
    assert window.open_model(model)
    session, panel = window.session, window.ndt_panel
    panel.studies.setCurrentRow(0)
    panel.ut_wizard.open_step(3)
    panel.ut_sections["plan"].set_expanded(True)
    top = face_at(session.result.part, 50, 0, 20)
    window.viewer.click([top], (50, 0, 20))
    panel.angle.setValue(180)
    panel.place_action.trigger()
    panel.plan_step.setValue(20)
    panel.refresh_actions()
    panel.plan_action.trigger()
    plan = session.ndt_plan("s1")
    print(f"plán sestaven: úseků {plan.segment_count}, edited={plan.edited}, stav="
          f"{session.ndt_plan_state('s1')[0]}; panel: „{panel.plan_state.text()[:60]}“")
    session.save()
    # řádek úseku s nejvíc desetinnými místy (ať je vidět i zaokrouhlení na 3 místa)
    def decimals(value: float) -> int:
        text = repr(float(value))
        return len(text.split(".")[1]) if "." in text and "e" not in text else 0

    rows = []
    for row, (p, s) in enumerate(panel._plan_rows):
        segment = plan.passes[p].segments[s]
        rows.append((max(decimals(v) for v in (*segment.start, *segment.end)), row, p, s))
    most, row, p, s = max(rows)
    before = plan.passes[p].segments[s]
    asked: list[str] = []
    QInputDialog.getText = staticmethod(
        lambda *a, **k: (asked.append(k["text"]), (k["text"], True))[1])
    panel.plan_segments.selectRow(row)
    steps = len(session._undo)
    before_json = json.dumps(session.ndt_plan("s1").to_dict(), sort_keys=True)
    print(f"úsek {s + 1} průchodu {p + 1}: uloženo start={before.start} end={before.end} "
          f"(nejvíc desetinných míst: {most})")
    print("  „Upravit úsek“ povoleno:", panel.plan_edit_action.isEnabled())
    panel.plan_edit_action.trigger()
    after_plan = session.ndt_plan("s1")
    after = after_plan.passes[p].segments[s]
    print(f"  dialog předvyplnil: „{asked[0] if asked else None}“ → OK beze změny")
    print(f"  po OK: start={after.start} end={after.end}; souřadnice shodné="
          f"{before.start == after.start and before.end == after.end}")
    print(f"  plán: edited {plan.edited} → {after_plan.edited}; záznam plánu shodný="
          f"{json.dumps(after_plan.to_dict(), sort_keys=True) == before_json}; "
          f"nových kroků Zpět={len(session._undo) - steps}; neuloženo={session.dirty}; "
          f"stav={session.ndt_plan_state('s1')[0]}")
    print(f"  panel: „{panel.plan_state.text()[:110]}“")

    # zaokrouhlení na 3 místa: uživatel zadá konec úseku přesněji, pak dialog jen otevře a OK
    typed = "30,12345; 40; 20 → 30,12345; -40; 20"
    QInputDialog.getText = staticmethod(lambda *a, **k: (typed, True))
    panel.plan_segments.selectRow(row)
    panel.plan_edit_action.trigger()
    stored = session.ndt_plan("s1").passes[p].segments[s]
    print(f"zadáno ručně „{typed}“ → uloženo start={stored.start} end={stored.end}")
    asked.clear()
    QInputDialog.getText = staticmethod(
        lambda *a, **k: (asked.append(k["text"]), (k["text"], True))[1])
    panel.plan_segments.selectRow(row)
    steps = len(session._undo)
    panel.plan_edit_action.trigger()
    again = session.ndt_plan("s1").passes[p].segments[s]
    print(f"  znovu otevřeno, dialog předvyplnil „{asked[0] if asked else None}“ → OK beze změny")
    print(f"  po OK: start={again.start} end={again.end}; souřadnice shodné="
          f"{stored.start == again.start and stored.end == again.end}; nových kroků Zpět="
          f"{len(session._undo) - steps}")
    session.dirty = False
    window.close()


def part_c() -> None:
    from PySide6.QtWidgets import QDialog

    from skodacad.gui.design_panel import DesignDialog
    from skodacad.ndt.design import Design

    print("\n=== C) Zadání konstrukčního návrhu – rozsah from/to/step ===", flush=True)
    folder = ps.profile("panely/K3-C")
    data = json.loads((ps.EXAMPLES / "ndt" / "cilove_objemy" / "tupy_svar_objem.json")
                      .read_text(encoding="utf-8"))
    data = copy.deepcopy(data)
    for study in data["ndt"]["studies"]:
        if study["id"] == "s2":
            study["rt"]["step_mm"] = 6
            study["rt"]["image_step_mm"] = 20
    model = folder / "svar.json"
    model.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    window = ps.make_window(folder)
    seen = accept_unchanged()
    assert window.open_model(model)
    session, panel = window.session, window.design_panel
    stored = {"study": "s2", "parameters": [{"name": "B", "from": 100, "to": 120, "step": 10}],
              "options": {"verify": False, "rejected": False}}
    session.set_ndt_design(stored)
    session.save()
    saved = session.ndt_design_settings().to_dict()
    print("uložené zadání (jádro přijalo rozsah):", saved["parameters"],
          "→ hodnoty", list(session.ndt_design_settings().parameters[0].values))
    outcome = session.compute_ndt_design(progress=lambda *a: None)
    window._refresh_all()
    print(f"výsledky návrhu spočítané: {len(outcome.variants)} variant; v tabulce "
          f"{panel.table.rowCount()} řádků; neuloženo={session.dirty}")
    dialog = DesignDialog(window)
    print(f"dialog předvyplnil pole hodnot: „{dialog.parameters[0][1].text()}“; "
          f"design().to_dict()['parameters']={dialog.design().to_dict()['parameters']}; "
          f"shodné s uloženým={dialog.design().to_dict() == saved}")
    dialog.close()
    steps = len(session._undo)
    seen.clear()
    panel.edit_action.trigger()
    now = session.ndt_design_settings().to_dict()
    print(f"OKNO Zadat návrh…, jen OK: dialog={seen}; uložené parametry teď {now['parameters']}; "
          f"nových kroků Zpět={len(session._undo) - steps}; neuloženo={session.dirty}; "
          f"výsledky návrhu zahozeny={session.ndt_design is None}; řádků tabulky "
          f"{panel.table.rowCount()}")

    # rozsah, který jádro přijme (100, 110, 120), ale dialog ho při OK odmítne
    odd = {"study": "s2", "parameters": [{"name": "B", "from": 100, "to": 125, "step": 10}],
           "options": {"verify": False, "rejected": False}}
    print("jádro: Design.from_dict(100:125:10) → hodnoty",
          list(Design.from_dict(odd).parameters[0].values))
    session.set_ndt_design(odd)
    window._refresh_all()
    steps = len(session._undo)
    seen.clear()
    panel.edit_action.trigger()
    print(f"OKNO Zadat návrh… nad uloženým 100:125:10, jen OK: dialog={seen} "
          f"(False = OK odmítnuto, dialog zůstal otevřený); nových kroků Zpět="
          f"{len(session._undo) - steps}")
    dialog = DesignDialog(window)
    print(f"  pole hodnot: „{dialog.parameters[0][1].text()}“")
    dialog.accept()
    print("  dialog po OK přijat:", dialog.result() == QDialog.DialogCode.Accepted)
    dialog.close()
    session.dirty = False
    window.close()


def main() -> None:
    ps.qt_app()
    errors = ps.record_slot_errors()
    shown = ps.record_messages()
    which = sys.argv[1] if len(sys.argv) > 1 else "abc"
    for letter, part in (("a", part_a), ("b", part_b), ("c", part_c)):
        if letter in which:
            shown.clear()
            part()
            print("hlášky oken:", shown)
    print("\nchyby slotů:", [repr(e) for e in errors])


if __name__ == "__main__":
    main()
