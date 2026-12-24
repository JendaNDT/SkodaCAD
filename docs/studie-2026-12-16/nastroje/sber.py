"""Sběr map čtenářů z deníků workflow do jednoho souboru + přidělení id nálezům."""
import json, os, sys, ast

BASE = "/root/.claude/projects/-home-user-SkodaCAD/407587c4-bd57-5969-8de2-8bbcf7ec0aba/subagents/workflows"
RUNS = ["wf_a6d773bc-cb0", "wf_857487c8-69f", "wf_735a9096-126"] + sys.argv[2:]
OUT = "/tmp/claude-0/s/881969570313/scratchpad"
KEYS = {
    "Jádro dílu": "jadro", "Výběr ploch": "prvky", "Skica a řešič": "skica-vykres",
    "ModelSession": "session", "Sestavy": "sestavy", "NDT: studie": "ndt-ut",
    "NDT: PT": "ndt-metody", "Hlavní okno": "okno", "3D prohlížeč": "prohlizec-selftest",
    "Pravá karta": "panely", "Testy, GitHub": "testy-ci", "Dokumentace": "dokumentace",
}

def key_of(name):
    for start, key in KEYS.items():
        if name.startswith(start):
            return key
    return "doplneni-" + "".join(c for c in name.lower() if c.isalnum())[:24]

maps = {}
for run in RUNS:
    path = os.path.join(BASE, run, "journal.jsonl")
    if not os.path.exists(path):
        continue
    for line in open(path, encoding="utf-8"):
        e = json.loads(line)
        if e.get("type") != "result":
            continue
        r = e.get("result")
        if isinstance(r, str):
            try: r = json.loads(r)
            except Exception:
                try: r = ast.literal_eval(r)
                except Exception: continue
        if isinstance(r, dict) and "oblast" in r and "klicove_soubory" in r:
            maps[key_of(r["oblast"])] = r

findings = []
for key, m in maps.items():
    for j, r in enumerate(m.get("rozpory") or [], 1):
        findings.append({"id": f"{key}-R{j}", "druh": "rozpor", "oblast": m["oblast"], **r})
    for j, r in enumerate(m.get("rizika") or [], 1):
        findings.append({"id": f"{key}-K{j}", "druh": "riziko", "oblast": m["oblast"], **r})
json.dump(maps, open(os.path.join(OUT, "mapy.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(findings, open(os.path.join(OUT, "nalezy.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

what = sys.argv[1] if len(sys.argv) > 1 else "stav"
if what == "stav":
    print("hotové mapy:", ", ".join(maps), "| nálezů:", len(findings))
elif what in maps:
    m = maps[what]
    print("OBLAST:", m["oblast"]); print("\nSHRNUTÍ:", m["shrnuti"])
    for name in ("jak_to_funguje", "vstupni_body", "invarianty_a_pasti", "otevrene_body", "doporuceni", "neprecteno"):
        if m.get(name):
            print(f"\n{name.upper()}:")
            for x in m[name]: print(" •", x)
    print("\nTESTY:", m.get("testy"))
    print("\nKLÍČOVÉ SOUBORY:")
    for f in m["klicove_soubory"]: print(f" • {f['soubor']} [{f['precteno']}] – {f['uloha']}")
    print("\nROZPORY:")
    for f in findings:
        if f["id"].startswith(what + "-R"):
            print(f" [{f['id']}] ({f['zavaznost']}) TVRZENÍ: {f['tvrzeni']} | ZDROJ: {f['zdroj_tvrzeni']} | SKUTEČNOST: {f['skutecnost']} | DŮKAZ: {f['dukaz']}")
    print("\nRIZIKA:")
    for f in findings:
        if f["id"].startswith(what + "-K"):
            print(f" [{f['id']}] ({f['zavaznost']}) {f['popis']} | DŮKAZ: {f['dukaz']}")
