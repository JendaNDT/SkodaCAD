"""Pomocné měření k panely-K1: jak dlouho trvá přepočet (rebuild) dílu navrh_kapsa
a téhož dílu s vymodelovaným závitem (README: příklad pomalého prvku). Jen čtení repozitáře."""
import copy
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
from skodacad.document import Document
from skodacad.rebuild import rebuild

data = json.loads(Path("examples/ndt/navrh_kapsa.json").read_text(encoding="utf-8"))


def timed(label, d):
    doc = Document.from_dict(copy.deepcopy(d))
    t = time.perf_counter()
    result = rebuild(doc, with_map=False)
    dt = time.perf_counter() - t
    print(f"{label}: rebuild {dt:.2f} s, ok={result.ok}, objem={result.part.volume:.1f}",
          [(s.id, s.status, s.message) for s in result.statuses if s.status != 'ok'])
    return dt


timed("navrh_kapsa (původní)", data)
timed("navrh_kapsa (podruhé)", data)
for size, count in (("M8", 1), ("M10", 2), ("M12", 4)):
    slow = copy.deepcopy(data)
    positions = [[-50, -30], [50, -30], [-50, 30], [50, 30]][:count]
    slow["features"].append({"id": "zavit", "type": "hole", "name": "Závit pro 3D tisk",
                             "kind": "tapped", "size": size, "plane": "top",
                             "positions": positions, "through_all": True,
                             "modeled_thread": True})
    slow["version"] = 38
    timed(f"navrh_kapsa + {count}× vymodelovaný závit {size} skrz 40 mm", slow)
