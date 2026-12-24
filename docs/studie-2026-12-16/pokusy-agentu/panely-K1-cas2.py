"""Pomocné měření k panely-K1: kalibrace menšího vymodelovaného závitu (cíl: přepočet 3–6 s)."""
import copy
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
from skodacad.document import Document
from skodacad.rebuild import rebuild

data = json.loads(Path("examples/ndt/navrh_kapsa.json").read_text(encoding="utf-8"))
for size, depth in (("M4", 4), ("M5", 6), ("M6", 8), ("M8", 8)):
    slow = copy.deepcopy(data)
    slow["features"].append({"id": "zavit", "type": "hole", "name": "Závit pro 3D tisk",
                             "kind": "tapped", "size": size, "plane": "top",
                             "positions": [[-50, -30]], "depth": depth,
                             "modeled_thread": True})
    slow["version"] = 38
    doc = Document.from_dict(slow)
    t = time.perf_counter()
    result = rebuild(doc, with_map=False)
    dt = time.perf_counter() - t
    print(f"{size} hloubka {depth}: rebuild {dt:.2f} s ok={result.ok} ploch={len(result.part.faces())}",
          [(s.id, s.status, s.message) for s in result.statuses if s.status != "ok"])
