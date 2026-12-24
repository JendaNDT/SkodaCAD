"""prohlizec-selftest-K5 (časovač s pomocným procesem), panely-K4 (závod v shutdown), panely-K1 (doba náhledu), panely-K6."""
import os, sys, time
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
S = Path("/tmp/claude-0/s/881969570313/scratchpad"); sys.path.insert(0, str(S / "pokusy"))
import okno_spolecne as sp
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from skodacad.gui.main_window import MainWindow
app = QApplication.instance() or QApplication([])
w = MainWindow(viewer_factory=sp.fake_viewer(), examples_dir=sp.EXAMPLES, user_dir=sp.profile("p2")); w.show()
w.open_model(sp.EXAMPLES / "ndt/deska.json", template=True)
print("== prohlizec-selftest-K5"); depth = [0, 0, 0]  # aktuální, nejvíc, celkem
def handler(k, v, t):
    depth[0] += 1; depth[1] = max(depth[1], depth[0]); depth[2] += 1
    if depth[0] < 10:
        box = QMessageBox(); box.setText(str(v)); QTimer.singleShot(2000, box.reject); box.exec()
    depth[0] -= 1
sys.excepthook = handler
real = w.session.poll; w.session.poll = lambda: (_ for _ in ()).throw(RuntimeError("pokus"))
w._poll_timer.start(50); QTest.qWait(800); w._poll_timer.stop()
print("po 0,8 s: otevřeno najednou", depth[1], "dialogů, hlášení celkem", depth[2]); w.session.poll = real; QTest.qWait(2300)
sys.excepthook = sys.__excepthook__
print("== panely-K4: _finished doručené uvnitř shutdown")
panel = w.assistant_panel
class Fake:
    def isRunning(self): return True
    def wait(self, *a): return True
    def deleteLater(self): pass
panel._worker = Fake(); w.session.begin_group(); QTimer.singleShot(0, lambda: panel._finished("hotovo", ""))
try: panel.shutdown(); print("shutdown proběhl")
except AttributeError as e: print("AttributeError:", e)
print("== panely-K6: plán bez přiložené sondy")
errors = []; w._error = lambda *a: errors.append(a)
w.ndt_panel.select("s1") if hasattr(w.ndt_panel, "select") else None
print("tlačítko Sestavit dostupné bez přiložení:", {a.text(): a.isEnabled() for a in w.ndt_panel.findChildren(type(w.section_action)) if "lán" in a.text()})
try: w.ndt_panel.start_plan(); print("start_plan bez výjimky, česká hláška:", errors)
except Exception as e: print("start_plan:", type(e).__name__, e)
