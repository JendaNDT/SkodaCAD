"""Jen čte tests/test_*.py a třídí je podle importu PySide6 na úrovni modulu."""
import ast
import sys
from pathlib import Path

root = Path(sys.argv[1])
rows = []
for path in sorted(root.glob("test_*.py")):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    first_qt = None          # první import PySide6 / shiboken6 na úrovni modulu
    first_gui = None         # první import skodacad.gui na úrovni modulu
    skips = []               # importorskip na úrovni modulu: (řádek, má exc_type)
    for node in tree.body:
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        for name in names:
            if (name.startswith("PySide6") or name.startswith("shiboken6")) and first_qt is None:
                first_qt = node.lineno
            if name.startswith("skodacad.gui") and first_gui is None:
                first_gui = node.lineno
        for sub in ast.walk(node) if isinstance(node, (ast.Expr, ast.Assign)) else []:
            if isinstance(sub, ast.Call) and getattr(sub.func, "attr", "") == "importorskip":
                has = any(k.arg == "exc_type" for k in sub.keywords)
                skips.append((sub.lineno, has))
    rows.append((path.name, first_qt, first_gui, skips))

direct_unguarded = []
guard_ok = []
guard_weak = []
for name, qt, gui, skips in rows:
    first_import = min([x for x in (qt, gui) if x is not None], default=None)
    first_skip = min((s[0] for s in skips), default=None)
    if skips and (first_import is None or first_skip < first_import):
        (guard_ok if all(s[1] for s in skips) else guard_weak).append((name, skips, qt, gui))
    elif first_import is not None:
        direct_unguarded.append((name, qt, gui, skips))

print("MODULOVÝ importorskip s exc_type (před importem Qt):", len(guard_ok))
for r in guard_ok:
    print("  ", r)
print("MODULOVÝ importorskip BEZ exc_type:", len(guard_weak))
for r in guard_weak:
    print("  ", r)
print("PŘÍMÝ import PySide6/skodacad.gui na úrovni modulu bez ochrany:", len(direct_unguarded))
for r in direct_unguarded:
    print("  ", r)
