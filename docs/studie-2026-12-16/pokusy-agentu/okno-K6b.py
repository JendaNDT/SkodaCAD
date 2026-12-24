"""Pokus okno-K6 (doplněk): kdo bublinu pilulky přepsal a které běžné akce ji smažou.

Stejné okno jako okno-K6.py. StatusPill._refresh a zápis bubliny se jen sledují
(obálka kolem původní funkce ve vlastním procesu pokusu), chování se nemění.
"""
import sys
import traceback

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402


def main():
    from build123d import Vertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from PySide6.QtWidgets import QApplication

    from skodacad.gui import main_window as mw
    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K6b"))
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    pill = w.status_pill
    log = []
    original = pill._refresh

    def traced():
        names = [f.name for f in traceback.extract_stack()[:-1]
                 if "skodacad" in f.filename][-5:]
        original()
        log.append((" → ".join(names), pill.context.toolTip()))

    pill._refresh = traced

    def settle():
        for _ in range(4):
            app.processEvents()
            w.card_layer.relayout()
        app.processEvents()

    def kind(tip):
        return ("PRÁZDNÁ" if not tip else "nápověda k myši" if tip == mw.HELP_HINT
                else "plný popis výběru" if tip == w._selection_message
                else "jen zpráva pilulky" if tip == pill.message else "jiná")

    def face_at(x, y, z):
        part = w.session.result.part
        return min(part.faces(), key=lambda f: BRepExtrema_DistShapeShape(
            f.wrapped, Vertex(x, y, z).wrapped).Value())

    def place(size, left):
        w.session.dirty = False
        assert w.open_model(s.EXAMPLES / "ndt" / "deska.json", template=True)
        w.resize(*size)
        w.workspace.reset()
        w.ribbon.select_page("ndt")
        w.workspace.show_panel("ndt")
        w.workspace.model_action.setChecked(left)
        w.model_dock.setVisible(left)
        w.ndt_panel.select("s1")
        settle()
        w._selection_changed([face_at(40, 0, 20).wrapped])
        w.viewer.picked_point = (40.0, 0.0, 20.0)
        settle()

    print("1) 960 × 600: kdo psal bublinu od přiložení sondy do ustálení okna")
    place((960, 600), True)
    log.clear()
    w.ndt_panel.place_probe()
    print(f"   po place_probe(): bublina = {kind(pill.context.toolTip())}; "
          f"volání StatusPill._refresh dosud: {len(log)}")
    before = len(log)
    settle()
    print(f"   po zpracování událostí: bublina = {kind(pill.context.toolTip())}")
    for path, tip in log[before:]:
        print(f"     další _refresh z: {path}  → bublina po něm: {kind(tip)}")
    print(f"   šířka textu pilulky {pill._text_width} px (strop 520), text „{pill.context.text()}“")

    print("\n2) 1440 × 900: běžné akce po přiložení sondy (před každou se bublina obnoví klikem)")
    w.ndt_panel.remove_probe()
    place((1440, 900), True)
    w.ndt_panel.place_probe()
    settle()

    def restore():
        w._selection_changed([face_at(40, 0, 20).wrapped])
        settle()
        return kind(pill.context.toolTip())

    def after(label, action):
        start = restore()
        log.clear()
        action()
        settle()
        end = kind(pill.context.toolTip())
        paths = sorted({path.split(" → ")[-2] if " → " in path else path for path, _ in log})
        print(f"   {label:46s} před: {start:18s} po: {end:18s} "
              f"(_refresh {len(log)}×{', z: ' + '; '.join(paths) if paths else ''})")

    after("pohled Shora", lambda: w.view_actions["top"].trigger())
    after("Celý díl", lambda: w.fit_action.trigger())
    after("sbalit a rozbalit paletu", lambda: (w.workspace.collapse_action.trigger(),
                                               w.workspace.collapse_action.trigger()))
    after("F9 dvakrát (levá karta)", lambda: (w.workspace.model_action.trigger(),
                                              w.workspace.model_action.trigger()))
    after("Jezdit sondou myší zap/vyp", lambda: (w.ndt_panel.drag_probe_action.trigger(),
                                                 w.ndt_panel.drag_probe_action.trigger()))
    after("krok sondy ▶ (posun po ploše)", lambda: w.ndt_panel.shift_probe(1)
          if hasattr(w.ndt_panel, "shift_probe") else None)
    after("tmavý vzhled", lambda: w.workspace.set_appearance("dark"))
    after("světlý vzhled", lambda: w.workspace.set_appearance("light"))
    after("zmenšení okna na 1200 × 800", lambda: w.resize(1200, 800))
    after("zmenšení okna na 960 × 600", lambda: w.resize(960, 600))
    after("zvětšení okna na 1440 × 900", lambda: w.resize(1440, 900))
    after("_refresh_all() (obnova po změně modelu)", w._refresh_all)
    after("_refresh_actions() samotné", w._refresh_actions)

    w.ndt_panel.remove_probe()
    w.ribbon.select_page("model")
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
