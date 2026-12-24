"""Sběr verdiktů ověřovatelů a výsledků pokusů ze všech deníků workflow; přehled podle nálezů."""
import json, os, sys, glob, ast
BASE = "/root/.claude/projects/-home-user-SkodaCAD/407587c4-bd57-5969-8de2-8bbcf7ec0aba/subagents/workflows"
OUT = "/tmp/claude-0/s/881969570313/scratchpad"
verdicts, trials = {}, {}
for path in sorted(glob.glob(os.path.join(BASE, "*", "journal.jsonl"))):
    for line in open(path, encoding="utf-8"):
        try: e = json.loads(line)
        except Exception: continue
        if e.get("type") != "result": continue
        r = e.get("result")
        if isinstance(r, str):
            try: r = json.loads(r)
            except Exception:
                try: r = ast.literal_eval(r)
                except Exception: continue
        if not isinstance(r, dict): continue
        for v in r.get("verdikty") or []:
            if isinstance(v, dict) and v.get("id"): verdicts[v["id"]] = v
        for t in r.get("pokusy") or []:
            if isinstance(t, dict) and t.get("id"): trials[t["id"]] = t
json.dump(verdicts, open(f"{OUT}/verdikty.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(trials, open(f"{OUT}/pokusy.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
findings = json.load(open(f"{OUT}/nalezy.json", encoding="utf-8"))
what = sys.argv[1] if len(sys.argv) > 1 else "stav"
if what == "stav":
    from collections import Counter
    c = Counter(verdicts[f["id"]]["vysledek"] if f["id"] in verdicts else "ČEKÁ" for f in findings)
    t = Counter(trials[f["id"]]["vysledek"] for f in findings if f["id"] in trials)
    print(f"nálezů {len(findings)} | verdikty: {dict(c)} | pokusy: {dict(t)}")
else:
    for f in findings:
        if not f["id"].startswith(what): continue
        v, t = verdicts.get(f["id"]), trials.get(f["id"])
        head = (f.get("tvrzeni") or f.get("popis") or "")[:150]
        print(f"\n[{f['id']}] ({f.get('zavaznost')}) {head}")
        if v:
            print(f"   VERDIKT: {v['vysledek']} – {v.get('zduvodneni','')[:520]}")
            if v.get("opravene_zneni"): print(f"   OPRAVENÉ ZNĚNÍ: {v['opravene_zneni'][:420]}")
        else:
            print("   VERDIKT: čeká")
        if t:
            print(f"   POKUS: {t['vysledek']} – {t.get('vystup','')[:300]} | dopad: {t.get('dopad','')[:240]}")
