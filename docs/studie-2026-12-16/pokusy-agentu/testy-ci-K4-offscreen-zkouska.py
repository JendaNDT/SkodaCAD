"""Pomocná zkouška k testy-ci-K4: je skutečný 3D prohlížeč v režimu offscreen „ready“?
(Měřič P8.3 čeká na window.viewer.ready; bez něj nativní měření nejde spustit.)"""
import os
import sys
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["SKODACAD_HOME"] = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home/testy-ci-K4"
sys.dont_write_bytecode = True

if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication

    from skodacad.gui.assembly_window import AssemblyWindow

    app = QApplication.instance() or QApplication([])
    window = AssemblyWindow(user_dir=Path(os.environ["SKODACAD_HOME"]))
    window.resize(1200, 800)
    window.show()
    deadline = time.monotonic() + 15
    while not window.viewer.ready and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    print("viewer.ready po 15 s v režimu offscreen:", window.viewer.ready)
    print("stav prohlížeče:", getattr(window.viewer, "error", None) or getattr(window.viewer, "_error", None))
    window.session.dirty = False
    window.close()
    app.processEvents()
