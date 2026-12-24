"""K2/K3/K4 v okně sestavy (offscreen, náhradní prohlížeč z tests/test_gui.py – jen čtení)."""
import json, os, shutil, sys, tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
REPO = Path("/home/user/SkodaCAD")
sys.path.insert(0, str(REPO / "tests"))


def main():
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    from skodacad.gui.assembly_window import AssemblyWindow
    from test_gui import FakeViewer

    shown = []
    QMessageBox.warning = staticmethod(lambda *a, **k: shown.append(("warning", a[1], a[2])))
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)
    hook = []
    sys.excepthook = lambda kind, value, tb: hook.append(f"{kind.__name__}: {value}")

    work = Path(tempfile.mkdtemp(prefix="okno-", dir=Path(__file__).parent))
    proj = work / "projekt"
    shutil.copytree(REPO / "examples/sestavy", proj / "sestavy")
    shutil.copy(REPO / "examples/krabicka.json", proj / "krabicka.json")
    home = work / "home"; home.mkdir()

    def attempt(tag, fn):
        n = len(shown)
        try:
            out = fn()
            print(tag, "-> vrátilo", repr(out)[:60], "| dialogy:", shown[n:])
        except Exception as exc:
            print(tag, "-> UNIKLA VÝJIMKA", type(exc).__name__ + ":", str(exc)[:160], "| dialogy:", shown[n:])

    def pick(w, component):
        for i in range(w.tree.topLevelItemCount()):
            item = w.tree.topLevelItem(i)
            if item.data(0, 256) == json.dumps([component]):
                w.tree.setCurrentItem(item)
                return
        raise AssertionError(component)

    w = AssemblyWindow(viewer_factory=FakeViewer, user_dir=home)
    assert w.open_assembly(proj / "sestavy/krabicka_s_vickem.json")
    w.show()

    print("== K2 okno: pole polohy 'round(H, 1)'")
    pick(w, "vicko")
    w.position_edits[2].setText("round(H, 1)")
    attempt("apply_form", w.apply_form)
    print("   can_undo:", w.session.can_undo)

    print("== K3 okno: pole polohy 'H + neznamy'")
    pick(w, "vicko")
    w.position_edits[2].setText("H + neznamy")
    attempt("apply_form", w.apply_form)
    st = w.session.result.status("vicko")
    print("   stav víčka:", st.state, "|", st.reason, "| complete:", w.session.result.complete,
          "| can_undo:", w.session.can_undo, "| undo_action enabled:", w.undo_action.isEnabled())
    part = w.viewer.parts[-1][0] if getattr(w.viewer, "parts", None) else None
    print("   objem zobrazený ve 3D:", None if part is None else round(part.volume, 2),
          "| souhrn:", w.summary.text().replace("\n", " / ")[:160])
    w.session.undo(); w._refresh()

    print("== K4a okno: hromadný posun komponenty s polohou '(D) + (E)'")
    src = json.loads((proj / "sestavy/krabicka_s_vickem.json").read_text(encoding="utf-8"))
    src["parameters"].update({"D": 3, "E": 2})
    for c in src["components"]:
        if c["id"] == "nozicka_1":
            c["placement"]["position"][0] = "(D) + (E)"
    f = proj / "sestavy/vyrazy.json"
    f.write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
    w.session.dirty = False
    assert w.open_assembly(f)
    pick(w, "nozicka_1")
    print("   move_button enabled:", w.move_button.isEnabled())
    w.move_edits[0].setText("1")
    attempt("apply_batch_move", w.apply_batch_move)

    print("== K4b okno: otevření souboru v cp1250")
    g = proj / "sestavy/cp1250.json"
    g.write_bytes((proj / "sestavy/krabicka_s_vickem.json").read_text(encoding="utf-8").encode("cp1250"))
    attempt("open_assembly(cp1250.json)", lambda: w.open_assembly(g))

    print("== K4c okno: session.rebuild() mimo _run (changeEvent při aktivaci okna)")
    sub = proj / "sestavy/pod.json"
    shutil.copy(proj / "sestavy/krabicka_s_vickem.json", sub)
    top = {"format": "skodacad", "version": 29, "kind": "assembly", "name": "Horní", "parameters": {},
           "components": [{"id": "pod", "name": "Pod", "source": {"path": "pod.json"},
                           "placement": {"position": [0, 0, 0], "rotation": [0, 0, 0]}}]}
    head = json.loads(sub.read_text(encoding="utf-8"))
    top["format"], top["version"] = head.get("format", "skodacad"), 29
    t = proj / "sestavy/horni.json"
    t.write_text(json.dumps(top, ensure_ascii=False), encoding="utf-8")
    w.session.dirty = False
    attempt("open_assembly(horni.json)", lambda: w.open_assembly(t))
    print("   stav podsestavy:", [(s.ids, s.state, s.reason) for s in w.session.result.statuses][:2])
    # podsestavu někdo ručně upraví na disku
    data = json.loads(sub.read_text(encoding="utf-8"))
    for c in data["components"]:
        if c["id"] == "vicko":
            c["placement"]["position"][2] = "round(H, 1)"
    sub.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    w.activateWindow(); app.processEvents()
    print("   isActiveWindow:", w.isActiveWindow(), "| computing:", w.computing, "| checking:", w.checking)
    hook.clear()
    try:
        w.changeEvent(QEvent(QEvent.Type.ActivationChange))
        print("   changeEvent přímo -> bez výjimky")
    except Exception as exc:
        print("   changeEvent přímo -> UNIKLA VÝJIMKA", type(exc).__name__ + ":", exc)
    try:
        QApplication.sendEvent(w, QEvent(QEvent.Type.ActivationChange)); app.processEvents()
        print("   přes Qt sendEvent -> sys.excepthook dostal:", hook)
    except Exception as exc:
        print("   přes Qt sendEvent -> UNIKLA VÝJIMKA", type(exc).__name__ + ":", str(exc)[:160])
    attempt("reload() (Načíst díly znovu, uvnitř _run)", w.reload)
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    import traceback
    try:
        main()
    except BaseException:
        traceback.print_exc()
