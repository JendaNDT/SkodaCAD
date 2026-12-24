"""Pokus dokumentace-K3: oddíl README „Formát modelu“ jde celý do pokynu AI a nic nehlídá,
že odpovídá kódu.

1) systémový pokyn AI opravdu obsahuje celý oddíl README (a kolik řádků),
2) zastaralá věta o „verzi 21“ je v pokynu, i když aplikace zapisuje jiné verze,
3) jediný test (tests/test_assistant.py::test_system_prompt_describes_whole_format) projde
   i s README, ve kterém je oddíl formátu nahrazen nesmyslem – stačí mu dva nadpisy,
4) tabulka prvků v README proti prvkům zaregistrovaným v kódu.

README se nemění: test dostane pozměněnou KOPII ve scratchpadu (přes cestu modulu).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/user/SkodaCAD")
BASE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
WORK = BASE / "dokumentace-K3-work"

sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tests"))

import skodacad.assistant as assistant  # noqa: E402
from skodacad import document  # noqa: E402
from skodacad.document import Document  # noqa: E402
from skodacad.features import FEATURE_TYPES  # noqa: E402


def readme_section(text: str) -> str:
    """Nezávisle na assistant.py: text od nadpisu „## Formát modelu“ po další nadpis 2. úrovně."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("## Formát modelu"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("## "))
    return "\n".join(lines[start:end]), start + 1, end


def main() -> None:
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    section, first, last = readme_section(readme)
    prompt = assistant.system_prompt(REPO / "examples")

    print("== 1) Oddíl README v systémovém pokynu AI ==")
    print(f"   README.md řádky {first}–{last} = {last - first + 1} řádků oddílu „Formát modelu“ "
          f"({len(section)} znaků)")
    print(f"   celý oddíl (bez okrajových prázdných řádků) je v pokynu: {section.strip() in prompt}")
    print(f"   pokyn má {len(prompt)} znaků; oddíl README z něj tvoří "
          f"{100 * len(section.strip()) / len(prompt):.0f} %")

    print()
    print("== 2) Zastaralá věta o verzi 21 ==")
    stale = [line for line in section.splitlines() if "zapisuje verzi 21" in line]
    number = next(i for i, line in enumerate(readme.splitlines(), start=1)
                  if "zapisuje verzi 21" in line)
    print(f"   README.md:{number}: {stale[0]}")
    print(f"   věta je v pokynu AI: {stale[0] in prompt}")
    print(f"   kód: document.VERSION = {document.VERSION}, "
          f"SUPPORTED_VERSIONS = {document.SUPPORTED_VERSIONS[0]}–{document.SUPPORTED_VERSIONS[-1]}")
    plain = {"format": "skodacad", "version": 21, "name": "Pokus", "material": "ocel",
             "parameters": {}, "features": [
                 {"id": "s", "type": "sketch", "plane": "XY",
                  "elements": [{"shape": "rectangle", "width": 20, "height": 30}]},
                 {"id": "e", "type": "extrude", "sketch": "s", "distance": 10}]}
    saved = Document.from_dict(plain).to_dict()["version"]
    print(f"   soubor verze 21 načtený a znovu uložený dnešní aplikací má verzi: {saved}")
    with_split = dict(plain, version=38, features=[*plain["features"],
                                       {"id": "r", "type": "split", "plane": "XY", "offset": 5,
                                        "keep": "both", "gap": 2, "arrange": "print"}])
    print("   týž díl s rozříznutím a rozložením pro tisk se uloží ve verzi:",
          Document.from_dict(with_split).to_dict()["version"])
    other = sorted({m.group(0) for m in re.finditer(r"verze 1–\d+ se stále[^.]*", section)}
                   | {m.group(0) for m in re.finditer(r"Starší soubory verze 1–\d+[^.]*\.", section)})
    print("   protichůdné věty o rozsahu verzí v témže oddílu (obě jdou do pokynu):")
    for sentence in other:
        print("     –", " ".join(sentence.split()))
    try:
        log = subprocess.run(["git", "-C", str(REPO), "log", "--format=%h %ad %s", "--date=short",
                              "-S", "zapisuje verzi 21", "--", "README.md"],
                             capture_output=True, text=True, check=True).stdout.strip()
        count = subprocess.run(["git", "-C", str(REPO), "rev-list", "--count", "HEAD"],
                               capture_output=True, text=True, check=True).stdout.strip()
        oldest = subprocess.run(["git", "-C", str(REPO), "rev-list", "--max-parents=0", "HEAD"],
                                capture_output=True, text=True, check=True).stdout.split()
        print(f"   git log -S 'zapisuje verzi 21' -- README.md (místní mělká historie, {count} commitů): "
              f"{log or 'žádný commit větu nepřidal ani neodebral'}")
        for sha in oldest[:1]:
            old_readme = subprocess.run(["git", "-C", str(REPO), "show", f"{sha}:README.md"],
                                        capture_output=True, text=True, check=True).stdout
            old_doc = subprocess.run(["git", "-C", str(REPO), "show",
                                      f"{sha}:src/skodacad/document.py"],
                                     capture_output=True, text=True, check=True).stdout
            version = re.search(r"^VERSION = (\d+)", old_doc, re.M).group(1)
            print(f"   nejstarší místně dostupný commit {sha[:7]}: VERSION = {version}, věta v README: "
                  f"{'zapisuje verzi 21' in old_readme}")
    except subprocess.CalledProcessError as exc:
        print("   git selhal:", exc)

    print()
    print("== 3) Co hlídá jediný test ==")
    import test_assistant

    def run_test(label: str) -> None:
        try:
            test_assistant.test_system_prompt_describes_whole_format(REPO / "examples")
        except AssertionError as exc:
            print(f"   {label}: SELHAL ({str(exc).strip().splitlines()[0][:90] if str(exc).strip() else 'AssertionError'})")
        else:
            print(f"   {label}: PROŠEL")

    run_test("README z repozitáře")
    if WORK.exists():
        shutil.rmtree(WORK)
    real_file = assistant.__file__

    def with_readme(name: str, text: str) -> None:
        root = WORK / name
        (root / "src" / "skodacad").mkdir(parents=True)
        (root / "README.md").write_text(text, encoding="utf-8")
        # _readme_format hledá README o dvě úrovně nad souborem modulu → ukážeme mu kopii
        assistant.__file__ = str(root / "src" / "skodacad" / "assistant.py")

    head, tail = readme.split(section, 1)
    nonsense = ("## Formát modelu\n\nNESMYSL: soubor má vždy verzi 999, prvky se jmenují `teleport` "
                "a `kouzlo`, rozměry jsou v palcích.\n\n### Výběr hran\n\nHrany se vybírají číslem.\n")
    with_readme("nesmysl", head + nonsense + tail)
    section_now = assistant._readme_format()
    print(f"   kopie README s nesmyslným oddílem: do pokynu jde {len(section_now.splitlines())} řádků, "
          f"začíná: {section_now.splitlines()[2][:60]!r}")
    run_test("kopie README, oddíl formátu nahrazen nesmyslem (zůstaly jen dva nadpisy)")
    prompt_nonsense = assistant.system_prompt(REPO / "examples")
    print("   v pokynu AI je pak věta o verzi 999:", "verzi 999" in prompt_nonsense,
          "| tabulka prvků z README chybí:", "| `extrude` |" not in prompt_nonsense)

    without_rows = "\n".join(line for line in readme.splitlines()
                             if not line.startswith(("| `split` |", "| `rib` |", "| `boss` |")))
    with_readme("bez-radku", without_rows.replace("zapisuje verzi 21", "zapisuje verzi 7"))
    run_test("kopie README bez řádků split/rib/boss v tabulce a s „verzí 7“")

    with_readme("bez-nadpisu", readme.replace("### Výběr hran", "### Vyber hran"))
    run_test("KONTROLA: kopie README bez nadpisu „### Výběr hran“")
    assistant.__file__ = real_file

    print()
    print("== 4) Tabulka prvků v README proti kódu ==")
    table_start = section.index("### Prvky (`features`)")
    table_end = section.index("\n### ", table_start + 10)
    rows = [line for line in section[table_start:table_end].splitlines()
            if line.startswith("| `") and not line.startswith("| `type` |")]  # bez záhlaví
    in_readme = []
    for row in rows:
        in_readme += re.findall(r"`([a-z_]+)`", row.split("|")[1])
    registered = sorted(FEATURE_TYPES)
    print(f"   prvků v kódu (FEATURE_TYPES): {len(registered)}; typů v tabulce README: {len(in_readme)} "
          f"na {len(rows)} řádcích")
    print("   v kódu, ale ne v tabulce:", sorted(set(registered) - set(in_readme)) or "nic")
    print("   v tabulce, ale ne v kódu:", sorted(set(in_readme) - set(registered)) or "nic")
    tests_reading = subprocess.run(["grep", "-rn", "README", str(REPO / "tests"), "--include=*.py"],
                                   capture_output=True, text=True).stdout.strip().splitlines()
    print("   místa v tests/*.py, která zmiňují README:")
    for line in tests_reading:
        print("     ", line.replace(str(REPO) + "/", "")[:150])


if __name__ == "__main__":
    main()
