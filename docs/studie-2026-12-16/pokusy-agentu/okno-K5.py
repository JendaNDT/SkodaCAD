"""Pokus okno-K5: zavření hlavního okna s neuloženým dílem a otevřenými sestavami.

Skutečné hlavní okno (offscreen, náhradní prohlížeč). Sestavy se otevírají z KOPIE ukázky
v pokusné složce. Dotaz „Neuložené změny“ (QMessageBox.question) je nahrazen záznamem
a předem danou odpovědí – jinak by pokus čekal na kliknutí.
"""
import shutil
import sys

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402


def main():
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication, QMessageBox
    from shiboken6 import isValid

    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    project = s.POKUSY / "okno-K5-projekt"
    if project.exists():
        shutil.rmtree(project)  # jen vlastní pokusná kopie
    shutil.copytree(s.EXAMPLES / "sestavy", project / "sestavy")
    shutil.copy(s.EXAMPLES / "krabicka.json", project / "krabicka.json")

    asked = []
    answers = []

    def question(parent, title, text, *args, **kwargs):
        answer = answers.pop(0) if answers else QMessageBox.StandardButton.Cancel
        asked.append((type(parent).__name__, title, text, answer.name))
        return answer

    QMessageBox.question = staticmethod(question)  # jen v tomto procesu pokusu

    def flush():
        for _ in range(3):
            app.processEvents()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()

    def state(window):
        if not isValid(window):
            return "okno ZRUŠENO (objekt už neexistuje)"
        return f"okno {'vidět' if window.isVisible() else 'SKRYTÉ/zavřené'}"

    def trial(label, dirty_assembly, replies):
        print(f"\n=== {label}")
        w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                       user_dir=s.profile("okno-K5"))
        w.show()
        assert w.open_model(s.EXAMPLES / "priruba.json", template=True)
        w.model_tabs.select("parameters")
        field = w._param_fields["D"]
        field.setText("210")
        field.editingFinished.emit()  # skutečná neuložená změna dílu
        a1 = w.open_assembly(project / "sestavy" / "krabicka_s_vickem.json")
        a2 = w.open_assembly(project / "sestavy" / "deska_se_sroubem.json")
        flush()
        if dirty_assembly:
            first = a2.session.assembly.components[0].id
            a2.session.rename(first, "Deska – pokus")  # neuložená změna sestavy
        print(f"před zavřením: díl neuložený={w.session.dirty} (D={w.session.document.parameters['D']}),"
              f" sestav otevřeno {len(w.assembly_windows)}: "
              f"„{a1.windowTitle()}“ neuložená={a1.session.dirty}; "
              f"„{a2.windowTitle()}“ neuložená={a2.session.dirty}")
        asked.clear()
        answers[:] = replies
        closed = w.close()  # stejné jako křížek okna / Soubor → Konec
        flush()
        print(f"w.close() vrátilo {closed}; hlavní okno: {state(w)}, díl stále neuložený="
              f"{w.session.dirty}, D={w.session.document.parameters['D']}")
        print("položené dotazy v pořadí:")
        for parent, title, text, answer in asked:
            print(f"   [{parent}] {title}: {text} → odpověď {answer}")
        if not asked:
            print("   (žádný)")
        print(f"sestava 1: {state(a1)}; sestava 2: {state(a2)}; "
              f"hlavní okno eviduje sestav: {len(w.assembly_windows)}")
        # úklid pokusu
        for window in (a1, a2):
            if isValid(window):
                window.session.dirty = False
                window.close()
        w.session.dirty = False
        w.close()
        flush()

    cancel, discard = QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Discard
    trial("1) sestavy beze změn, u dílu uživatel zvolí Zrušit", False, [cancel])
    trial("2) jedna sestava neuložená: u sestavy Zahodit, u dílu Zrušit", True, [discard, cancel])
    trial("3) jedna sestava neuložená: u sestavy Zrušit (díl se už neptá)", True, [cancel])


if __name__ == "__main__":
    main()
