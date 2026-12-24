"""Pomocné měření k panely-K1: jak dlouho trvá výpočet návrhu (MT s3, a = 40 → 90) na původním
dílu a na dílu s vymodelovaným závitem M6 × 8 (pomalý přepočet)."""
import copy
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
from skodacad.document import Document
from skodacad.session import ModelSession

SETTINGS = {"study": "s3", "parameters": [{"name": "a", "values": [40, 90]}],
            "conditions": [{"measurement": "m1", "min": 15, "reason": "stěna"}],
            "options": {"verify": False, "rejected": False}}
data = json.loads(Path("examples/ndt/navrh_kapsa.json").read_text(encoding="utf-8"))
slow = copy.deepcopy(data)
slow["features"].append({"id": "zavit", "type": "hole", "name": "Závit pro 3D tisk",
                         "kind": "tapped", "size": "M6", "plane": "top",
                         "positions": [[-50, -30]], "depth": 8, "modeled_thread": True})
slow["version"] = 38
for label, d in (("původní", data), ("se závitem", slow)):
    session = ModelSession()
    session.document = Document.from_dict(copy.deepcopy(d))
    t = time.perf_counter()
    session.rebuild()
    print(f"{label}: rebuild {time.perf_counter() - t:.2f} s; studie:",
          [(r.id, r.state) for r in session.ndt_studies], flush=True)
    for sid in [r.id for r in session.ndt_studies if r.state == "stale"]:
        session.confirm_ndt_study(sid)
    session.set_ndt_design(SETTINGS)
    t = time.perf_counter()
    print("  odhad:", session.ndt_design_estimate(), f"za {time.perf_counter() - t:.2f} s", flush=True)
    t = time.perf_counter()
    outcome = session.compute_ndt_design(
        progress=lambda i, n, lab, inner: None)
    print(f"  návrh: {time.perf_counter() - t:.1f} s; varianty:",
          [(v.label, v.status, v.values) for v in outcome.variants], flush=True)
