"""Které zdrojové soubory čtenáři uvedli jako přečtené (celé / částečně) a které nikdo."""
import json, subprocess, sys
OUT = "/tmp/claude-0/s/881969570313/scratchpad"
maps = json.load(open(f"{OUT}/mapy.json", encoding="utf-8"))
seen = {}
for key, m in maps.items():
    for f in m.get("klicove_soubory", []):
        path = f.get("soubor", "").strip().lstrip("./")
        state = f.get("precteno", "?")
        rank = {"cele": 3, "castecne": 2, "jen_prehled": 1}.get(state, 0)
        if path not in seen or rank > seen[path][0]:
            seen[path] = (rank, state, key)
files = subprocess.run(["git", "ls-files", "src/skodacad", "tests", "packaging", ".github/workflows"],
                       capture_output=True, text=True, cwd="/home/user/SkodaCAD").stdout.split()
rows, total, read_full, read_part = [], 0, 0, 0
for path in files:
    if not path.endswith((".py", ".yml", ".spec")):
        continue
    try:
        n = sum(1 for _ in open(f"/home/user/SkodaCAD/{path}", encoding="utf-8", errors="replace"))
    except OSError:
        n = 0
    rank, state, key = seen.get(path, (0, "nikdo", "-"))
    rows.append((path, n, state, key))
    if path.startswith("src/"):
        total += n
        read_full += n if rank == 3 else 0
        read_part += n if rank in (1, 2) else 0
print(f"map: {len(maps)} | zdrojový kód src/: {total} řádků | celé: {read_full} ({read_full/total:.0%}) | částečně: {read_part} ({read_part/total:.0%}) | nikdo: {total-read_full-read_part} ({(total-read_full-read_part)/total:.0%})")
only = sys.argv[1] if len(sys.argv) > 1 else "src/"
print(f"--- soubory pod {only}, které žádný čtenář neuvedl (řádky) ---")
for path, n, state, key in sorted(rows, key=lambda r: -r[1]):
    if state == "nikdo" and path.startswith(only):
        print(f"  {n:5d}  {path}")
print("--- jen částečně / přehled (src/, nad 800 řádků) ---")
for path, n, state, key in sorted(rows, key=lambda r: -r[1]):
    if state in ("castecne", "jen_prehled") and path.startswith("src/") and n > 800:
        print(f"  {n:5d}  {path}  [{state}, {key}]")
