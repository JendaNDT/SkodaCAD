"""Pokus testy-ci-K3: jde sada testů spustit bez Qt?

Repozitář se jen čte. Chybějící Qt se napodobí zásuvným modulem pytest ve scratchpadu
(testy-ci-K3-blok/testy_ci_k3_blok.py), který v paměti procesu odmítne import PySide6.

Kroky (každý zvlášť, kvůli limitu času):
  scitani            – rozbor zdrojů testů (AST): importy PySide6 na úrovni modulu, importorskip
  vyber REZIM        – skutečný běh pytest nad malým výběrem (test jádra + testy okna)
  sber REZIM         – jen sběr (--collect-only, žádný test se nespustí) nad celou složkou tests
REZIM: chybi | knihovny | nic (bez zásahu = kontrola)
"""
import ast
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path("/home/user/SkodaCAD")
POKUSY = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
BLOK = POKUSY / "testy-ci-K3-blok"
PYTHON = str(REPO / ".venv/bin/python")


def scitani():
    direct, skip_calls = [], []
    for path in sorted((REPO / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        module_skip = None   # řádek prvního importorskip na úrovni modulu
        module_import = None  # řádek prvního importu PySide6 na úrovni modulu
        for node in tree.body:
            for sub in ast.walk(node) if not isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else []:
                if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute)
                        and sub.func.attr == "importorskip" and module_skip is None):
                    module_skip = sub.lineno
            if isinstance(node, ast.Import) and any(
                    a.name.split(".")[0] in ("PySide6", "shiboken6") for a in node.names):
                module_import = module_import or node.lineno
            if (isinstance(node, ast.ImportFrom) and node.module
                    and node.module.split(".")[0] in ("PySide6", "shiboken6")):
                module_import = module_import or node.lineno
        if module_import is not None and (module_skip is None or module_skip > module_import):
            direct.append((path.name, module_import))
        for sub in ast.walk(tree):
            if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == "importorskip"):
                has_exc = any(k.arg == "exc_type" for k in sub.keywords)
                target = sub.args[0].value if sub.args and isinstance(
                    sub.args[0], ast.Constant) else "?"
                skip_calls.append((path.name, sub.lineno, target, has_exc))
    print(f"Testové moduly tests/test_*.py: {len(list((REPO / 'tests').glob('test_*.py')))}")
    print(f"Moduly s importem PySide6/shiboken6 na úrovni modulu BEZ předchozího importorskip: "
          f"{len(direct)}")
    for name, line in direct:
        print(f"   {name}:{line}")
    without = [c for c in skip_calls if not c[3]]
    print(f"Volání importorskip celkem: {len(skip_calls)}, z toho BEZ exc_type: {len(without)}")
    for name, line, target, _ in without:
        print(f"   {name}:{line}  importorskip({target!r})")


def run(mode, args, log):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "QT_QPA_PLATFORM": "offscreen",
           "SKODACAD_HOME": str(POKUSY / "home" / "testy-ci-K3"),
           "PYTHONPATH": str(BLOK), "K3_REZIM": "" if mode == "nic" else mode}
    env.pop("ANTHROPIC_API_KEY", None)
    command = [PYTHON, "-m", "pytest", "-q", "-p", "no:cacheprovider",
               "-p", "testy_ci_k3_blok", *args]
    started = time.perf_counter()
    done = subprocess.run(command, cwd=REPO, env=env, text=True, encoding="utf-8",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=270)
    elapsed = time.perf_counter() - started
    log.write_text(done.stdout, encoding="utf-8")
    print(f"$ K3_REZIM={mode} pytest -q -p no:cacheprovider -p testy_ci_k3_blok {' '.join(args)}")
    print(f"návratový kód pytest: {done.returncode}   ({elapsed:.1f} s)   celý výpis: {log}")
    return done.stdout


def vyber(mode):
    files = ["tests/test_expressions.py",        # čisté jádro, žádné Qt
             "tests/test_command_search.py",     # přímý import PySide6 na úrovni modulu
             "tests/test_assembly_gui.py",       # importorskip("PySide6.QtWidgets") bez exc_type
             "tests/test_window_state.py",       # importorskip('PySide6') bez exc_type
             "tests/test_ndt_wizard.py"]         # importorskip(..., exc_type=ImportError)
    if mode == "nic":
        files = files[:1]  # kontrola: sám test jádra běží (testy okna tu nespouštím)
    out = run(mode, files, POKUSY / f"testy-ci-K3-vyber-{mode}.log")
    lines = out.strip().splitlines()
    for line in lines:
        if re.match(r"^(ERROR|SKIPPED|FAILED) ", line) or "Interrupted" in line:
            print("   " + line[:230])
    print("   poslední řádek: " + lines[-1])
    ran = re.search(r"(\d+) passed", lines[-1])
    print(f"   spuštěné a úspěšné testy: {ran.group(1) if ran else 0}")


def sber(mode):
    out = run(mode, ["--collect-only", "tests"], POKUSY / f"testy-ci-K3-sber-{mode}.log")
    lines = out.strip().splitlines()
    errors = [line for line in lines if line.startswith("ERROR ")]
    kinds = {}
    current = None
    for line in lines:  # důvod = řádek „E   …“ v oddílu chyby daného modulu
        header = re.match(r"^_+ ERROR collecting (\S+) _+$", line)
        if header:
            current = header.group(1)
        elif line.startswith("E   ") and current:
            kinds.setdefault(re.sub(r"\s+", " ", line[4:])[:110], []).append(current)
            current = None
    print(f"   modulů s chybou sběru: {len(errors)}")
    for reason, names in sorted(kinds.items(), key=lambda item: -len(item[1])):
        print(f"   {len(names):3d}× {reason}")
        print("        " + ", ".join(n.replace("tests/", "") for n in names)[:900])
    print("   poslední řádek: " + lines[-1])


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "scitani":
        scitani()
    elif step == "vyber":
        vyber(sys.argv[2])
    elif step == "sber":
        sber(sys.argv[2])
    else:
        raise SystemExit("scitani | vyber REZIM | sber REZIM")
