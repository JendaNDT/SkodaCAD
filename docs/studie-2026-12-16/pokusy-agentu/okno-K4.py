"""Pokus okno-K4: které seznamy okna se při obnově mažou a plní znovu.

Skutečné hlavní okno (offscreen, náhradní prohlížeč), ukázka examples/ndt/navrh_kapsa.json
jako šablona (4 prvky, 1 uložené měření, 3 NDT studie), přidaná kóta výkresu a výběr plochy.
U pěti seznamů se před akcí uloží objekty řádků a po akci se zjistí, zda ještě žijí
(shiboken6.isValid) a zda jsou v seznamu tytéž objekty; počítají se i signály modelu.
"""
import sys

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402


def main():
    from PySide6.QtWidgets import QApplication
    from shiboken6 import isValid

    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K4"))
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    assert w.open_model(s.EXAMPLES / "ndt" / "navrh_kapsa.json", template=True)
    w.ribbon.select_page("ndt")  # skupina „NDT studie“ levé karty je vidět jen v činnosti NDT
    app.processEvents()
    w.drawing_kind.setCurrentIndex(0)
    w.add_drawing_dimension()  # kóta výkresu „Celkový rozměr X“
    part = w.session.result.part
    faces = sorted(part.faces(), key=lambda f: (-round(f.center().Z, 6), -f.area))
    w._selection_changed([faces[0].wrapped])  # horní plocha → řádky v seznamu Měření
    app.processEvents()

    widgets = {
        "Strom prvků": w.tree,
        "NDT studie": w.ndt_study_list,
        "Měření": w.measure_list,
        "Uložená měření": w.saved_list,
        "Kóty výkresu": w.drawing_list,
    }
    counts = {name: {"reset": 0, "vloženo": 0, "odebráno": 0} for name in widgets}
    for name, widget in widgets.items():
        model = widget.model()
        model.modelReset.connect(lambda n=name: counts[n].__setitem__("reset", counts[n]["reset"] + 1))
        model.rowsInserted.connect(
            lambda _p, a, b, n=name: counts[n].__setitem__("vloženo", counts[n]["vloženo"] + b - a + 1))
        model.rowsRemoved.connect(
            lambda _p, a, b, n=name: counts[n].__setitem__("odebráno", counts[n]["odebráno"] + b - a + 1))

    def rows(widget):
        if widget is w.tree:
            return [widget.topLevelItem(i) for i in range(widget.topLevelItemCount())]
        return [widget.item(i) for i in range(widget.count())]

    def texts(widget):
        return [(item.text(0) if widget is w.tree else item.text())[:38] for item in rows(widget)]

    print("Výchozí stav seznamů:")
    for name, widget in widgets.items():
        print(f"  {name:15s} {len(rows(widget))} řádků: {texts(widget)}")

    def trial(label, action):
        before = {name: rows(widget) for name, widget in widgets.items()}
        for name in counts:
            counts[name] = {"reset": 0, "vloženo": 0, "odebráno": 0}
        action()
        app.processEvents()
        print(f"\n{label}")
        for name, widget in widgets.items():
            old, new = before[name], rows(widget)
            alive = sum(isValid(item) for item in old)
            same = sum(1 for item in new if any(item is o for o in old))
            c = counts[name]
            verdict = ("ŘÁDKY ZŮSTALY" if old and alive == len(old) and same == len(new) == len(old)
                       else "SMAZÁNO A NAPLNĚNO ZNOVU" if old and alive == 0
                       else "prázdný" if not old and not new else "změna")
            print(f"  {name:15s} před {len(old)} / po {len(new)} řádků; staré objekty žijí "
                  f"{alive}/{len(old)}; tytéž objekty v seznamu {same}/{len(new)}; "
                  f"signály modelu: reset {c['reset']}×, vloženo {c['vloženo']}, "
                  f"odebráno {c['odebráno']}  → {verdict}")

    trial("A) _refresh_all() – obnova okna beze změny modelu", w._refresh_all)

    def change_parameter():
        w.model_tabs.select("parameters")
        field = w._param_fields["H"]
        field.setText("41")
        field.editingFinished.emit()  # jako Enter v poli parametru

    trial("B) změna parametru H 40 → 41 v poli levé karty (Enter)", change_parameter)
    print("     parametr H v modelu:", w.session.document.parameters.get("H"),
          "| Zpět k dispozici:", w.undo_action.isEnabled())
    trial("C) Zpět (akce okna)", w.undo_action.trigger)
    print("     parametr H v modelu:", w.session.document.parameters.get("H"))
    trial("D) výběr jiné plochy ve 3D (hlášení prohlížeče)",
          lambda: w._selection_changed([faces[1].wrapped]))
    trial("E) klik na jiný řádek stromu prvků",
          lambda: w.tree.setCurrentItem(w.tree.topLevelItem(1)))
    trial("F) přepnutí karty na Měření (bez změny modelu)",
          lambda: w.workspace.show_panel("measure"))

    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
