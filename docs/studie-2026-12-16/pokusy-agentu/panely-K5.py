"""panely-K5: prohlížecí karta prvku je „jen pro čtení“ – změní Enter v poli model?

Kopie ukázky promenne_zaobleni.json (prvek „zaobleni“ má v souboru výslovně "reverse": false).
Vybere se prvek ve stromu (karta je jen prohlížecí), klikne se do pole R1 a stiskne Enter.
Nic se nepíše, žádná hodnota se nemění.
"""
import json
import shutil

import panely_spolecne as ps


def state(window, label):
    session = window.session
    feature = session.feature("zaobleni")
    print(f"  [{label}] kroků Zpět={len(session._undo)}  neuloženo={session.dirty}  "
          f"titulek=„{window.windowTitle()}“  'reverse' v prvku={'reverse' in feature}"
          f"{' (' + repr(feature['reverse']) + ')' if 'reverse' in feature else ''}", flush=True)
    return json.loads(json.dumps(feature))


def main():
    app = ps.qt_app()
    errors = ps.record_slot_errors()
    shown = ps.record_messages()
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QCheckBox, QLineEdit

    folder = ps.profile("panely/K5")
    model = folder / "promenne_zaobleni.json"
    shutil.copy(ps.EXAMPLES / "promenne_zaobleni.json", model)
    window = ps.make_window(folder)
    assert window.open_model(model)
    window.show()
    window.activateWindow()
    QTest.qWait(200)
    window.tree.setCurrentItem(window.tree.topLevelItem(2))
    QTest.qWait(100)
    editor = window.feature_editor
    form = editor.form
    print("vybraný prvek:", window._selected_id, "| karta:", editor.title.text()[:120])
    edit = form.widget("radius_start")
    box = form.widget("reverse")
    print(f"pole R1: {type(edit).__name__}, text={edit.text()!r}, jen pro čtení={edit.isReadOnly()}, "
          f"povolené={edit.isEnabled()}, viditelné={edit.isVisible()}")
    print(f"zaškrtávátko Obrátit: {type(box).__name__}, zaškrtnuté={box.isChecked()}, "
          f"povolené={box.isEnabled()}")
    saved_file = model.read_bytes()
    finished = []
    returned = []
    edit.editingFinished.connect(lambda: finished.append(1))
    edit.returnPressed.connect(lambda: returned.append(1))

    before = state(window, "před")
    volume_before = window.session.result.part.volume

    # 1) jen kliknutí do pole a odchod jinam (bez klávesy)
    QTest.mouseClick(edit, Qt.MouseButton.LeftButton)
    QTest.qWait(50)
    print("  po kliknutí do pole: fokus má pole R1 =", QApplication.focusWidget() is edit)
    window.tree.setFocus()
    QTest.qWait(50)
    print(f"  po odchodu z pole (bez klávesy): editingFinished={len(finished)}×")
    after_focus = state(window, "po kliknutí a odchodu")

    # 2) kliknutí do pole a Enter (klávesa jde oknu, dostane ji pole s fokusem)
    QTest.mouseClick(edit, Qt.MouseButton.LeftButton)
    QTest.qWait(50)
    focused = QApplication.focusWidget()
    print("  před Enterem: fokus má pole R1 =", focused is edit, "| text pole =", repr(edit.text()))
    QTest.keyClick(window.windowHandle(), Qt.Key.Key_Return)
    QTest.qWait(200)
    print(f"  po Enteru: returnPressed={len(returned)}×, editingFinished={len(finished)}×")
    after = state(window, "po Enteru")
    removed = sorted(set(before) - set(after))
    added = sorted(set(after) - set(before))
    changed = sorted(k for k in set(before) & set(after) if before[k] != after[k])
    print(f"  rozdíl záznamu prvku: zmizelo={removed}, přibylo={added}, změněno={changed}")
    print(f"  objem dílu: před {volume_before:.6f}, po {window.session.result.part.volume:.6f}")
    print("  Zpět povoleno:", window.undo_action.isEnabled(),
          "| soubor na disku beze změny:", model.read_bytes() == saved_file)

    # 3) kontrola: táž klávesa v poli prvku, který žádné výslovné false nemá (vysunutí „teleso“)
    window.session.undo()
    window._reload_all()
    QTest.qWait(100)
    state(window, "po Zpět")
    window.tree.setCurrentItem(window.tree.topLevelItem(1))
    QTest.qWait(100)
    other = window.feature_editor.form.widget("distance")
    fired = []
    other.editingFinished.connect(lambda: fired.append(1))
    steps = len(window.session._undo)
    record = json.dumps(window.session.feature("teleso"), sort_keys=True)
    QTest.mouseClick(other, Qt.MouseButton.LeftButton)
    QTest.qWait(50)
    QTest.keyClick(window.windowHandle(), Qt.Key.Key_Return)
    QTest.qWait(200)
    print(f"KONTROLA prvek „{window._selected_id}“ (bez výslovného false), pole "
          f"{other.text()!r} jen pro čtení={other.isReadOnly()}: editingFinished={len(fired)}×, "
          f"nových kroků Zpět={len(window.session._undo) - steps}, záznam beze změny="
          f"{json.dumps(window.session.feature('teleso'), sort_keys=True) == record}")

    print("hlášky oken:", shown)
    print("chyby slotů:", [repr(e) for e in errors])
    window.session.dirty = False
    window.close()


if __name__ == "__main__":
    main()
