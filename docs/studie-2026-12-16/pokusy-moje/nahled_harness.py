"""Diagnostika mimo repozitář: jen scénáře sestavy s vazbami ze self-testu.

Režim "puvodni"  – self-test beze změny, jen měří, kdy se náhled nakreslil.
Režim "trpelivy" – pevné čekání 150 ms nahradí čekáním na ready (nejvýš 5 s),
                   aby šlo změřit, jak dlouho 3D náhled na tomto stroji startuje.
Nic v repozitáři nemění.
"""
import sys
import time

from PySide6 import QtTest
from PySide6.QtWidgets import QApplication

mode = sys.argv[1] if len(sys.argv) > 1 else "puvodni"

from skodacad.gui import app as appmod  # noqa: E402
from skodacad.gui import assembly_parameter_preview as prev  # noqa: E402
from skodacad.gui.favorite_commands import FavoriteStore  # noqa: E402
from skodacad.gui.main_window import MainWindow  # noqa: E402

shown_at = {}
ready_ms = []
orig_show = prev.AssemblyParameterPreviewDialog.showEvent
orig_init = prev.AssemblyParameterPreviewDialog._initial_display


def show_event(self, event):
    shown_at.setdefault(id(self), time.perf_counter())
    orig_show(self, event)


def initial_display(self):
    was = self._displayed
    orig_init(self)
    if not was and self._displayed:
        ready_ms.append(round((time.perf_counter() - shown_at[id(self)]) * 1000))


prev.AssemblyParameterPreviewDialog.showEvent = show_event
prev.AssemblyParameterPreviewDialog._initial_display = initial_display

waits = []
if mode == "trpelivy":
    RealQTest = QtTest.QTest
    real_wait = RealQTest.qWait

    def patient_wait(ms):
        dialog = QApplication.activeModalWidget()
        if ms == 150 and isinstance(dialog, prev.AssemblyParameterPreviewDialog):
            start = time.perf_counter()
            real_wait(150)
            while (not (dialog.viewer.ready and dialog.viewer._ais is not None)
                   and time.perf_counter() - start < 5):
                real_wait(10)
            waits.append(round((time.perf_counter() - start) * 1000))
            return
        real_wait(ms)

    class PatientQTest(RealQTest):
        qWait = staticmethod(patient_wait)

    QtTest.QTest = PatientQTest

qapp = QApplication.instance() or QApplication(["skodacad-gui"])
window = MainWindow(examples_dir=appmod.examples_dir(), user_dir=appmod.user_dir(),
                    favorite_store=FavoriteStore())
window.resize(900, 600)
window.show()
for _ in range(20):
    qapp.processEvents()
folder = appmod.examples_dir()
window.open_model(sorted(folder.glob("*.json"))[-1], template=True)
qapp.processEvents()
lines = []
start = time.perf_counter()
ok = appmod._self_test_constraints(window, lines, folder)
print(f"REŽIM {mode}: {'OK' if ok else 'CHYBA'} za {time.perf_counter() - start:.1f} s; "
      f"náhled nakreslen po [ms]: {ready_ms}; čekání testu [ms]: {waits}; "
      f"OpenGL: {window.viewer.graphics_info()}")
for line in lines:
    mark = line[:1]
    print("  ", mark, line[2:90].splitlines()[0])
window.session.dirty = False
window.close()
