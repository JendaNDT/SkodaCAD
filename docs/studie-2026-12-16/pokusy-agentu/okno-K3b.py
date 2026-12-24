"""Pokus okno-K3 (doplněk): které karty jsou vidět při kontrolách responzivity.

1) Workspace.reset() v různých šířkách okna (hranice 1180 px).
2) Stejné kroky jako nativní self-test „Responzivita okna“ (app.py:1512–1527) – self-test
   se nespouští, kroky jsou zopakované ve vlastním okně (offscreen, náhradní prohlížeč)
   a vypisuje se jen, které karty jsou při každé kontrole vidět.
3) Kombinace, kterou neměří skript ani self-test: levá karta + karta NDT při 960 × 600.
"""
import sys

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402


def main():
    from PySide6.QtWidgets import QApplication

    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K3b"))
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    layer = w.card_layer

    def settle():
        for _ in range(4):
            app.processEvents()
            layer.relayout()

    def cards():
        settle()
        visible = [c for c in layer.cards if c.isVisible()]
        names = sorted(c.objectName() for c in visible)
        overlaps = [(a.objectName(), b.objectName()) for i, a in enumerate(visible)
                    for b in visible[i + 1:] if a.geometry().intersects(b.geometry())]
        outside = [c.objectName() for c in visible if not w.viewer.rect().contains(c.geometry())]
        return (f"levá karta {'ANO' if 'model_dock' in names else 'NE '}, volno pro 3D "
                f"{layer.free_rect().width()} px, karty: {', '.join(names)}"
                f"{' | PŘEKRYV ' + str(overlaps) if overlaps else ''}"
                f"{' | MIMO 3D ' + str(outside) if outside else ''}")

    print("1) Workspace.reset() podle šířky okna")
    w.open_model(s.EXAMPLES / "deska.json", template=True)
    for size in ((960, 600), (1024, 700), (1179, 800), (1180, 800), (1280, 800)):
        w.resize(*size)
        settle()
        w.workspace.reset()
        print(f"   {size[0]} × {size[1]}: po reset() {cards()}")
        print(f"      zpráva: {w.statusBar().currentMessage()!r}")

    print("2) Kroky nativního self-testu „Responzivita okna“ (předchozí zkouška končí 1440 × 900)")
    w.resize(1440, 900)
    settle()
    w.session.dirty = False
    w.open_model(s.EXAMPLES / "deska.json", template=True)
    w.workspace.reset()
    w.workspace.show_panel("editor")
    for size in ((960, 600), (1280, 800)):
        w.resize(*size)
        print(f"   kontrola {size[0]} × {size[1]} (model): {cards()}")
    w.session.dirty = False
    w.open_model(s.EXAMPLES / "ndt" / "deska.json", template=True)
    w.resize(960, 600)
    w.workspace.reset()
    w.ribbon.select_page("ndt")
    w.workspace.show_panel("ndt")
    w.ndt_panel.select("s1")
    print(f"   kontrola 960 × 600 (NDT):   {cards()}")

    print("3) Neměřená kombinace: 960 × 600, levá karta (F9) + karta NDT 320 px")
    w.workspace.model_action.setChecked(True)
    w.model_dock.setVisible(True)
    print(f"   {cards()}")
    ribbon = w.ribbon
    index = ribbon.stack.currentIndex()
    row, scroll = ribbon._rows[index], ribbon._pages[index]
    buttons = [b for _sep, members in ribbon._groups[index] for b in members]
    print(f"   paleta: karta {w.palette_card.width()} px, řádek {row.sizeHint().width()} px ve "
          f"výřezu {scroll.viewport().width()} px, tlačítek vidět "
          f"{sum(not b.isHidden() for b in buttons)}/{len(buttons)}, nabídka » "
          f"{'ano' if ribbon._more[index].isVisible() else 'ne'}")
    print(f"   pilulka: chce {w.status_pill.sizeHint().width() + 2} px, karta "
          f"{w.pill_card.width()} px; záložky lišty {w.main_bar.tabs.width()} / "
          f"{w.main_bar.tabs.sizeHint().width()} px")
    print(f"   levá {w.model_dock.geometry()}, NDT {w.ndt_dock.geometry()}, "
          f"paleta {w.palette_card.geometry()}, pilulka {w.pill_card.geometry()}")
    w.grab().save(str(s.POKUSY / "okno-K3-960-leva-a-ndt-offscreen.png"))

    w.ribbon.select_page("model")
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
