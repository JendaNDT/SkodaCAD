"""Pokus dokumentace-K4: stav projektu v dokumentech proti kódu a gitu (jen čtení a měření).

Nic se nemění; skript jen čte CLAUDE.md, README.md, docs/**, src/skodacad/document.py
a místní git (mělká historie).
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO = Path("/home/user/SkodaCAD")


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                          check=True).stdout


def size(text: str) -> int:
    return len(text.encode("utf-8"))


def main() -> None:
    raw = (REPO / "CLAUDE.md").read_bytes()
    text = raw.decode("utf-8")
    lines = text.splitlines(keepends=True)

    print("== 1) Velikost a skladba CLAUDE.md ==")
    print(f"   CLAUDE.md: {len(raw)} B, {len(lines)} řádků")
    sections: list[tuple[str, int]] = []
    title, chunk = "(úvod)", []
    for line in lines:
        if line.startswith("## "):
            sections.append((title, size("".join(chunk))))
            title, chunk = line.strip()[3:], []
        chunk.append(line)
    sections.append((title, size("".join(chunk))))
    traps = [(t, s) for t, s in sections if t.startswith("Známé pasti")]
    trap_bytes = sum(s for _, s in traps)
    print(f"   oddílů „Známé pasti“: {len(traps)}, dohromady {trap_bytes} B = "
          f"{100 * trap_bytes / len(raw):.1f} % souboru")
    for name in ("Uživatel a účel", "Rozhodnutí (14. 10. 2026)", "Architektura (`src/skodacad/`)",
                 "Plán"):
        value = next(s for t, s in sections if t == name)
        print(f"   oddíl „{name}“: {value} B = {100 * value / len(raw):.1f} %")
    plan = text[text.index("\n## Plán"):]
    start = plan.index("Podrobná historie:")
    end = plan.index("Historické fáze níže nejsou etapy")
    history = plan[start:end]
    print(f"   v oddílu Plán: „Podrobná historie“ (schvalování a slučování etap) = {size(history)} B, "
          f"{len(history.splitlines())} řádků")

    print()
    print("== 2) Poslední sloučení a co o něm dokumenty říkají ==")
    head = git("log", "-1", "--format=%h %ad %s", "--date=short", "main").strip()
    print(f"   main: {head}")
    stat = git("show", "--stat", "--format=", "06de9f5", "--", "CLAUDE.md", "README.md",
               "docs/roadmapa-vyvoje.md").strip().splitlines()
    for line in stat:
        print("   git show --stat 06de9f5:", line.strip())
    merged = {}
    for line in git("log", "--first-parent", "--format=%h %s", "main").splitlines():
        found = re.search(r"\(#(\d+)\)$", line)
        if found:
            merged[int(found.group(1))] = line.split(" ", 1)
    for number in (139, 142, 144):
        short, subject = merged[number]
        print(f"   PR #{number} je v main jako {short}: {subject[:70]}")
    print("   stavové věty „v PR“ v tabulce Plán (CLAUDE.md):")
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("| P6 ") or line.startswith("| P7 "):
            for found in re.finditer(r"[^;,(]{0,70}\bv PR\b[^#]", line):
                print(f"     CLAUDE.md:{number}: …{found.group(0).strip()}")
    roadmap = (REPO / "docs" / "roadmapa-vyvoje.md").read_text(encoding="utf-8")
    for number, line in enumerate(roadmap.splitlines(), start=1):
        if line.startswith("| P6 ") or line.startswith("| P7 "):
            hits = [m.group(0).strip() for m in re.finditer(r"[^;,(]{0,70}\bv PR\b[^#]?", line)]
            tail = " ".join(line.split())[-170:]
            print(f"     docs/roadmapa-vyvoje.md:{number}: výskyty „v PR“: {hits or 'žádné'}; "
                  f"konec řádku: …{tail}")

    print()
    print("== 3) Protichůdné stavové věty ==")
    for number in (196, 200):
        print(f"   CLAUDE.md:{number}: {lines[number - 1].strip()}")
    newest = [(n, m.group(0)) for n, line in enumerate(text.splitlines(), start=1)
              for m in re.finditer(r"Nejnovější formát je \d+ \(čtení 1–\d+\)", line)]
    source = (REPO / "src" / "skodacad" / "document.py").read_text(encoding="utf-8").splitlines()
    version_line = next(i for i, line in enumerate(source, start=1) if line.startswith("VERSION = "))
    for number, sentence in newest:
        print(f"   CLAUDE.md:{number}: „{sentence}“")
    print(f"   src/skodacad/document.py:{version_line}: {source[version_line - 1]}")
    for number, line in enumerate(roadmap.splitlines(), start=1):
        found = re.search(r"Nejnovější formát je \*\*\d+\*\* \(načítá verze 1–\d+", line)
        if found:
            print(f"   docs/roadmapa-vyvoje.md:{number}: „{found.group(0)}…“")
    print("   git show --numstat 06de9f5 (přidáno / ubráno řádků):",
          "; ".join(" ".join(row.split()) for row in git(
              "show", "--numstat", "--format=", "06de9f5", "--", "CLAUDE.md",
              "docs/roadmapa-vyvoje.md").strip().splitlines()))
    diff = git("show", "--format=", "06de9f5", "--", "CLAUDE.md")
    for row in diff.splitlines():
        if row.startswith(("-| P6", "+| P6")):
            piece = re.search(r"\[rozříznutí a lem\].{0,150}", row)
            print(f"   změna řádku P6 v 06de9f5 ({row[0]}): …{piece.group(0) if piece else row[-150:]}")
    formats = sorted({int(m.group(1)) for m in re.finditer(r"[Ff]ormát (?:verze )?\*{0,2}(\d\d)\*{0,2}", text)})
    print(f"   čísla formátu zmíněná v CLAUDE.md jako „formát N“: {formats[0]}–{formats[-1]} "
          f"({len(formats)} různých)")

    print()
    print("== 4) Záznam o ověření vydání podle PR (všechny soubory .md v repozitáři) ==")
    documents = [p for p in REPO.rglob("*.md") if ".venv" not in p.parts and ".git" not in p.parts]
    corpus = {p.relative_to(REPO).as_posix(): p.read_text(encoding="utf-8", errors="replace")
              for p in documents}
    print(f"   prohledáno souborů .md: {len(corpus)}")
    for number in range(132, 145):
        if number not in merged:
            continue
        short = merged[number][0]
        mentions, verified = [], []
        for name, body in corpus.items():
            for found in re.finditer(rf"#{number}\b|{short}", body):
                mentions.append(name)
                window = body[found.start():found.start() + 110]
                cut = re.search(r"PR #\d+", window[5:])
                if cut:
                    window = window[:5 + cut.start()]
                if re.search(r"ověřen[ěé] vydan|ověřeně vydán", window):
                    verified.append(name)
        print(f"   PR #{number} ({short}): zmínek čísla/commitu v .md {len(mentions)}, "
              f"z toho se slovy „ověřeně vydané“ {len(verified)}"
              + ("" if mentions else "  ← žádný zápis"))


if __name__ == "__main__":
    main()
