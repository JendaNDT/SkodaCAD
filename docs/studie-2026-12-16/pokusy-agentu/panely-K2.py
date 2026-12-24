"""Pokus panely-K2: OK beze změny v dialogu Sonda… a v editoru cílového objemu
u ODBORNĚ OVĚŘENÉ studie.

Okno běží offscreen s náhradním prohlížečem z testů; ukázky se zkopírují do scratchpadu
a otevřou odtud (repozitář se jen čte). Dialogy se „potvrdí“ stejně jako v testech projektu:
MainWindow._exec_dialog zavolá dialog.accept() a vrátí jeho výsledek (nic se v polích nemění).
"""
import copy
import json
import shutil
import sys

import panely_spolecne as ps


def state(window, study_id: str, label: str) -> dict:
    session = window.session
    record = session.ndt_study(study_id)
    info = {"verified": copy.deepcopy(record.get("verified")), "dirty": session.dirty,
            "undo": len(session._undo), "can_undo": session.can_undo}
    result = next(r for r in session.ndt_studies if r.id == study_id)
    print(f"  [{label}] verified={info['verified']}  dirty={info['dirty']}  "
          f"kroků Zpět={info['undo']}  stav studie={result.state}  panel: „{result.verified}“")
    return info


def run(example: str, study_id: str, action_text: str, what: str, prepare=None) -> dict:
    from PySide6.QtWidgets import QDialog, QInputDialog

    from skodacad.gui.main_window import MainWindow
    from test_gui import action

    print(f"\n=== {what} ({example}, studie {study_id}) ===")
    folder = ps.profile("panely-K2-" + what.split()[0].lower())
    model = folder / ps.Path(example).name
    shutil.copy(ps.EXAMPLES / example, model)
    window = ps.make_window(folder)
    seen: dict = {}

    def accept_unchanged(self, dialog):
        seen["dialog"] = type(dialog).__name__
        if hasattr(dialog, "values"):  # Sonda…: co dialog vrátí proti uložené sondě
            seen["same_record"] = dialog.values() == window.session.ndt_probe(study_id).to_dict()
        if hasattr(dialog, "target"):  # cílový objem: co dialog vrátí proti uloženému cíli
            seen["same_record"] = dialog.target() == window.session.ndt_study(study_id)["target"]
        dialog.accept()
        return dialog.result()

    MainWindow._exec_dialog = accept_unchanged
    try:
        assert window.open_model(model)
        panel = window.ndt_panel
        panel.select(study_id)
        if prepare is not None:
            prepare(window)
        state(window, study_id, "výchozí stav")

        # Kontrola: neověřená studie, OK beze změny → nic se nesmí změnit.
        window.session.save()
        before = state(window, study_id, "neověřená, uloženo")
        action(window, action_text).trigger()
        after = state(window, study_id, "neověřená, po OK beze změny")
        print(f"  dialog {seen.get('dialog')}: vrátil totožný záznam = {seen.get('same_record')}")
        print(f"  → KONTROLA neověřené studie: změna = {before != after}")

        # Odborné ověření přes akci panelu (jméno zadá nahrazený QInputDialog) a uložení.
        QInputDialog.getText = staticmethod(lambda *a, **k: ("Jan Novák", True))
        panel.verify_action.trigger()
        window.session.save()
        on_disk = json.loads(model.read_text(encoding="utf-8"))
        saved = next(s for s in on_disk["ndt"]["studies"] if s["id"] == study_id)
        print(f"  v souboru po uložení: verified={saved.get('verified')}")
        before = state(window, study_id, "OVĚŘENÁ, uloženo")
        document_before = copy.deepcopy(window.session.document.to_dict())

        seen.clear()
        action(window, action_text).trigger()  # stejné OK beze změny
        after = state(window, study_id, "OVĚŘENÁ, po OK beze změny")
        print(f"  dialog {seen.get('dialog')}: vrátil totožný záznam = {seen.get('same_record')}")
        document_after = window.session.document.to_dict()
        studies_b = {s["id"]: s for s in document_before["ndt"]["studies"]}
        studies_a = {s["id"]: s for s in document_after["ndt"]["studies"]}
        diff = sorted(set(studies_b[study_id]) ^ set(studies_a[study_id]))
        changed = [k for k in studies_b[study_id] if k in studies_a[study_id]
                   and studies_b[study_id][k] != studies_a[study_id][k]]
        print(f"  rozdíl záznamu studie: chybějící/přidané klíče={diff}, změněné klíče={changed}")
        print(f"  okno: titulek „{window.windowTitle()}“, Zpět povoleno="
              f"{window.undo_action.isEnabled()}")
        lost = before["verified"] is not None and after["verified"] is None
        print(f"  → OVĚŘENÁ studie: ověření zmizelo={lost}, nový krok Zpět="
              f"{after['undo'] - before['undo']}, neuložené změny={after['dirty']}")
        if lost:
            window.undo_action.trigger()
            state(window, study_id, "po Zpět")
        return {"lost": lost, "undo": after["undo"] - before["undo"], "dirty": after["dirty"],
                "same": seen.get("same_record")}
    finally:
        window.session.dirty = False
        window.close()


def main() -> None:
    ps.qt_app()
    messages = ps.record_messages()
    errors = ps.record_slot_errors()

    def store_probe(window) -> None:
        # Studie ukázky nemá uloženou sondu (jen výchozí) – první OK ji do studie zapíše.
        from test_gui import action
        action(window, "Sonda…").trigger()
        print(f"  (příprava: první OK uložil výchozí sondu do studie, "
              f"'device' in studie = {'device' in window.session.ndt_study('s1')})")

    probe = run("ndt/deska.json", "s1", "Sonda…", "Sonda dialog", store_probe)
    target = run("ndt/cilove_objemy/tupy_svar_objem.json", "s1", "Cílový objem…",
                 "Objem editor")
    print("\nSOUHRN:")
    print(f"  Sonda…        : {probe}")
    print(f"  Cílový objem… : {target}")
    print(f"  hlášky oken: {messages}")
    print(f"  chyby slotů: {errors}")


if __name__ == "__main__":
    main()
    sys.stdout.flush()
