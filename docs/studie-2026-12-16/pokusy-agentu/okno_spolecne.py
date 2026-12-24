"""Společná příprava pokusů dávky „okno“ (jen čtení repozitáře, nic se do něj nezapisuje)."""
import os
import sys
from pathlib import Path

POKUSY = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
HOME = POKUSY / "home"
REPO = Path("/home/user/SkodaCAD")
EXAMPLES = REPO / "examples"

sys.dont_write_bytecode = True
os.environ["SKODACAD_HOME"] = str(HOME)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.pop("ANTHROPIC_API_KEY", None)  # žádné volání API
HOME.mkdir(parents=True, exist_ok=True)


def profile(name: str) -> Path:
    """Vlastní podsložka profilu pokusu (uvnitř SKODACAD_HOME), ať se pokusy neovlivňují."""
    path = HOME / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def fake_viewer():
    """Náhradní prohlížeč z testů projektu (tests/test_gui.py), jen import."""
    tests = str(REPO / "tests")
    if tests not in sys.path:
        sys.path.insert(0, tests)
    from test_gui import FakeViewer
    return FakeViewer


def luminance(color) -> float:
    def lin(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(color.red()) + 0.7152 * lin(color.green()) + 0.0722 * lin(color.blue())


def contrast(a, b) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)
