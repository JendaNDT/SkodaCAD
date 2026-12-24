"""Pokusy panely-K2/K3/K5/K6, prohlizec-selftest-K5, dokumentace-K6 (offscreen, náhradní prohlížeč)."""
import json, os, sys, tempfile, time
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
S = Path("/tmp/claude-0/s/881969570313/scratchpad"); sys.path.insert(0, str(S / "pokusy"))
import okno_spolecne as sp
from PySide6.QtCore import QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QLineEdit, QMessageBox
from skodacad.gui.main_window import MainWindow
app = QApplication.instance() or QApplication([])
EX = sp.EXAMPLES
def window(name): 
    w = MainWindow(viewer_factory=sp.fake_viewer(), examples_dir=EX, user_dir=sp.profile(name)); w.show(); return w
MainWindow._exec_dialog = lambda self, d: (d.accept(), d.result())[1]
print("== panely-K2: OK beze změny u ověřené studie")
w = window("p-k2"); w.open_model(EX / "ndt/deska.json", template=True); s = w.session
import inspect
name = next(n for n in dir(s) if n.startswith("verify_ndt"))
print("metoda ověření:", name, inspect.signature(getattr(s, name)))
s.set_ndt_device("s1", s.ndt_probe("s1"))
try: getattr(s, name)("s1", "J. N.")
except TypeError: getattr(s, name)("s1")
s.dirty = False; before = json.dumps(s.ndt_study("s1"), sort_keys=True); n = len(s._undo)
print("verified před:", s.ndt_study("s1").get("verified"))
w.ndt_panel.select(s.ndt_study("s1")["id"]) if hasattr(w.ndt_panel, "select") else None
print("aktuální studie:", w.ndt_panel.current_id())
edit = next(n for n in ("edit_probe", "edit_device", "probe_settings", "set_probe") if hasattr(w.ndt_panel, n))
getattr(w.ndt_panel, edit)()
print("po OK beze změny – verified:", s.ndt_study("s1").get("verified"), "| kroků Zpět +", len(s._undo) - n, "| neuloženo:", s.dirty)
print("== panely-K3: zaokrouhlení a rozsah")
from skodacad.gui import pt_dialog, mt_dialog, rt_dialog
from skodacad.gui.design_panel import _values
from skodacad.ndt.design import Design
print("PT 1234.567 →", pt_dialog._text(1234.567), "| RT →", rt_dialog._text(1234.567), "| PT 0.1234567 →", pt_dialog._text(0.1234567))
d = Design.from_dict({"study": "s2", "parameters": [{"name": "a", "from": 40, "to": 105, "step": 20}]}); print("jádro 40:105:20 →", d.parameters[0].values if hasattr(d, "parameters") else d)
try: print("dialog →", _values("40:105:20"))
except Exception as e: print("dialog →", type(e).__name__, e)
print("== panely-K5: Enter v poli jen pro čtení")
w = window("p-k5"); w.open_model(EX / "promenne_zaobleni.json", template=True); w.tree.setCurrentItem(w.tree.topLevelItem(2))
app.processEvents(); form = w.feature_editor.form; print("prvek v kartě:", w.feature_editor.feature_id)
fields = [e for e in form.findChildren(QLineEdit) if e.isReadOnly()]
n = len(w.session._undo); before = json.dumps(w.session.feature("zaobleni"), sort_keys=True)
hits = []
for e in fields: e.editingFinished.connect(lambda: hits.append(1))
for e in fields[:3]: e.setFocus(); QTest.keyClick(e, Qt.Key.Key_Return); app.processEvents()
print("polí jen pro čtení:", len(fields), "| editingFinished:", len(hits), "| kroků Zpět +", len(w.session._undo) - n, "| záznam změněn:", before != json.dumps(w.session.feature("zaobleni"), sort_keys=True))
print("== prohlizec-selftest-K5: trvalá chyba v _poll")
opened = []
def handler(k, v, t):
    opened.append(1)
    if len(opened) < 12: 
        box = QMessageBox(); box.setText(str(v)); QTimer.singleShot(1500, box.reject); box.exec()
sys.excepthook = handler
w.session.poll = lambda: (_ for _ in ()).throw(RuntimeError("pokus"))
QTest.qWait(1200); print("hlášení otevřených za 1,2 s:", len(opened)); del w.session.poll
QTest.qWait(1600)
print("== dokumentace-K6: přerušený zápis nastavení")
from skodacad.assistant import AssistantSettings
p = Path(tempfile.mkdtemp(dir=S / "pokusy2")) / "nastaveni.json"; p.write_text('{"jine": {"x": 1}, "ai": {"api_k', encoding="utf-8")
AssistantSettings().save(p); print("položka „jine“ po uložení nad poškozeným souborem:", "jine" in json.loads(p.read_text()))
