"""Pokus okno-K2: připnuté oblíbené příkazy v paletě a úzké okno.

Skutečné hlavní okno (offscreen, náhradní 3D prohlížeč z testů), ukázka otevřená jako
šablona, profil v pokusné složce. Měří se, co paleta udělá s 0–6 připnutými příkazy
při 960 × 600 (obě boční karty, jen pravá) a 1280 × 800.
"""
import sys

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402

SHORT = ("window.save_action", "window.undo_action", "window.add_feature_actions.hole",
         "window.fit_action", "workspace.actions.measure", "workspace.actions.section")
LONG = ("window.thickness_map_action", "window.audit_action", "window.drawing_export_action",
        "ndt.new_action", "window.profile_sketch_action",
        "window.add_feature_actions.standard")


def main():
    from PySide6.QtCore import QPoint, QRect
    from PySide6.QtWidgets import QApplication, QToolButton

    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K2"))
    w.resize(960, 600)
    w.show()
    app.processEvents()
    w.open_model(s.EXAMPLES / "priruba.json", template=True)
    app.processEvents()

    def settle():
        for _ in range(4):
            app.processEvents()
            w.card_layer.relayout()
        app.processEvents()

    def in_card(widget):
        return QRect(widget.mapTo(w.palette_card, QPoint(0, 0)), widget.size())

    def setup(size, left, panel, keys):
        w.resize(*size)
        w.ribbon.select_page("model")
        w.ribbon.set_collapsed(False)
        if panel is None:
            w.workspace.close_panel()
        else:
            w.workspace.show_panel(panel)
        w.model_dock.setVisible(left)
        w.workspace.model_action.setChecked(left)
        w.favorite_store.replace("part", list(keys))
        settle()

    def measure():
        card, ribbon, bar = w.palette_card, w.ribbon, w.favorite_bar
        free = w.card_layer.free_rect()
        index = ribbon.stack.currentIndex()
        buttons = [b for _sep, members in ribbon._groups[index] for b in members]
        shown = [b for b in buttons if not b.isHidden()]
        pins = bar.pinned_buttons()
        whole = []
        cut = []
        for button in pins:
            rect = in_card(button)
            visible = button.visibleRegion().boundingRect()
            ok = (button.isVisible() and card.rect().contains(rect)
                  and visible.width() >= button.width())
            (whole if ok else cut).append((button.accessibleName(), rect, visible.width()))
        edit = next((b for b in bar.findChildren(QToolButton) if b.text() == "Upravit…"), None)
        ext = bar.findChild(QToolButton, "qt_toolbar_ext_button")
        scroll = ribbon._pages[index]
        return {
            "okno": (w.width(), w.height()),
            "pohled": w.card_layer.view.width(),
            "volne": free.width(),
            "misto": max(free.width() - 4, 0),
            "karta": card.width(),
            "karta_skryta": card.isHidden(),
            "paleta_chce": ribbon.sizeHint().width(),
            "paleta_ma": ribbon.width(),
            "obsah_min": ribbon.minimumSizeHint().width(),
            "tlacitek": f"{len(shown)}/{len(buttons)}",
            "vice": not ribbon._more[index].isHidden(),
            "stranka_sirka": scroll.width(),
            "radek_chce": ribbon._rows[index].sizeHint().width(),
            "posuvnik": scroll.horizontalScrollBar().isVisible(),
            "oblibene_chce": bar.sizeHint().width(),
            "oblibene_ma": bar.width(),
            "oblibene_v_karte": in_card(bar),
            "pripnuto": len(pins),
            "cele": whole,
            "orezane": cut,
            "upravit": (in_card(edit), edit.isVisible(),
                        edit.visibleRegion().boundingRect().width()) if edit else None,
            "ext": bool(ext and ext.isVisible()),
        }

    def line(tag, m):
        print(f"{tag:34s} místo {m['misto']:4d}  karta {m['karta']:4d}  paleta chce "
              f"{m['paleta_chce']:4d} má {m['paleta_ma']:4d}  příkazy {m['tlacitek']:>5s}"
              f"{' + »' if m['vice'] else '    '}  stránka {m['stranka_sirka']:4d}/"
              f"{m['radek_chce']:<4d} posuvník {'ANO' if m['posuvnik'] else 'ne '}  "
              f"oblíbené chtějí {m['oblibene_chce']:4d} mají {m['oblibene_ma']:4d}  "
              f"celé {len(m['cele'])}/{m['pripnuto']}  QToolBar» {'ANO' if m['ext'] else 'ne'}")

    print("Qt platforma:", app.platformName(), "| písmo:", app.font().family(),
          app.font().pointSize())
    print()
    print("A) 960 × 600, levá karta + karta prvku (obě boční karty), krátké popisky")
    for n in range(7):
        setup((960, 600), True, "editor", SHORT[:n])
        line(f"  {n} připnutých (krátké)", measure())
    print("B) 960 × 600, obě boční karty, dlouhé popisky")
    for n in range(7):
        setup((960, 600), True, "editor", LONG[:n])
        line(f"  {n} připnutých (dlouhé)", measure())
    print("C) 960 × 600, jen pravá karta prvku (výchozí rozložení malého okna)")
    for n in (0, 3, 4, 5, 6):
        setup((960, 600), False, "editor", LONG[:n])
        line(f"  {n} připnutých (dlouhé)", measure())
    print("D) 960 × 600, levá karta + karta NDT 320 px")
    for n in (0, 1, 2, 3, 6):
        setup((960, 600), True, "ndt", SHORT[:n])
        line(f"  {n} připnutých (krátké)", measure())
    print("E) 1280 × 800, obě boční karty")
    for n in (0, 4, 5, 6):
        setup((1280, 800), True, "editor", LONG[:n])
        line(f"  {n} připnutých (dlouhé)", measure())
    print("F) 1920 × 1080, obě boční karty")
    for n in (0, 6):
        setup((1920, 1080), True, "editor", LONG[:n])
        line(f"  {n} připnutých (dlouhé)", measure())

    print()
    print("PODROBNĚ: 960 × 600, obě boční karty, 6 připnutých (krátké popisky)")
    setup((960, 600), True, "editor", SHORT)
    m = measure()
    for key in ("okno", "pohled", "volne", "misto", "karta", "karta_skryta", "paleta_chce",
                "paleta_ma", "obsah_min", "tlacitek", "vice", "stranka_sirka", "radek_chce",
                "posuvnik", "oblibene_chce", "oblibene_ma", "oblibene_v_karte", "upravit",
                "ext"):
        print(f"  {key}: {m[key]}")
    print("  levá karta:", w.model_dock.geometry(), "| pravá karta:",
          w.workspace.docks["editor"].geometry(), "| karta palety:", w.palette_card.geometry())
    for name, rect, visible in m["cele"]:
        print(f"  celé:    {name!r} x {rect.left()}–{rect.right()} (vidět {visible} px)")
    for name, rect, visible in m["orezane"]:
        print(f"  oříznuté/skryté: {name!r} x {rect.left()}–{rect.right()} šířka "
              f"{rect.width()} (vidět {visible} px; karta je široká {m['karta']} px)")
    out = s.POKUSY
    w.grab().save(str(out / "okno-K2-960-obe-karty-6-kratke.png"))
    w.palette_card.grab().save(str(out / "okno-K2-paleta-6-kratke.png"))

    print()
    print("PODROBNĚ: 960 × 600, obě boční karty, 6 připnutých (dlouhé popisky)")
    setup((960, 600), True, "editor", LONG)
    m = measure()
    for key in ("volne", "misto", "karta", "paleta_chce", "paleta_ma", "obsah_min", "tlacitek",
                "vice", "stranka_sirka", "radek_chce", "posuvnik", "oblibene_chce",
                "oblibene_ma", "oblibene_v_karte", "upravit", "ext"):
        print(f"  {key}: {m[key]}")
    for name, rect, visible in m["cele"]:
        print(f"  celé:    {name!r} x {rect.left()}–{rect.right()} (vidět {visible} px)")
    for name, rect, visible in m["orezane"]:
        print(f"  oříznuté/skryté: {name!r} x {rect.left()}–{rect.right()} šířka "
              f"{rect.width()} (vidět {visible} px; karta je široká {m['karta']} px)")
    w.grab().save(str(out / "okno-K2-960-obe-karty-6-dlouhe.png"))
    w.palette_card.grab().save(str(out / "okno-K2-paleta-6-dlouhe.png"))

    print()
    print("PRO SROVNÁNÍ: 960 × 600, obě boční karty, bez oblíbených")
    setup((960, 600), True, "editor", ())
    m = measure()
    for key in ("misto", "karta", "paleta_chce", "paleta_ma", "tlacitek", "vice", "posuvnik"):
        print(f"  {key}: {m[key]}")
    w.grab().save(str(out / "okno-K2-960-obe-karty-0.png"))

    w.favorite_store.replace("part", [])
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
