"""Pomocné měření k panely-K1: svařené plechy (RT studie objemu svaru) + vymodelovaný závit
M6 × 8 v plechu = pomalý přepočet dílu. Jen jádro, bez okna."""
import copy
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
from skodacad.document import Document
from skodacad.session import ModelSession

data = json.loads(Path("examples/ndt/cilove_objemy/tupy_svar_objem.json").read_text(encoding="utf-8"))
work = copy.deepcopy(data)
for study in work["ndt"]["studies"]:
    if study["id"] == "s2":
        study["rt"]["step_mm"] = 6
        study["rt"]["image_step_mm"] = 20
work["features"].append({"id": "zavit", "type": "hole", "name": "Závit pro 3D tisk",
                         "kind": "tapped", "size": "M6", "plane": "XY", "offset": "t",
                         "positions": [[-100, -30]], "depth": 8, "modeled_thread": True})
SETTINGS = {"study": "s2", "parameters": [{"name": "B", "values": [100, 110, 120]}],
            "options": {"verify": False, "rejected": False}}
session = ModelSession()
session.document = Document.from_dict(work)
t = time.perf_counter()
result = session.rebuild()
print(f"rebuild {time.perf_counter() - t:.2f} s; ok={result.ok}; objem={result.part.volume:.1f}; "
      f"ploch={len(result.part.faces())}; studie:",
      [(r.id, r.state) for r in session.ndt_studies], flush=True)
print("stavy:", [(s.id, s.status, s.message) for s in result.statuses if s.status != "ok"])
for sid in [r.id for r in session.ndt_studies if r.state == "stale"]:
    session.confirm_ndt_study(sid)
print("po potvrzení:", [(r.id, r.state) for r in session.ndt_studies], flush=True)
try:
    session.set_ndt_design(SETTINGS)
    t = time.perf_counter()
    print("odhad:", session.ndt_design_estimate(), f"za {time.perf_counter() - t:.2f} s", flush=True)
    t = time.perf_counter()
    outcome = session.compute_ndt_design(progress=lambda i, n, lab, inner: None)
    print(f"návrh: {time.perf_counter() - t:.1f} s")
    for v in outcome.variants:
        res = v.target.result if v.target is not None else None
        print("  ", v.label, v.status, v.values, "volume", v.volume, "target:",
              getattr(v.target, "status", None), type(res).__name__, getattr(res, "kind", None),
              v.reasons, flush=True)
except Exception:  # noqa: BLE001
    import traceback
    traceback.print_exc()
