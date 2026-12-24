"""Dávka pro experimentátory: jen rizika (chování), bez nálezů, které jsem už vyzkoušel sám."""
import json, sys
OUT = "/tmp/claude-0/s/881969570313/scratchpad"
HOTOVO = {"jadro-K2", "jadro-K6", "prvky-K3", "ndt-metody-K1"}   # vyzkoušeno v hlavním vlákně
name, keys = sys.argv[1], sys.argv[2:]
findings = json.load(open(f"{OUT}/nalezy.json", encoding="utf-8"))
batch = [f for f in findings if f["id"].rsplit("-", 1)[0] in keys and f.get("druh") == "riziko" and f["id"] not in HOTOVO]
path = f"{OUT}/pokusy-davka-{name}.json"
json.dump(batch, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"soubor": path, "pocet": len(batch), "nazev": name}, ensure_ascii=False))
