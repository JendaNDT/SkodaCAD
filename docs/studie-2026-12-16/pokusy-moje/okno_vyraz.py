"""Co udělá okno, když do pole parametru napíšu výraz round(18.26, 1) – přes skutečný signál Qt."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

def main() -> int:
    from pathlib import Path
    from PySide6.QtWidgets import QApplication, QMessageBox
    from PySide6.QtTest import QTest
    app = QApplication.instance() or QApplication(sys.argv[:1])
    from skodacad.gui import app as appmod
    from skodacad.gui.main_window import MainWindow
    shown = []
    QMessageBox.critical = staticmethod(lambda parent, title, text, *a, **k: shown.append(("critical", title, text)))
    QMessageBox.warning = staticmethod(lambda parent, title, text, *a, **k: shown.append(("warning", title, text)))
    appmod._install_error_handler(Path(os.environ["SKODACAD_HOME"]) / "skodacad.log")
    window = MainWindow()
    window.show()
    window.open_model(Path("/home/user/SkodaCAD/examples/priruba.json"))
    for _ in range(200):
        QTest.qWait(20)
        if window.session.result is not None and not window.session.computing:
            break
    field = window._param_fields["t"]
    print("před:", field.text(), "| model ok:", window.session.result.ok)
    for text in ("round(18.26, 1)", "sqrt(1, 2)", "1/0", "18"):
        shown.clear()
        field.setText(text)
        field.editingFinished.emit()
        QTest.qWait(200)
        print(f"zadáno {text!r}: dialogy={shown} | stavový řádek={window.statusBar().currentMessage()[:90]!r} | "
              f"bublina={field.toolTip()[:70]!r} | parametr v modelu={window.session.document.parameters['t']!r}")
    window.close()
    return 0

if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    sys.exit(main())
