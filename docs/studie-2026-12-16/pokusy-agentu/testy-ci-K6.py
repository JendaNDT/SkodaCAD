"""Pokus testy-ci-K6: měřiče P8.1/P8.2 a soukromá jména produkčního kódu.

Repozitář se jen čte. Přejmenování v produkci se napodobí v KOPII zdrojů ve scratchpadu
(testy-ci-K6-src/skodacad), kterou měřič i testy dostanou přes PYTHONPATH – stejně, jako to
dělá workflow P8.3 (PYTHONPATH=<strom>/src).

Kroky:
  cile        – všech 33 cílů profilu se dnes najde? kdo je ještě hlídá (testy, workflow)?
  kopie       – kopie src + přejmenování worker._shape_bytes -> _encode_shape (jen v kopii)
  testy       – existující testy nad kopií: tests/test_p82_profile.py + přenos výsledku
  mereni X    – skutečný měřič P8.2: tests/profile_p8.py --cases history-60 --repeats 1
                X = dnes (nezměněný zdroj) | prejmenovano (kopie)
"""
import inspect
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path("/home/user/SkodaCAD")
POKUSY = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
COPY = POKUSY / "testy-ci-K6-src"
PYTHON = str(REPO / ".venv/bin/python")
OLD, NEW = "_shape_bytes", "_encode_shape"

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["SKODACAD_HOME"] = str(POKUSY / "home" / "testy-ci-K6")
os.environ.pop("ANTHROPIC_API_KEY", None)


def references(name):
    pattern = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])")
    return sorted(p.name for p in (REPO / "tests").glob("test_*.py")
                  if pattern.search(p.read_text(encoding="utf-8")))


def cile():
    sys.path.insert(0, str(REPO / "tests"))
    import profile_p8

    rows = [("gui", *t) for t in profile_p8.gui_targets()]
    rows += [("history", *t) for t in profile_p8.history_targets()]
    found = 0
    unguarded = []
    for group, owner, attribute, label in rows:
        try:
            inspect.getattr_static(owner, attribute)
            state = "ano"
            found += 1
        except AttributeError:
            state = "CHYBÍ"
        tests = references(attribute)
        owner_name = getattr(owner, "__name__", str(owner)).replace("skodacad.", "")
        private = attribute.startswith("_") and not attribute.startswith("__")
        if private and not tests:
            unguarded.append(f"{owner_name}.{attribute}")
        print(f"  {group:7s} {owner_name + '.' + attribute:55s} existuje: {state:5s} "
              f"soukromé: {'ano' if private else 'ne ':3s} test_*.py se jménem: {len(tests)}")
    print(f"Cílů profilu celkem: {len(rows)} (gui {len(profile_p8.gui_targets())}, "
          f"historie {len(profile_p8.history_targets())}); dnes existuje: {found}")
    print(f"Soukromá jména cílů, která nezmiňuje žádný tests/test_*.py: {unguarded}")

    # benchmark_p8.worker_pids: runner._active, runner._idle (skutečný objekt, hned zavřený)
    import benchmark_p8
    from skodacad.worker import BackgroundRebuilder

    runner = BackgroundRebuilder()
    try:
        print(f"BackgroundRebuilder: _active {'ano' if hasattr(runner, '_active') else 'CHYBÍ'}, "
              f"_idle {'ano' if hasattr(runner, '_idle') else 'CHYBÍ'}; "
              f"worker_pids(runner) vrátil {len(benchmark_p8.worker_pids(runner))} pid")
    finally:
        runner.close()
    for name in ("_active", "_idle"):
        print(f"  test_*.py se jménem {name}: {references(name)}")

    print("Kdy se měřiče spouštějí (filtr cest ve workflow):")
    for name in ("p81-performance.yml", "p82-profile.yml", "p83-tree-appearance.yml",
                 "p85-budgets.yml"):
        text = (REPO / ".github/workflows" / name).read_text(encoding="utf-8")
        block = text.split("pull_request:", 1)[1].split("push:", 1)[0]
        paths = re.findall(r'^\s+- "([^"]+)"', block, flags=re.M)
        runs = [m for m in ("profile_p8.py", "benchmark_p8.py", "budget_p8.py", "soak_p8.py")
                if re.search(r"tests/" + re.escape(m), text.split("jobs:", 1)[1])]
        print(f"  {name}: cesty {paths} | spouští {runs}")


def kopie():
    if COPY.exists():
        shutil.rmtree(COPY)
    shutil.copytree(REPO / "src" / "skodacad", COPY / "skodacad",
                    ignore=shutil.ignore_patterns("__pycache__", "_build.py"))
    hits = {}
    for path in (COPY / "skodacad").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        count = len(re.findall(r"(?<![A-Za-z0-9_])" + OLD + r"(?![A-Za-z0-9_])", text))
        if count:
            hits[path.relative_to(COPY).as_posix()] = count
            path.write_text(re.sub(r"(?<![A-Za-z0-9_])" + OLD + r"(?![A-Za-z0-9_])", NEW, text),
                            encoding="utf-8")
    print(f"Kopie zdrojů: {COPY}")
    print(f"Přejmenováno {OLD} -> {NEW} (jen v kopii): {hits}")
    original = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain"],
                              capture_output=True, text=True).stdout
    print(f"git status repozitáře po kopii (prázdné = beze změny): {original!r}")


def env_for(mode):
    env = dict(os.environ)
    if mode == "prejmenovano":
        env["PYTHONPATH"] = str(COPY)
    else:
        env.pop("PYTHONPATH", None)
    return env


def testy():
    env = env_for("prejmenovano")
    where = subprocess.run(
        [PYTHON, "-c", "import skodacad.worker as w; print(w.__file__, "
         f"hasattr(w, '{OLD}'), hasattr(w, '{NEW}'))"],
        cwd=REPO, env=env, capture_output=True, text=True, timeout=120)
    print("načtený modul, má staré jméno, má nové jméno:", where.stdout.strip(), where.stderr[-300:])
    command = [PYTHON, "-m", "pytest", "-q", "-p", "no:cacheprovider",
               "tests/test_p82_profile.py",
               "tests/test_background.py::test_result_survives_transfer_between_processes"]
    done = subprocess.run(command, cwd=REPO, env=env, capture_output=True, text=True, timeout=250)
    print("$ PYTHONPATH=<kopie> pytest -q tests/test_p82_profile.py "
          "tests/test_background.py::test_result_survives_transfer_between_processes")
    print("návratový kód:", done.returncode, "|", done.stdout.strip().splitlines()[-1])


def mereni(mode):
    output = POKUSY / f"testy-ci-K6-mereni-{mode}.json"
    for old in (output, output.with_suffix("")):
        if old.is_dir():
            shutil.rmtree(old)
        elif old.exists():
            old.unlink()
    command = [PYTHON, str(REPO / "tests/profile_p8.py"), "--cases", "history-60",
               "--repeats", "1", "--output", str(output)]
    started = time.perf_counter()
    done = subprocess.run(command, cwd=REPO, env=env_for(mode), capture_output=True, text=True,
                          timeout=280)
    print(f"$ {'PYTHONPATH=<kopie> ' if mode == 'prejmenovano' else ''}python tests/profile_p8.py "
          f"--cases history-60 --repeats 1 --output {output.name}")
    print(f"návratový kód měřiče: {done.returncode}   ({time.perf_counter() - started:.0f} s)")
    for line in done.stdout.splitlines():
        if line.startswith("P82_CASE"):
            print("   " + line)
    for name in ("history-60-control", "history-60-spans"):
        log = output.with_suffix("") / name / "process.log"
        text = log.read_text(encoding="utf-8").strip() if log.exists() else "(protokol nevznikl)"
        last = text.splitlines()[-1] if text else "(prázdný protokol = bez chyby)"
        print(f"   {name}/process.log, poslední řádek: {last[:200]}")
    if done.stderr.strip():
        print("   stderr měřiče:", done.stderr.strip()[-400:])


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "cile":
        cile()
    elif step == "kopie":
        kopie()
    elif step == "testy":
        testy()
    elif step == "mereni":
        mereni(sys.argv[2])
    else:
        raise SystemExit(__doc__)
