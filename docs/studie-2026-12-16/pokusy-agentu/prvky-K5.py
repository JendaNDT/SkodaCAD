"""Pokus prvky-K5: šest testů ukázek s cestou relativní k pracovní složce.

Spustí přesně těch šest testů dvakrát: z kořene repozitáře a z jiné pracovní složky
(testy zadané absolutní cestou). Nic v repozitáři nemění (bez mezipaměti pytestu, bez .pyc).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/user/SkodaCAD")
HERE = Path(__file__).resolve().parent
TESTS = [
    "tests/test_rib.py::test_example_box_with_three_ribs_matches_formula",
    "tests/test_rib.py::test_example_changes_with_parameters",
    "tests/test_boss.py::test_example_box_with_four_posts_matches_formula",
    "tests/test_split.py::test_example_box_splits_into_base_and_lid_matching_formula",
    "tests/test_split.py::test_example_changes_with_parameters",
    "tests/test_split.py::test_example_box_for_print_matches_formula",
]


def run(cwd: Path, label: str, extra: list[str] | None = None) -> None:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", QT_QPA_PLATFORM="offscreen",
               SKODACAD_HOME=str(HERE / "home"))
    args = [str(REPO / ".venv/bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider",
            "-o", "addopts=", "--tb=line", "-rfE", *[str(REPO / t) for t in (extra or TESTS)]]
    done = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=280)
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    print(f"=== {label} (cwd={cwd}) → návratový kód {done.returncode}")
    shown = [line for line in lines if re.search(r"passed|failed|error|FAILED|ERROR|No such file|neexistuje",
                                                  line)]
    for line in shown[-16:]:
        print("   ", line[:230])
    if done.returncode not in (0, 1):
        print("    stderr:", done.stderr[-600:])


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "vse"
    if which in ("vse", "koren"):
        run(REPO, "A: z kořene repozitáře")
    if which in ("vse", "jinde"):
        run(HERE, "B: z jiné pracovní složky")
    if which in ("vse", "kontrola"):
        run(HERE, "C: kontrola – ukázka s absolutní cestou (test_draft) z jiné složky",
            ["tests/test_draft.py::test_example_box_with_draft_matches_the_formula"])
