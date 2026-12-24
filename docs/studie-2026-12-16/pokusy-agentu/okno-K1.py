"""Pokus okno-K1: čitelnost chybových barev v tmavém vzhledu.

Otevře hlavní okno (offscreen, náhradní 3D prohlížeč z testů projektu), ve světlém
a v tmavém vzhledu zapíše neplatnou hodnotu do pole parametru, kroku mapy a polohy řezu,
pole vykreslí do obrázku a z pixelů změří barvu podkladu a písma. Totéž pro hlášku chyby
modelu v levé kartě a pro chybný řádek uloženého měření / kóty výkresu.
Do repozitáře nic nezapisuje (ukázka se otevírá jako šablona, snímky jdou do pokusy/).
"""
import sys
from collections import Counter

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402

OUT = s.POKUSY


def pixels(image, rect=None):
    x0, y0, x1, y1 = rect or (0, 0, image.width(), image.height())
    for x in range(x0, x1):
        for y in range(y0, y1):
            yield image.pixelColor(x, y)


def measure(widget, inset=4):
    """(podklad, písmo, kontrast) z vykresleného widgetu: podklad = nejčastější barva uvnitř,
    písmo = barva nejvzdálenější od podkladu (jádro znaku bez vyhlazení okraje)."""
    image = widget.grab().toImage()
    rect = (inset, inset, image.width() - inset, image.height() - inset)
    counts = Counter(c.rgb() for c in pixels(image, rect))
    from PySide6.QtGui import QColor
    background = QColor.fromRgb(counts.most_common(1)[0][0])

    def distance(c):
        return (abs(c.red() - background.red()) + abs(c.green() - background.green())
                + abs(c.blue() - background.blue()))
    text = max(pixels(image, rect), key=distance)
    return background, text, s.contrast(background, text), image


def main():
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QApplication

    from skodacad.gui import ui_theme
    from skodacad.gui.main_window import _INVALID_STYLE, _STATUS_COLORS, MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K1"))
    assert w.open_model(s.EXAMPLES / "priruba.json", template=True)
    w.resize(1280, 800)
    w.show()
    app.processEvents()
    w.workspace.reset()
    w.model_tabs.select("parameters")  # záložka Parametry levé karty
    app.processEvents()
    print("styl neplatného pole v kódu:", _INVALID_STYLE)
    print("pevná barva chyby v kódu:", _STATUS_COLORS["error"].name())
    rows = []

    for key in ("light", "dark"):
        w.workspace.appearance_actions[key].trigger()
        for _ in range(5):
            app.processEvents()
        dark = ui_theme.is_dark()
        t = ui_theme.tokens()
        card = ui_theme.card_color()
        print(f"\n=== vzhled {key} (is_dark={dark}) – token fg {t['fg']}, karta {card.name()},"
              f" token err {t['err']} ===")

        # 1) pole parametru: neplatný výraz
        w.workspace.show_panel("editor")
        w.model_tabs.select("parameters")
        field = w._param_fields["D"]
        field.setText("12 +* 3")
        field.editingFinished.emit()
        app.processEvents()
        assert field.styleSheet() == _INVALID_STYLE, field.styleSheet()
        bg, fg, ratio, image = measure(field)
        image.save(str(OUT / f"okno-K1-parametr-{key}.png"))
        print(f"pole parametru D „{field.text()}“ (viditelné: {field.isVisible()}), bublina:"
              f" {field.toolTip()[:60]!r}")
        print(f"  podklad {bg.name()}  písmo {fg.name()}  kontrast {ratio:.2f} : 1"
              f"   (paleta pole Text = {field.palette().color(QPalette.ColorRole.Text).name()})")
        rows.append((key, "pole parametru", bg.name(), fg.name(), ratio))

        # 2) krok mapy tloušťky: neplatné číslo
        w.workspace.show_panel("map")
        app.processEvents()
        name, mfield = "step", w.map_fields["step"]  # krok mapy
        mfield.setText("abc")
        mfield.editingFinished.emit()  # jako Enter / opuštění pole
        app.processEvents()
        if mfield.styleSheet() == _INVALID_STYLE:
            bg, fg, ratio, image = measure(mfield)
            image.save(str(OUT / f"okno-K1-mapa-{key}.png"))
            print(f"pole mapy „{name}“ = „{mfield.text()}“ (viditelné: {mfield.isVisible()}),"
                  f" bublina: {mfield.toolTip()[:60]!r}")
            print(f"  podklad {bg.name()}  písmo {fg.name()}  kontrast {ratio:.2f} : 1")
            rows.append((key, f"pole mapy {name}", bg.name(), fg.name(), ratio))
        else:
            print("pole mapy: neplatný stav se nepodařilo vyvolat")
        mfield.setText("")
        mfield.editingFinished.emit()

        # 3) poloha řezu: text místo čísla
        w.workspace.show_panel("section")
        if w.session.section_settings is None:
            w.section_action.trigger()
        app.processEvents()
        w.section_field.setText("abc")
        w.section_field.editingFinished.emit()  # jako Enter
        app.processEvents()
        assert w.section_field.styleSheet() == _INVALID_STYLE
        bg, fg, ratio, image = measure(w.section_field)
        image.save(str(OUT / f"okno-K1-rez-{key}.png"))
        print(f"pole polohy řezu „{w.section_field.text()}“ (viditelné:"
              f" {w.section_field.isVisible()})")
        print(f"  podklad {bg.name()}  písmo {fg.name()}  kontrast {ratio:.2f} : 1")
        rows.append((key, "poloha řezu", bg.name(), fg.name(), ratio))
        w.section_field.setText("0")
        w.section_field.editingFinished.emit()
        w.section_action.trigger()  # řez zase vypnout
        app.processEvents()

        # celé okno se záložkou Parametry (neplatné pole D je vidět)
        w.workspace.show_panel("editor")
        w.model_tabs.select("parameters")
        for _ in range(5):
            app.processEvents()
        w.grab().save(str(OUT / f"okno-K1-okno-{key}.png"))

        # 4) hláška chyby modelu v levé kartě (záložka Prvky): skutečná chyba prvku
        field.setText("165")
        field.editingFinished.emit()
        app.processEvents()
        w.model_tabs.select("features")
        d = w._param_fields["d"]
        d.setText("500")  # otvor větší než příruba → chyba prvku
        d.editingFinished.emit()
        for _ in range(5):
            app.processEvents()
        label = w.error_label
        print(f"hláška chyby modelu: viditelná {label.isVisible()}, styl {label.styleSheet()!r},"
              f" text: {label.text()[:70]!r}")
        if label.isVisible():
            bg, fg, ratio, image = measure(label, inset=0)
            image.save(str(OUT / f"okno-K1-chyba-modelu-{key}.png"))
            # QLabel má průhledný podklad – grab ho vykreslí nad barvou karty/okna
            print(f"  podklad {bg.name()}  písmo {fg.name()}  kontrast {ratio:.2f} : 1;"
                  f"  proti barvě karty {card.name()}:"
                  f" {s.contrast(card, _STATUS_COLORS['error']):.2f} : 1")
            rows.append((key, "hláška chyby modelu", bg.name(), fg.name(), ratio))
            w.model_dock.grab().save(str(OUT / f"okno-K1-leva-karta-{key}.png"))
        d.setText("90")
        d.editingFinished.emit()
        app.processEvents()

    print("\nSouhrn (vzhled, místo, podklad, písmo, kontrast):")
    for key, place, bg, fg, ratio in rows:
        print(f"  {key:5s} {place:22s} {bg} {fg} {ratio:5.2f} : 1")
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
