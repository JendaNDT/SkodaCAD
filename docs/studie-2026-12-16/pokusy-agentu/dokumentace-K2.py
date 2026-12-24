"""Pokus dokumentace-K2: změna jen v README.md / CLAUDE.md / docs/** nespustí sestavení.

Skutečný GitHub se NEVOLÁ (zákaz sítě). Pokus má tři části:
  A) místní simulace filtru `paths` všech workflow podle pravidel GitHubu (filter pattern
     cheat sheet: `*` bez lomítka, `**` cokoli, `!` negace, stačí jeden odpovídající soubor),
  B) totéž nad skutečnými commity větve main (místní mělká historie), filtr z workflow
     v podobě, jakou měl v daném commitu,
  C) skutečné běhy důsledků: co se přibaluje (datas ze spec), README v pokynu AI,
     testy svázané s dokumenty (na pozměněné KOPII dokumentu ve scratchpadu).

Spuštění z kořene repozitáře, nic se v něm nemění.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/user/SkodaCAD")
BASE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
WORK = BASE / "dokumentace-K2-work"


# ----------------------------------------------------------------------------- část A


def triggers(text: str) -> tuple[str, dict[str, dict]]:
    """Název workflow a jeho spouštěče (jen to, co pokus potřebuje: branches, paths)."""
    name, result = "?", {}
    in_on, event, collecting = False, None, None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if indent == 0:
            if stripped.startswith("name:"):
                name = stripped[5:].strip().strip("'\"")
            in_on = stripped in ("on:", '"on":', "'on':", "true:")
            event = collecting = None
            continue
        if not in_on:
            continue
        if indent == 2:
            key, _, value = stripped.partition(":")
            event, collecting = key, None
            result[event] = {}
            continue
        if event is None:
            continue
        if indent == 4:
            key, _, value = stripped.partition(":")
            value = value.split(" #")[0].strip()
            collecting = None
            if value.startswith("["):
                result[event][key] = [v.strip().strip("'\"") for v in value.strip("[]").split(",")
                                      if v.strip()]
            elif value == "":
                result[event][key] = []
                collecting = key
            else:
                result[event][key] = value
        elif indent >= 6 and collecting and stripped.startswith("- "):
            result[event][collecting].append(stripped[2:].split(" #")[0].strip().strip("'\""))
    return name, result


def glob_regex(pattern: str) -> re.Pattern[str]:
    out, i = [], 0
    while i < len(pattern):
        char = pattern[i]
        if pattern.startswith("**", i):
            i += 2
            if pattern.startswith("/", i) and (not out or out[-1].endswith("/")):
                out.append("(?:.*/)?")  # „**/“ smí být i žádná složka
                i += 1
            else:
                out.append(".*")
            continue
        if char == "*":
            out.append("[^/]*")
        elif char in "?+":
            out.append(char)
        elif char == "[":
            end = pattern.index("]", i)
            out.append(pattern[i:end + 1])
            i = end
        else:
            out.append(re.escape(char))
        i += 1
    return re.compile("^" + "".join(out) + "$")


def path_filter_passes(patterns: list[str] | None, files: list[str]) -> bool:
    """GitHub: workflow běží, když aspoň jeden změněný soubor filtru odpovídá
    (u souboru rozhoduje poslední odpovídající vzor, `!` ho vyřadí)."""
    if patterns is None:
        return True
    for file in files:
        matched = False
        for pattern in patterns:
            negative = pattern.startswith("!")
            if glob_regex(pattern[1:] if negative else pattern).match(file):
                matched = not negative
        if matched:
            return True
    return False


def fires(spec: dict[str, dict], event: str, files: list[str], branch: str = "main") -> bool:
    if event not in spec:
        return False
    rule = spec[event]
    if event == "push":
        branches = rule.get("branches")
        if branches is not None and not any(glob_regex(b).match(branch) for b in branches):
            return False
    return path_filter_passes(rule.get("paths"), files)


def part_a() -> dict[str, dict]:
    print("== A) Simulace filtru cest (workflow soubory z repozitáře, GitHub se nevolá) ==")
    workflows = {}
    for path in sorted((REPO / ".github" / "workflows").glob("*.yml")):
        name, spec = triggers(path.read_text(encoding="utf-8"))
        workflows[path.name] = {"name": name, "spec": spec}
    for file, item in workflows.items():
        if file in ("windows.yml", "macos.yml"):
            for event in ("push", "pull_request"):
                rule = item["spec"].get(event, {})
                print(f"   {file} [{event}] branches={rule.get('branches')} paths={rule.get('paths')}")
    scenarios = [
        ("jen README.md", ["README.md"]),
        ("jen CLAUDE.md", ["CLAUDE.md"]),
        ("jen docs/ndt/04-zavazne-vymezeni-ut.md (přibalený, hlídá ho test)",
         ["docs/ndt/04-zavazne-vymezeni-ut.md"]),
        ("README.md + CLAUDE.md + docs/roadmapa-vyvoje.md",
         ["README.md", "CLAUDE.md", "docs/roadmapa-vyvoje.md"]),
        ("jen docs/p7-48-navrh-okna/README.md (čte ho test_ui_theme)",
         ["docs/p7-48-navrh-okna/README.md"]),
        ("jen docs/baselines/p8-5-macos-arm64.json (čte ho test_p85_budgets)",
         ["docs/baselines/p8-5-macos-arm64.json"]),
        ("jen docs/p6-6-pruzkum-voditek.py", ["docs/p6-6-pruzkum-voditek.py"]),
        ("KONTROLA: src/skodacad/document.py", ["src/skodacad/document.py"]),
        ("KONTROLA: README.md + tests/test_assistant.py", ["README.md", "tests/test_assistant.py"]),
    ]
    for label, files in scenarios:
        pr = [item["name"] for item in workflows.values() if fires(item["spec"], "pull_request", files)]
        push = [item["name"] for item in workflows.values() if fires(item["spec"], "push", files)]
        print(f"-- změna: {label}")
        print(f"   PR  → spustí se: {pr or 'NIC'}")
        print(f"   push do main → spustí se: {push or 'NIC (žádné sestavení ani vydání)'}")
    return workflows


# ----------------------------------------------------------------------------- část B


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                          check=True).stdout


def part_b() -> None:
    print()
    print("== B) Skutečné commity větve main (místní mělká historie), filtr z workflow v daném commitu ==")
    commits = git("log", "--first-parent", "--format=%H %h %s", "main").splitlines()
    shallow = set(git("rev-parse", "--is-shallow-repository").split()) == {"true"}
    boundary = set()
    grafts = REPO / ".git" / "shallow"
    if grafts.exists():
        boundary = set(grafts.read_text().split())
    total = built = 0
    silent = []
    for line in commits:
        sha, short, subject = line.split(" ", 2)
        if sha in boundary:
            continue  # hraniční commit mělké kopie nemá rodiče – rozdíl by byl celý strom
        files = git("diff-tree", "--no-commit-id", "--name-only", "-r", "-m", "--first-parent",
                    sha).split("\n")
        files = [f for f in files if f]
        results = {}
        for workflow in ("windows.yml", "macos.yml"):
            try:
                text = git("show", f"{sha}:.github/workflows/{workflow}")
            except subprocess.CalledProcessError:
                results[workflow] = None
                continue
            results[workflow] = fires(triggers(text)[1], "push", files)
        total += 1
        if results["windows.yml"] and results["macos.yml"]:
            built += 1
        else:
            silent.append((short, subject[:70], results, "README.md" in files, len(files)))
    print(f"   mělká kopie: {shallow}; vyhodnoceno commitů: {total}; spustily by obě sestavení: {built}")
    print(f"   commity main, které by sestavení NEspustily: {len(silent)}")
    for short, subject, results, readme, count in silent:
        print(f"     {short} {subject} | {results} | README změněn: {readme} | souborů {count}")
    doc_only = 0
    readme_changes = 0
    for line in commits:
        sha = line.split(" ", 1)[0]
        if sha in boundary:
            continue
        files = [f for f in git("diff-tree", "--no-commit-id", "--name-only", "-r", "-m",
                                "--first-parent", sha).split("\n") if f]
        if "README.md" in files:
            readme_changes += 1
        if files and all(f in ("README.md", "CLAUDE.md") or f.startswith("docs/") for f in files):
            doc_only += 1
    print(f"   z toho čistě dokumentační commity (jen README/CLAUDE/docs): {doc_only}; "
          f"commity měnící README.md: {readme_changes}")


# ----------------------------------------------------------------------------- část C


def part_c() -> None:
    print()
    print("== C) Důsledky – skutečné běhy ==")
    # C1: co spec přibaluje (vyhodnocení řádků spec, které skládají `datas`; nic se nesestavuje)
    spec = (REPO / "packaging" / "skodacad.spec").read_text(encoding="utf-8")
    start = spec.index("ROOT = Path(SPECPATH)")
    end = spec.index("binaries = []")
    scope = {"Path": Path, "SPECPATH": str(REPO / "packaging")}
    exec(compile(spec[start:end], "skodacad.spec[datas]", "exec"), scope)  # noqa: S102
    bundled = sorted(Path(src).relative_to(REPO).as_posix() for src, _ in scope["datas"]
                     if not Path(src).relative_to(REPO).as_posix().startswith("examples/"))
    print(f"C1 přibalené dokumenty podle packaging/skodacad.spec ({len(scope['datas'])} datových "
          f"souborů celkem): {bundled}")

    # C2: README v systémovém pokynu AI
    sys.path.insert(0, str(REPO / "src"))
    import skodacad.assistant as assistant

    section = assistant._readme_format()
    prompt = assistant.system_prompt(REPO / "examples")
    print(f"C2 oddíl README „Formát modelu“: {len(section)} znaků, {len(section.splitlines())} řádků; "
          f"je celý v systémovém pokynu AI: {section in prompt} "
          f"({100 * len(section) / len(prompt):.0f} % pokynu o {len(prompt)} znacích)")

    # C3: testy svázané s dokumenty – na pozměněné kopii dokumentu
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    sys.path.insert(0, str(REPO / "tests"))
    import test_ndt_scope as scope_tests

    def outcome(function, *args) -> str:
        try:
            function(*args)
        except AssertionError as exc:
            first = str(exc).strip().splitlines()[0][:110] if str(exc).strip() else "AssertionError"
            return f"SELHAL ({first})"
        return "prošel"

    print("C3 test_ut_disclaimer_is_word_for_word_from_binding_document, dokument z repozitáře:",
          outcome(scope_tests.test_ut_disclaimer_is_word_for_word_from_binding_document))
    original = scope_tests.SCOPE
    text = original.read_text(encoding="utf-8")
    line = scope_tests.quoted_disclaimer(original)
    changed = text.replace(line, line.replace("geometrick", "GEOMETRICK", 1), 1)
    assert changed != text, "úprava kopie se nepovedla"
    copy = WORK / original.name
    copy.write_text(changed, encoding="utf-8")
    scope_tests.SCOPE = copy
    print("   tentýž test, v KOPII dokumentu změněno jedno slovo citace (kód beze změny):",
          outcome(scope_tests.test_ut_disclaimer_is_word_for_word_from_binding_document))
    scope_tests.SCOPE = original

    print("   test_no_misleading_ut_wording_in_program['mapa prozvučitelnosti'], README z repozitáře:",
          outcome(scope_tests.test_no_misleading_ut_wording_in_program, "mapa prozvučitelnosti"))
    fake = WORK / "koren"
    fake.mkdir()
    (fake / "src").symlink_to(REPO / "src", target_is_directory=True)  # jen čtení přes odkaz
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    (fake / "README.md").write_text(readme + "\nNová věta: mapa prozvučitelnosti dílu.\n",
                                    encoding="utf-8")
    real_root = scope_tests.ROOT
    scope_tests.ROOT = fake
    print("   tentýž test, do KOPIE README přidána zakázaná věta (kód beze změny):",
          outcome(scope_tests.test_no_misleading_ut_wording_in_program, "mapa prozvučitelnosti"))
    scope_tests.ROOT = real_root


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
