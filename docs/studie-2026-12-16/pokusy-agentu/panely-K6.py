"""panely-K6: akce plánu dráhy „Naplánovat dráhu“ a „Ověřit a spočítat“ – unikne chyba jádra
(DocumentError) jako obecná „Neočekávaná chyba“?

Okno s kopií ukázky ndt/zebro.json (UT studie s1). V každém stavu se vypíše, zda je akce
povolená, pak se akce spustí tak, jak ji spouští tlačítko (QAction.trigger), a nakonec se pro
srovnání zavolá přímo metoda panelu (to uživatel udělat nemůže). Obsluha neošetřených chyb je
skutečná obsluha aplikace (gui/app.py), jen okno QMessageBox se zaznamenává.
"""
import json
import shutil

import panely_spolecne as ps


def main() -> None:
    ps.qt_app()
    shown = ps.record_messages()
    from conftest import face_at
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest

    from skodacad.gui import app as gui_app

    folder = ps.profile("panely/K6")
    gui_app._install_error_handler(folder / "skodacad.log")  # jako v aplikaci
    model = folder / "zebro.json"
    shutil.copy(ps.EXAMPLES / "ndt" / "zebro.json", model)
    window = ps.make_window(folder)
    assert window.open_model(model)
    session, panel = window.session, window.ndt_panel
    panel.studies.setCurrentRow(0)
    panel.ut_wizard.open_step(3)
    panel.ut_sections["plan"].set_expanded(True)
    panel.plan_step.setValue(20)

    def unexpected() -> list[str]:
        return [m for m in shown if "Neočekávaná chyba" in m]

    def attempt(label: str, action, method) -> None:
        panel.refresh_actions()
        shown.clear()
        enabled = action.isEnabled()
        action.trigger()                      # tak akci spouští tlačítko, nabídka i hledání
        QTest.qWait(50)
        by_button = list(shown)
        shown.clear()
        helper = QAction("pomocná akce pokusu")   # přímé volání metody jako slotu akce –
        helper.triggered.connect(lambda checked=False: method())  # uživatel to udělat nemůže
        helper.trigger()
        QTest.qWait(50)
        direct = list(shown)
        print(f"[{label}]\n  akce „{action.text()}“ povolená: {enabled}; odhad v panelu: "
              f"„{panel.plan_estimate.text()[:90]}“\n  po stisku akce: "
              f"{by_button if by_button else 'nic (žádná hláška)'}\n  přímé volání metody: "
              f"{[m[:170] for m in direct] if direct else 'bez hlášky'}", flush=True)
        shown.clear()

    # --- Naplánovat dráhu --------------------------------------------------------------
    attempt("bez přiložené sondy, zdroj = přiložená sonda", panel.plan_action, panel.start_plan)
    top = face_at(session.result.part, 50, 0, 20)
    window.viewer.click([top], (50, 0, 20))
    panel.angle.setValue(180)
    panel.place_action.trigger()
    panel.plan_source.setCurrentIndex(panel.plan_source.findData("variant"))
    attempt("sonda přiložená, zdroj = vybraná varianta návrhu poloh (návrh neproběhl)",
            panel.plan_action, panel.start_plan)
    panel.plan_source.setCurrentIndex(panel.plan_source.findData("combination"))
    attempt("sonda přiložená, zdroj = kombinace návrhu poloh (návrh neproběhl)",
            panel.plan_action, panel.start_plan)
    panel.plan_source.setCurrentIndex(panel.plan_source.findData("placement"))
    panel.refresh_actions()
    shown.clear()
    print(f"[sonda přiložená, zdroj = přiložená sonda] akce povolená: "
          f"{panel.plan_action.isEnabled()} → spouštím")
    panel.plan_action.trigger()
    plan = session.ndt_plan("s1")
    print(f"  plán sestaven: {plan.segment_count if plan else None} úseků; stav "
          f"{session.ndt_plan_state('s1')[0]}; hlášky: {shown}")

    # --- Ověřit a spočítat ----------------------------------------------------------------
    panel.refresh_actions()
    shown.clear()
    print(f"[platný plán] „Ověřit a spočítat“ povolená: {panel.plan_check_action.isEnabled()}")
    panel.plan_check_action.trigger()
    print(f"  po stisku: stav {session.ndt_plan_state('s1')[0]}; hlášky: {shown}")
    # zastaralý plán (změna dílu): parametr dílu o 1 mm, studii potvrdit
    name, value = "A", session.document.parameters["A"]   # délka desky 200 → 201 mm
    session.set_parameter(name, str(value + 1))
    window._refresh_all()
    for record in list(session.ndt_studies):
        if record.id == "s1" and record.state == "stale":
            session.confirm_ndt_study("s1")
    window._refresh_all()
    try:
        state = session.ndt_plan_state("s1")
    except Exception as exc:  # noqa: BLE001
        state = ("výjimka", repr(exc))
    shown.clear()
    print(f"[po změně parametru {name} {value} → {value + 1} a potvrzení studie] stav plánu: "
          f"{state[0]}; „Ověřit a spočítat“ povolená: {panel.plan_check_action.isEnabled()}")
    panel.plan_check_action.trigger()
    QTest.qWait(50)
    print(f"  po stisku: stav {session.ndt_plan_state('s1')[0]}; hlášky: "
          f"{[m[:160] for m in shown]}")
    panel.studies.setCurrentRow(-1)
    attempt("žádná vybraná studie", panel.plan_check_action, panel.check_plan)
    panel.studies.setCurrentRow(0)

    # --- může se do okna dostat poškozený plán ze souboru? ------------------------------
    session.save()
    data = json.loads(model.read_text(encoding="utf-8"))
    study = next(s for s in data["ndt"]["studies"] if s["id"] == "s1")
    study["plan"]["passes"][0]["segments"][0]["start"] = [1, 2]      # jen dvě čísla
    broken = folder / "zebro-poskozeny-plan.json"
    broken.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    shown.clear()
    session.dirty = False
    opened = window.open_model(broken)
    print(f"[soubor s poškozeným plánem] otevřen: {opened}; hlášky: {[m[:200] for m in shown]}")
    print("  otevřený model je dál:", session.path.name if session.path else None)

    # --- poškozený plán vložený přímo do paměti (mimo soubor i mimo ModelSession) ---------
    record = next(s for s in session.document.ndt["studies"] if s["id"] == "s1")
    record["plan"]["passes"][0]["segments"][0]["start"] = [1, 2]
    panel.refresh()
    print(f"[poškozený plán vložený přímo do paměti – jinak než ruční úpravou paměti nejde] "
          f"panel: „{panel.plan_state.text()[:120]}“")
    attempt("poškozený plán v paměti", panel.plan_check_action, panel.check_plan)

    print("\nnezachycené „Neočekávaná chyba“ celkem viz výše; log:", folder / "skodacad.log")
    session.dirty = False
    window.close()


if __name__ == "__main__":
    main()
