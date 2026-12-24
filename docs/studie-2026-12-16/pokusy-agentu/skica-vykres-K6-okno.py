"""Pokus skica-vykres-K6 (okno): zapnutý řez a otevření jiného modelu v hlavním okně.

Okno offscreen s náhradním 3D prohlížečem (tests/test_gui.py, jen čtení). Náhradní
prohlížeč si pamatuje všechny zobrazené díly – skutečný drží jen tvar OCCT, proto mu
seznam po každém kroku vyprázdním (jinak by starý díl nikdy neuvolnil paměť).

Argument 1: "pozadi" = se skutečným pomocným procesem (jako aplikace), jinak bez něj.
Argument 2: počet opakování.
"""

import os
import sys
import time
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
REPO = Path("/home/user/SkodaCAD")
sys.path.insert(0, str(REPO / "tests"))
sys.path.insert(0, str(HERE))


def main() -> None:
    background = len(sys.argv) > 1 and sys.argv[1] == "pozadi"
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    import importlib

    from PySide6.QtWidgets import QApplication, QMessageBox

    from test_gui import FakeViewer

    from skodacad.gui.main_window import MainWindow
    from skodacad.section import cut as cut_section
    from skodacad.worker import BackgroundRebuilder

    k6 = importlib.import_module("skica-vykres-K6")  # jen kvůli box_model (zapisuje do scratchpadu)
    pairs = {
        "deska se 3 dírami -> deska": (k6.box_model("O1-a", 40, 30, 20, extra=3),
                                         k6.box_model("O1-b", 80, 50, 10)),
        "deska -> deska se 3 dírami": (k6.box_model("O2-a", 80, 50, 10),
                                         k6.box_model("O2-b", 40, 30, 20, extra=3)),
        "stejná stavba, jiné rozměry": (k6.box_model("O3-a", 80, 50, 10),
                                         k6.box_model("O3-b", 30, 30, 30)),
    }

    qt = QApplication.instance() or QApplication([])
    boxes = []
    for name in ("critical", "warning", "information"):
        setattr(QMessageBox, name, staticmethod(
            lambda _p, title, text, *a, _n=name, **k: boxes.append((_n, title, text))
            or QMessageBox.StandardButton.Ok))
    runner = BackgroundRebuilder() if background else None
    user = HERE / "home" / "k6-okno"
    user.mkdir(parents=True, exist_ok=True)
    window = MainWindow(viewer_factory=FakeViewer, examples_dir=REPO / "examples",
                        user_dir=user, runner=runner)

    def settle() -> None:
        started = time.monotonic()
        while window.session.computing and time.monotonic() - started < 60:
            qt.processEvents()
            time.sleep(0.005)
        for _ in range(5):
            qt.processEvents()

    def open_model(path: Path) -> None:
        window.session.dirty = False  # bez dotazu na uložení
        assert window.open_model(path), boxes
        settle()

    print(f"režim: {'s pomocným procesem (jako aplikace)' if background else 'bez pomocného procesu'}")
    try:
        window.show()
        first_report = True
        for label, (first, second) in pairs.items():
            same_id = wrong = stale = 0
            example = ""
            for _ in range(trials):
                if window.session.section_settings is not None:
                    window.section_action.trigger()  # vypnout řez z minulého kola
                    qt.processEvents()
                open_model(first)
                window.section_action.trigger()  # uživatel zapne řez (výchozí kolmo na Y)
                qt.processEvents()
                window.viewer.parts.clear()
                old_id = id(window.session.result.part)
                old_volume = window.session.section.part.volume
                settings = window.session.section_settings

                open_model(second)
                shown = window.viewer.parts[-1][0] if window.viewer.parts else None
                new_part = window.session.result.part
                expected = cut_section(new_part, window.session.section_plane).part.volume
                shown_volume = shown.volume if shown is not None else float("nan")
                if first_report:
                    first_report = False
                    print(f"   po otevření druhého modelu: tlačítko Řez zapnuté="
                          f"{window.section_action.isChecked()}, nastavení řezu stejné="
                          f"{window.session.section_settings == settings} "
                          f"({window.session.section_settings}); celý nový díl "
                          f"{new_part.volume:.1f} mm3, okno ukazuje {shown_volume:.1f} mm3")
                if id(new_part) == old_id:
                    same_id += 1
                if abs(shown_volume - expected) > 1e-6:
                    wrong += 1
                    if abs(shown_volume - old_volume) < 1e-6:
                        stale += 1
                    if not example:
                        example = (f"okno po otevření ukazuje díl o objemu {shown_volume:.1f} mm3; "
                                   f"správný řez nového dílu {expected:.1f} mm3; řez starého "
                                   f"dílu {old_volume:.1f} mm3; celý nový díl "
                                   f"{new_part.volume:.1f} mm3")
                del shown, new_part
                window.viewer.parts.clear()
            print(f"{label}: pokusů {trials}, stejné id {same_id}x, okno ukázalo špatný řez "
                  f"{wrong}x (z toho řez starého dílu {stale}x)")
            if example:
                print("   příklad:", example)
        print("okna s chybou:", boxes)
    finally:
        window.session.dirty = False
        window.close()
        if runner is not None:
            runner.close()


if __name__ == "__main__":
    main()
