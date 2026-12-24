"""Pomocný výpis: klíče oblíbených příkazů a jejich popisky (příprava pokusu okno-K2)."""
import sys

sys.path.insert(0, "/tmp/claude-0/s/881969570313/scratchpad/pokusy")
import okno_spolecne as s  # noqa: E402


def main():
    from PySide6.QtWidgets import QApplication

    from skodacad.gui.command_search import plain_label
    from skodacad.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow(viewer_factory=s.fake_viewer(), examples_dir=s.EXAMPLES,
                   user_dir=s.profile("okno-K2-klice"))
    w.resize(960, 600)
    w.show()
    app.processEvents()
    rows = []
    for key, command in w.favorite_bar.commands.items():
        action = command.action
        rows.append((len(plain_label(action.text())), key, plain_label(action.text()),
                     not action.icon().isNull()))
    rows.sort()
    print("počet příkazů v katalogu:", len(rows))
    for length, key, label, icon in rows:
        print(f"{length:3d}  {'ikona' if icon else '     '}  {key:55s} {label}")
    w.session.dirty = False
    w.close()


if __name__ == "__main__":
    main()
