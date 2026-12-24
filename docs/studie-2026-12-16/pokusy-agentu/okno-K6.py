"""Pokus okno-K6: bublina textu stavové pilulky a její dva zapisovatelé.

Skutečné hlavní okno (offscreen, náhradní prohlížeč), ukázky otevřené jako šablona.
Po každé akci se přečte text pilulky a bublina jejího textu (status_pill.context).
AI asistent běží jen přes skodacad.assistant.offline_client (přehraná odpověď, žádná síť).
"""
import sys
import time

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402


def main():
    from build123d import Vertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from skodacad.assistant import offline_client
    from skodacad.gui import main_window as mw
    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K6"))
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    pill = w.status_pill

    def settle():
        for _ in range(4):
            app.processEvents()
            w.card_layer.relayout()
        app.processEvents()

    def kind(tip):
        if not tip:
            return "PRÁZDNÁ"
        if tip == mw.HELP_HINT:
            return "nápověda k myši (HELP_HINT)"
        if tip == w._selection_message:
            return "plný popis výběru"
        if tip == pill.message:
            return "jen zpráva pilulky (zkrácená „…“)"
        return "jiná"

    def show(label):
        settle()
        tip = pill.context.toolTip()
        print(f"  {label:58s} stav „{pill.state.text()}“ | text „{pill.context.text()}“"
              f" | bublina: {kind(tip)}")
        return tip

    def ai_answer(text):
        panel = w.assistant_panel
        panel.client_factory = lambda settings: offline_client(
            [([{"type": "text", "text": text}], "end_turn")])
        panel.assistant = None
        panel.prompt.setPlainText("kolik má díl děr?")
        panel.send()
        locked = w.ai_busy
        end = time.monotonic() + 30
        while panel.busy and time.monotonic() < end:
            QTest.qWait(20)
        assert not panel.busy, "asistent nedoběhl"
        return locked

    print("A) Díl bez výběru (examples/deska.json), okno 1440 × 900")
    assert w.open_model(s.EXAMPLES / "deska.json", template=True)
    w.workspace.reset()
    show("po otevření")
    w._refresh_actions()
    show("po _refresh_actions() (obnova dostupnosti příkazů)")
    w.statusBar().clearMessage()
    show("po vymazání zprávy (statusBar.clearMessage)")
    w.set_assistant_busy(True)
    w.set_assistant_busy(False)
    show("po zamčení a odemčení okna (set_assistant_busy)")
    w.after_assistant_change()
    show("… a po následném after_assistant_change()")
    locked = ai_answer("Deska má osm děr.")
    show(f"po skutečné odpovědi AI (offline, okno bylo zamčené: {locked})")
    w.workspace.set_appearance("dark")
    show("po přepnutí vzhledu na tmavý")
    w.workspace.set_appearance("light")
    show("po přepnutí vzhledu zpět na světlý")
    w.statusBar().clearMessage()
    show("po vymazání zprávy")
    w.resize(960, 600)
    show("po zúžení okna na 960 × 600")
    w.workspace.model_action.trigger()
    show("po F9 (levá karta) v okně 960 × 600")
    w.workspace.model_action.trigger()
    show("po dalším F9")
    w.resize(1440, 900)
    show("po návratu na 1440 × 900")
    w.tree.setCurrentItem(w.tree.topLevelItem(1))
    show("po kliknutí na prvek ve stromu")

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

    print("\nB) UT sonda přiložená na desku (examples/ndt/deska.json), okno 1440 × 900")
    place((1440, 900), True)
    show("po výběru horní plochy (před přiložením)")
    w.ndt_panel.place_probe()
    tip = pill.context.toolTip()
    print(f"  hned po place_probe(), před zpracováním událostí:          bublina: {kind(tip)}")
    full = w._selection_message
    print(f"     plný popis výběru: „{full}“")
    print(f"     stavový řádek okna: vidět={w.statusBar().isVisible()}, nese zprávu="
          f"{w.statusBar().currentMessage() == full}")
    show("po zpracování událostí")
    w._refresh_actions()
    show("po _refresh_actions()")
    w._selection_changed([face_at(40, 0, 20).wrapped])
    show("po novém kliknutí na tutéž plochu")
    locked = ai_answer("Sonda je přiložená na horní ploše.")
    show(f"po skutečné odpovědi AI (offline, zamčeno: {locked})")
    w._selection_changed([face_at(40, 0, 20).wrapped])
    show("po novém kliknutí na tutéž plochu")
    w.workspace.set_appearance("dark")
    show("po přepnutí vzhledu na tmavý")
    w.workspace.set_appearance("light")
    w._selection_changed([face_at(40, 0, 20).wrapped])
    show("světlý vzhled + nové kliknutí na plochu")
    w.resize(960, 600)
    show("po zúžení okna na 960 × 600")
    w.resize(1440, 900)
    show("po návratu na 1440 × 900")

    print("\nC) Totéž rovnou v malém okně 960 × 600 (levá karta + karta NDT)")
    w.ndt_panel.remove_probe()
    place((960, 600), True)
    show("po výběru horní plochy (před přiložením)")
    w.ndt_panel.place_probe()
    tip = pill.context.toolTip()
    print(f"  hned po place_probe(), před zpracováním událostí:          bublina: {kind(tip)}")
    tip = show("po zpracování událostí (rozmístění karet)")
    print(f"     bublina doslova: „{tip}“")
    print(f"     plný popis výběru: „{w._selection_message}“")
    print(f"     stavový řádek okna vidět: {w.statusBar().isVisible()}")
    w.pill_card.grab().save(str(s.POKUSY / "okno-K6-pilulka-960.png"))

    print("\nD) Malé okno 960 × 600 jen s kartou NDT (výchozí rozložení malého okna)")
    w.ndt_panel.remove_probe()
    place((960, 600), False)
    w.ndt_panel.place_probe()
    tip = pill.context.toolTip()
    print(f"  hned po place_probe(), před zpracováním událostí:          bublina: {kind(tip)}")
    show("po zpracování událostí (rozmístění karet)")

    w.ndt_panel.remove_probe()
    w.ribbon.select_page("model")
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
