"""Pomocné měření k panely-K1: návrh nad RT studií s objemem svaru (kvůli větvi
_rt_volume_drawing v náhledu). Jen jádro, bez okna."""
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
        study["rt"]["step_mm"] = 6          # hrubší síť = kratší pokus
        study["rt"]["image_step_mm"] = 20
SETTINGS = {"study": "s2", "parameters": [{"name": "B", "values": [100, 120]}],
            "options": {"verify": False, "rejected": False}}
session = ModelSession()
session.document = Document.from_dict(work)
t = time.perf_counter()
session.rebuild()
print(f"rebuild {time.perf_counter() - t:.2f} s; studie:",
      [(r.id, r.state) for r in session.ndt_studies], flush=True)
for sid in [r.id for r in session.ndt_studies if r.state == "stale"]:
    session.confirm_ndt_study(sid)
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
              v.reasons, v.notes, flush=True)
except Exception as exc:  # noqa: BLE001
    import traceback
    traceback.print_exc()
