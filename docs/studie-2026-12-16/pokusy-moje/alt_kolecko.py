"""Pokus: dojde při Alt + kolečko k natočení sondy ve 3D prohlížeči? (Linux/X11 pod Xvfb)

Posílá skutečné události X serveru (rozšíření XTest) do skutečného okna prohlížeče:
  1) kolečko bez Alt, režim „Jezdit sondou myší“ vypnutý  -> čeká se přiblížení, žádný signál
  2) Alt + kolečko                                         -> mělo by vyslat probe_rotated
  3) režim „Jezdit sondou myší“ zapnutý + kolečko bez Alt -> kontrola, že pokus události doručí
Zapisuje i to, co Qt skutečně doručilo (modifikátory, angleDelta). Repozitář nemění.
"""
import ctypes
import sys

from build123d import Box, Pos
from PySide6.QtCore import QDeadlineTimer, QEvent, QObject, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from skodacad.gui.viewer import OccViewer

x11 = ctypes.CDLL("libX11.so.6")
xtst = ctypes.CDLL("libXtst.so.6")
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
x11.XKeysymToKeycode.restype = ctypes.c_ubyte
x11.XFlush.argtypes = [ctypes.c_void_p]
x11.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
xtst.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_ulong]
xtst.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
xtst.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]

app = QApplication(sys.argv)
print("platforma Qt:", app.platformName(), flush=True)
display = x11.XOpenDisplay(None)
assert display, "X server není dostupný"
ALT = x11.XKeysymToKeycode(display, 0xFFE9)  # Alt_L
print("kód klávesy Alt_L:", ALT, flush=True)

viewer = OccViewer()
viewer.resize(800, 600)
viewer.move(0, 0)
viewer.show()
deadline = QDeadlineTimer(8000)
while not viewer.ready and not viewer.error and not deadline.hasExpired():
    QTest.qWait(10)
assert viewer.ready, viewer.error
viewer.show_part(Box(60, 40, 20), fit=True)
viewer.show_probe(Pos(0, 0, 20) * Box(20, 10, 10), "ok", (0, 0, 20), (20, 0, 20), "sonda")
QTest.qWait(300)
assert viewer._probe_objects, "sonda se nenakreslila"

seen = []


class Spy(QObject):
    def eventFilter(self, obj, event):  # noqa: N802 – jméno z Qt
        if event.type() == QEvent.Type.Wheel:
            seen.append((obj.metaObject().className(), event.modifiers().name
                         if hasattr(event.modifiers(), "name") else str(event.modifiers()),
                         (event.angleDelta().x(), event.angleDelta().y())))
        return False


spy = Spy()
app.installEventFilter(spy)
rotated = []
viewer.probe_rotated.connect(rotated.append)

center = viewer._surface.mapToGlobal(QPoint(viewer._surface.width() // 2,
                                             viewer._surface.height() // 2))
xtst.XTestFakeMotionEvent(display, -1, center.x(), center.y(), 0)
x11.XSync(display, 0)
QTest.qWait(200)


def wheel(alt: bool) -> None:
    if alt:
        xtst.XTestFakeKeyEvent(display, ALT, 1, 0)
        x11.XSync(display, 0)
        QTest.qWait(100)
    xtst.XTestFakeButtonEvent(display, 4, 1, 0)
    xtst.XTestFakeButtonEvent(display, 4, 0, 0)
    x11.XSync(display, 0)
    QTest.qWait(300)
    if alt:
        xtst.XTestFakeKeyEvent(display, ALT, 0, 0)
        x11.XSync(display, 0)
        QTest.qWait(100)


def scale() -> float:
    return viewer._view.Scale()


def step(title: str, alt: bool, drag: bool) -> None:
    viewer.probe_drag_enabled = drag
    seen.clear()
    rotated.clear()
    before = scale()
    wheel(alt)
    after = scale()
    events = [e for e in seen if e[0] != "QWidgetWindow"] or seen
    print(f"{title}: doručeno Qt = {events[:2]} | signál natočení sondy = {rotated} | "
          f"měřítko pohledu {before:.4f} -> {after:.4f} "
          f"({'přiblíženo' if abs(after - before) > 1e-9 else 'beze změny'})", flush=True)


step("1) kolečko bez Alt, jízda sondou vypnutá", alt=False, drag=False)
step("2) Alt + kolečko, jízda sondou vypnutá   ", alt=True, drag=False)
step("3) kolečko bez Alt, jízda sondou zapnutá ", alt=False, drag=True)
step("4) Alt + kolečko, jízda sondou zapnutá   ", alt=True, drag=True)
viewer.close()
