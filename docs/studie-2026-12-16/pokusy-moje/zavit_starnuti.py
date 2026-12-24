"""Dlouhý běh: jak se přepočet zpomaluje s počtem použití téže zapamatované drážky závitu.

Malý závit (rychlý přepočet), jedna drážka se používá znovu a znovu jako v programu
(lru_cache). Každých STEP kol se hned poté změří tentýž přepočet s čerstvě postavenou
drážkou – poměr obou časů procesoru ukazuje zpomalení bez vlivu zatížení stroje.
Nic v repozitáři nemění.
"""
import io
import resource
import sys
import time

from skodacad import rebuild, threads
from skodacad import features as features_module
from skodacad.document import Document

ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 150
STEP = int(sys.argv[2]) if len(sys.argv) > 2 else 10
SIZE = sys.argv[3] if len(sys.argv) > 3 else "M6"
build = threads.thread_groove.__wrapped__
state = {"solid": None, "args": None}


def patched(*args, **kwargs):
    state["args"] = (args, kwargs)
    return state["solid"] if state["solid"] is not None else build(*args, **kwargs)


features_module.thread_groove = patched


def document():
    return Document.from_dict({
        "format": "skodacad", "version": 1, "name": "zavit", "material": "ocel",
        "parameters": {},
        "features": [
            {"id": "s", "type": "sketch", "plane": "XY",
             "elements": [{"shape": "rectangle", "width": 30, "height": 30}]},
            {"id": "e", "type": "extrude", "sketch": "s", "distance": 8},
            {"id": "h", "type": "hole", "plane": "top", "kind": "tapped", "size": SIZE,
             "positions": [[0, 0]], "through_all": True, "modeled_thread": True},
        ],
    })


def stored_size(solid):
    from OCP.BinTools import BinTools
    stream = io.BytesIO()
    BinTools.Write_s(solid.wrapped, stream)
    return len(stream.getvalue())


def timed():
    cpu = time.process_time()
    result = rebuild(document())
    cpu = time.process_time() - cpu
    assert result.ok, result.first_error
    assert result.part.is_valid
    return cpu, result.part.volume


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


timed()
args, kwargs = state["args"]
old = build(*args, **kwargs)
print(f"závit {SIZE}, kol {ROUNDS}, čerstvá drážka {stored_size(old)} bajtů, "
      f"paměť procesu {rss_mb():.0f} MB", flush=True)
print("použití  stará_cpu_s  čerstvá_cpu_s  poměr  drážka_bajtů  paměť_MB  objem", flush=True)
first_volume = None
points = []
for number in range(1, ROUNDS + 1):
    state["solid"] = old
    old_cpu, volume = timed()
    first_volume = first_volume or volume
    assert abs(volume - first_volume) < 1e-6, (volume, first_volume)
    if number == 1 or number % STEP == 0:
        samples_old = [old_cpu]
        samples_new = []
        for _ in range(3):
            state["solid"] = build(*args, **kwargs)
            new_cpu, new_volume = timed()
            samples_new.append(new_cpu)
        assert abs(new_volume - first_volume) < 1e-6
        fresh = sorted(samples_new)[1]
        points.append((number, old_cpu, fresh))
        print(f"{number:7d}  {old_cpu:11.3f}  {fresh:13.3f}  {old_cpu / fresh:5.2f}  "
              f"{stored_size(old):12d}  {rss_mb():8.0f}  {volume:.4f}", flush=True)

a, b = points[0], points[-1]
print(f"SOUHRN: po 1 použití poměr {a[1] / a[2]:.2f}, po {b[0]} použitích poměr "
      f"{b[1] / b[2]:.2f}; čas se starou drážkou {a[1]:.2f} -> {b[1]:.2f} s CPU, "
      f"s čerstvou {a[2]:.2f} -> {b[2]:.2f} s CPU", flush=True)
