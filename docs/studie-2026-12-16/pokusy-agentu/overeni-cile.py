"""Staticky (AST, bez importu) ověří, že cíle profile_p8 existují ve zdrojích."""
import ast
import sys
from pathlib import Path

src = Path(sys.argv[1])
targets = [
    ("assembly_session.py", "AssemblySession", "open"),
    ("assembly_session.py", "AssemblySession", "preview_parameters"),
    ("gui/assembly_window.py", "AssemblyWindow", "_fill_tree"),
    ("gui/assembly_window.py", "AssemblyWindow", "_refresh_tree_visibility"),
    ("gui/assembly_window.py", "AssemblyWindow", "_refresh"),
    ("gui/assembly_window.py", "AssemblyWindow", "_show_visible"),
    ("gui/assembly_window.py", "AssemblyWindow", "_exec_dialog"),
    ("gui/assembly_window.py", "AssemblyWindow", "_exec_parameter_preview"),
    ("gui/assembly_parameters.py", "AssemblyParametersDialog", "__init__"),
    ("gui/assembly_parameters.py", "AssemblyParametersDialog", "_refresh_usage"),
    ("gui/assembly_parameters.py", None, "parameter_usage"),
    ("gui/assembly_parameter_preview.py", "AssemblyParameterPreviewDialog", "__init__"),
    ("gui/assembly_parameter_preview.py", None, "placement_changes"),
    ("gui/assembly_parameter_preview.py", "AssemblyParameterPreviewDialog", "_show_model"),
    ("assembly_build.py", "AssemblyResult", "compound"),
    ("assembly_session.py", None, "_source_hashes"),
    ("assembly_build.py", None, "read_source"),
    ("assembly_build.py", None, "locate"),
    ("assembly_build.py", None, "_build_level"),
    ("gui/viewer.py", "OccViewer", "show_part"),
    ("gui/viewer.py", "OccViewer", "_initialize"),
    ("gui/viewer.py", "OccViewer", "_open_view"),
    ("gui/viewer.py", "OccViewer", "_redraw"),
    ("gui/viewer.py", "OccViewer", "highlight"),
    ("rebuild.py", None, "_run_feature"),
    ("rebuild.py", None, "inspect_volume"),
    ("features.py", None, "inspect_volume"),
    ("features.py", None, "extrude"),
    ("features.py", "BuildContext", "apply"),
    ("features.py", "BuildContext", "_fork_for_feature"),
    ("features.py", "BuildContext", "_accept_feature"),
    ("worker.py", None, "_shape_bytes"),
    ("worker.py", None, "_shape_from"),
]
ok = 0
for file, cls, name in targets:
    tree = ast.parse((src / file).read_text(encoding="utf-8"))
    scope = tree.body
    if cls:
        found = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls]
        scope = found[0].body if found else []
    names = set()
    for node in scope:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            names.add(node.name)
        elif isinstance(node, ast.ImportFrom | ast.Import):
            names.update(a.asname or a.name for a in node.names)
        elif isinstance(node, ast.Assign):
            names.update(t.id for t in node.targets if isinstance(t, ast.Name))
    hit = name in names
    ok += hit
    print("OK  " if hit else "CHYBÍ", file, cls or "(modul)", name)
print(ok, "z", len(targets))
