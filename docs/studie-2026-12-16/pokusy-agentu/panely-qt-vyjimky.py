"""Pomocný pokus: kam jde výjimka ze slotu v PySide6 této instalace (sys.excepthook × návrat
do volajícího Pythonu)? Čtyři způsoby vyvolání slotu."""
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.dont_write_bytecode = True
from PySide6 import __version__
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

app = QApplication([])
hook_calls = []
sys.excepthook = lambda kind, value, tb: hook_calls.append(f"{kind.__name__}: {value}")


def boom():
    raise RuntimeError("chyba ve slotu")


def case(label, run):
    hook_calls.clear()
    try:
        run()
        outcome = "volající pokračuje"
    except Exception as exc:  # noqa: BLE001
        outcome = f"výjimka se vrátila volajícímu: {exc!r}"
    print(f"{label}: {outcome}; sys.excepthook volán {len(hook_calls)}× {hook_calls}")


print("PySide6", __version__)
action = QAction("akce")
action.triggered.connect(lambda checked=False: boom())
button = QPushButton("tlačítko")
button.clicked.connect(lambda checked=False: boom())
button.show()

case("a) action.trigger() přímo z Pythonu", action.trigger)
case("b) QTest.mouseClick na tlačítko přímo z Pythonu",
     lambda: QTest.mouseClick(button, Qt.MouseButton.LeftButton))


def in_qwait():
    QTimer.singleShot(0, boom)
    QTest.qWait(100)


case("c) QTimer.singleShot(0, funkce) uvnitř QTest.qWait", in_qwait)


def trigger_in_qwait():
    QTimer.singleShot(0, action.trigger)
    QTest.qWait(100)


case("d) QTimer.singleShot(0, action.trigger) uvnitř QTest.qWait", trigger_in_qwait)


def click_in_exec():
    QTimer.singleShot(0, lambda: QTest.mouseClick(button, Qt.MouseButton.LeftButton))
    QTimer.singleShot(300, app.quit)
    app.exec()


case("e) klik na tlačítko uvnitř app.exec() (jako v aplikaci)", click_in_exec)


def trigger_in_exec():
    QTimer.singleShot(0, action.trigger)
    QTimer.singleShot(300, app.quit)
    app.exec()


case("f) action.trigger přes časovač uvnitř app.exec()", trigger_in_exec)


def func_in_exec():
    QTimer.singleShot(0, boom)
    QTimer.singleShot(300, app.quit)
    app.exec()


case("g) QTimer.singleShot(0, funkce) uvnitř app.exec()", func_in_exec)
