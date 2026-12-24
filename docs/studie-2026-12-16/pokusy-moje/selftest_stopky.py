"""Diagnostika mimo repozitář: celý self-test beze změny, jen se stopkami na start
3D náhledu parametrů sestavy. Režim "trpelivy" navíc nahradí pevné čekání 150 ms
čekáním na ready (nejvýš 5 s). Nic v repozitáři nemění.

Použití: python selftest_stopky.py <zprava.txt> [puvodni|trpelivy]

Pozor: všechno musí být pod ``if __name__ == "__main__"`` – self-test spouští pomocný
proces (spawn), který hlavní skript načítá znovu.
"""
import sys
import time
from pathlib import Path


def main() -> int:
    from PySide6 import QtTest
    from PySide6.QtWidgets import QApplication

    from skodacad.gui import app as appmod
    from skodacad.gui import assembly_parameter_preview as prev

    report = Path(sys.argv[1])
    mode = sys.argv[2] if len(sys.argv) > 2 else "puvodni"

    records = []  # jeden záznam na každé otevření náhledu
    by_id = {}
    dialog_class = prev.AssemblyParameterPreviewDialog
    orig_show = dialog_class.showEvent
    orig_init = dialog_class._initial_display
    orig_done = dialog_class.done

    def show_event(self, event):
        if id(self) not in by_id:
            by_id[id(self)] = {"t0": time.perf_counter(), "ready_ms": None, "shown_ms": None,
                               "closed_ms": None, "ready_at_close": None}
            records.append(by_id[id(self)])
        orig_show(self, event)

    def initial_display(self):
        rec = by_id.get(id(self))
        if rec and rec["ready_ms"] is None and getattr(self.viewer, "ready", False):
            rec["ready_ms"] = round((time.perf_counter() - rec["t0"]) * 1000)
        was = self._displayed
        orig_init(self)
        if rec and not was and self._displayed:
            rec["shown_ms"] = round((time.perf_counter() - rec["t0"]) * 1000)

    def done(self, code):
        rec = by_id.get(id(self))
        if rec and rec["closed_ms"] is None:
            rec["closed_ms"] = round((time.perf_counter() - rec["t0"]) * 1000)
            rec["ready_at_close"] = bool(getattr(self.viewer, "ready", False))
        orig_done(self, code)

    dialog_class.showEvent = show_event
    dialog_class._initial_display = initial_display
    dialog_class.done = done

    waits = []
    if mode == "trpelivy":
        real_qtest = QtTest.QTest
        real_wait = real_qtest.qWait

        def patient_wait(ms):
            dialog = QApplication.activeModalWidget()
            if ms == 150 and isinstance(dialog, dialog_class):
                start = time.perf_counter()
                real_wait(150)
                while (not (dialog.viewer.ready and dialog.viewer._ais is not None)
                       and time.perf_counter() - start < 5):
                    real_wait(10)
                waits.append(round((time.perf_counter() - start) * 1000))
                return
            real_wait(ms)

        class PatientQTest(real_qtest):
            qWait = staticmethod(patient_wait)

        QtTest.QTest = PatientQTest

    start = time.perf_counter()
    code = appmod.run_self_test(report)
    text = report.read_text(encoding="utf-8")
    rows = text.splitlines()
    print(f"REŽIM {mode}: návratový kód {code}, {rows[-1]}, "
          f"trvalo {time.perf_counter() - start:.0f} s")
    print("řádků ✓:", sum(r.startswith("✓") for r in rows),
          "| řádků ✕:", sum(r.startswith("✕") for r in rows),
          "| řádků !:", sum(r.startswith("!") for r in rows))
    for r in rows:
        if r.startswith("✕") or r.startswith("!"):
            print("   ", r[:160])
    for i, rec in enumerate(records, 1):
        print(f"  náhled {i}: 3D ready po {rec['ready_ms']} ms, nakresleno po "
              f"{rec['shown_ms']} ms, zavřeno po {rec['closed_ms']} ms "
              f"(ready při zavření: {rec['ready_at_close']})")
    print("čekání testu [ms]:", waits)
    return code


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    sys.exit(main())
