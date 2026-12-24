"""Pokus okno-K1 (doplněk): chybný řádek seznamu kót výkresu ve světlém a tmavém vzhledu.

Příruba dostane kótu „Celkový rozměr X“; pak se parametr s změní na 50 (sražení se
nepovede, model má chybu) – kóta tím přejde do chyby a její řádek dostane pevnou barvu
#c0392b. Řádek se vykreslí a z pixelů se změří podklad a písmo.
"""
import sys
from collections import Counter

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402


def measure(view, inset=1):
    """Jen obdélník prvního řádku (bez posuvníku seznamu)."""
    from PySide6.QtGui import QColor

    rect = view.visualItemRect(view.item(0)).intersected(view.viewport().rect())
    image = view.viewport().grab(rect).toImage()
    cells = [image.pixelColor(x, y) for x in range(inset, image.width() - inset)
             for y in range(inset, image.height() - inset)]
    background = QColor.fromRgb(Counter(c.rgb() for c in cells).most_common(1)[0][0])
    text = max(cells, key=lambda c: abs(c.red() - background.red())
               + abs(c.green() - background.green()) + abs(c.blue() - background.blue()))
    return background, text, s.contrast(background, text), image


def main():
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from skodacad.gui import ui_theme
    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K1"))
    assert w.open_model(s.EXAMPLES / "priruba.json", template=True)
    w.resize(1280, 800)
    w.show()
    app.processEvents()
    w.workspace.reset()
    w.workspace.show_panel("measure")
    w.measure_sections["drawing"].set_expanded(True)
    w.drawing_kind.setCurrentIndex(0)  # celkový rozměr X
    w.add_drawing_dimension()
    app.processEvents()
    print("kóta v pořádku:", w.drawing_list.item(0).text())
    field = w._param_fields["s"]
    field.setText("50")  # sražení 50 mm se nepovede → model má chybu
    field.editingFinished.emit()
    app.processEvents()
    item = w.drawing_list.item(0)
    print("kóta po chybě modelu:", item.text()[:110])
    print("barva řádku nastavená oknem (ForegroundRole):",
          item.foreground().color().name(), "| delegát seznamu:",
          type(w.drawing_list.itemDelegate()).__name__)
    for key in ("light", "dark"):
        w.workspace.appearance_actions[key].trigger()
        for _ in range(5):
            app.processEvents()
        w.drawing_list.setCurrentRow(-1)  # bez výběru: běžná barva řádku
        app.processEvents()
        item = w.drawing_list.item(0)
        bg, fg, ratio, image = measure(w.drawing_list)
        image.save(str(s.POKUSY / f"okno-K1-koty-{key}.png"))
        w.measure_dock.grab().save(str(s.POKUSY / f"okno-K1-karta-mereni-{key}.png"))
        print(f"vzhled {key}: seznam kót viditelný {w.drawing_list.isVisible()}, řádek"
              f" ForegroundRole {item.data(Qt.ItemDataRole.ForegroundRole).color().name()};"
              f" token err {ui_theme.tokens()['err']}")
        print(f"  vykresleno: podklad {bg.name()}  písmo {fg.name()}  kontrast {ratio:.2f} : 1")
        w.drawing_list.setCurrentRow(0)  # vybraný řádek (zvýraznění)
        app.processEvents()
        bg, fg, ratio, image = measure(w.drawing_list)
        image.save(str(s.POKUSY / f"okno-K1-koty-vybrana-{key}.png"))
        print(f"  vybraný řádek: podklad {bg.name()}  písmo {fg.name()}  kontrast {ratio:.2f} : 1")
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
