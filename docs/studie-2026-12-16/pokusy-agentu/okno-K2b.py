"""Pokus okno-K2 (doplněk): co je v úzké paletě s oblíbenými opravdu vidět.

Připíná se stejnou cestou jako z hledání příkazů (FavoriteBar.toggle). Měří se tlačítko
„»“ (nabídka skrytých příkazů stránky), posuvník a čitelnost připnutých tlačítek bez ikony.
"""
import sys

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402

TEXT_ONLY = ("window.shortcuts_action", "workspace.reset_action", "window.stop_action",
             "window.clear_selection_action", "workspace.collapse_action",
             "window.tree_filter_action")


def main():
    from PySide6.QtCore import QPoint, QRect
    from PySide6.QtWidgets import QApplication

    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K2b"))
    w.resize(960, 600)
    w.show()
    app.processEvents()
    w.open_model(s.EXAMPLES / "priruba.json", template=True)

    def settle():
        for _ in range(4):
            app.processEvents()
            w.card_layer.relayout()
        app.processEvents()

    def in_card(widget):
        return QRect(widget.mapTo(w.palette_card, QPoint(0, 0)), widget.size())

    w.workspace.show_panel("editor")
    w.model_dock.setVisible(True)
    w.workspace.model_action.setChecked(True)
    settle()
    ribbon, bar, card = w.ribbon, w.favorite_bar, w.palette_card
    index = ribbon.stack.currentIndex()
    more, scroll = ribbon._more[index], ribbon._pages[index]

    def report(tag):
        settle()
        bar_h = scroll.horizontalScrollBar()
        print(tag)
        print(f"  karta palety {card.width()} px, místo {w.card_layer.free_rect().width() - 4} px,"
              f" paleta chce {ribbon.sizeHint().width()} px")
        print(f"  vodorovný posuvník stránky: vidět={bar_h.isVisible()} rozsah 0–{bar_h.maximum()}"
              f" poloha {bar_h.value()}")
        print(f"  tlačítko „»“: skryté={more.isHidden()} položek v nabídce "
              f"{len(more.menu().actions())}, vidět {more.visibleRegion().boundingRect().width()}"
              f" z {more.width()} px")
        for button in bar.pinned_buttons():
            rect = in_card(button)
            hint = button.sizeHint().width()
            print(f"  připnuté {button.accessibleName()!r}: šířka {rect.width()} px "
                  f"(samo chce {hint} px), text tlačítka {button.text()!r}, "
                  f"ikona={'ano' if not button.icon().isNull() else 'ne'}")

    report("0 připnutých (960 × 600, obě boční karty)")
    for n, key in enumerate(TEXT_ONLY, 1):
        bar.toggle(key)  # stejná cesta jako hvězdička v hledání příkazů
        if n in (1, 2, 3, 6):
            report(f"{n} připnuté příkazy bez ikony")
    card.grab().save(str(s.POKUSY / "okno-K2-paleta-6-bez-ikon.png"))
    w.grab().save(str(s.POKUSY / "okno-K2-960-obe-karty-6-bez-ikon.png"))

    # tmavý vzhled nic nemění na šířkách; pro úplnost ještě stránka NDT (jiná sada příkazů)
    w.ribbon.select_page("ndt")
    index = ribbon.stack.currentIndex()
    more, scroll = ribbon._more[index], ribbon._pages[index]
    report("6 připnutých bez ikony, stránka palety NDT")

    w.favorite_store.replace("part", [])
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
