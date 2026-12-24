"""Párové měření: přepočet se „starou“ (mnohokrát použitou) drážkou závitu proti čerstvé.

V každém kole se tentýž díl přepočítá dvakrát těsně po sobě:
  A) s drážkou, kterou už použila všechna předchozí kola (jako paměť lru_cache v programu),
  B) s drážkou právě postavenou (nikdy nepoužitou).
Měří se čas procesoru (process_time), ne hodiny – zatížení stroje jinými úlohami tak
výsledek téměř neovlivní a obě měření jednoho kola probíhají za stejných podmínek.
Nic v repozitáři nemění.
"""
import io
import sys
import time

from skodacad import rebuild, threads
from skodacad import features as features_module
from skodacad.document import Document

ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 25
build = threads.thread_groove.__wrapped__  # stavba drážky bez paměti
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
             "elements": [{"shape": "rectangle", "width": 60, "height": 40}]},
            {"id": "e", "type": "extrude", "sketch": "s", "distance": 20},
            {"id": "h", "type": "hole", "plane": "top", "kind": "tapped", "size": "M8",
             "positions": [[-15, 0], [15, 0]], "through_all": True, "modeled_thread": True},
        ],
    })


def stored_size(solid):
    from OCP.BinTools import BinTools
    stream = io.BytesIO()
    BinTools.Write_s(solid.wrapped, stream)
    return len(stream.getvalue())


def timed():
    cpu, wall = time.process_time(), time.perf_counter()
    result = rebuild(document())
    cpu, wall = time.process_time() - cpu, time.perf_counter() - wall
    assert result.ok, result.first_error
    assert result.part.is_valid
    return cpu, wall, result.part.volume


timed()  # zahřátí + zjištění argumentů drážky
args, kwargs = state["args"]
old = build(*args, **kwargs)
print(f"kol {ROUNDS}; drážka nová: {stored_size(old)} bajtů", flush=True)
print("kolo  stará_cpu_s  čerstvá_cpu_s  poměr  stará_hodiny_s  čerstvá_hodiny_s  "
      "stará_drážka_bajtů  objem_stará  objem_čerstvá", flush=True)
rows = []
for number in range(1, ROUNDS + 1):
    state["solid"] = old
    old_cpu, old_wall, old_volume = timed()
    fresh = build(*args, **kwargs)
    state["solid"] = fresh
    new_cpu, new_wall, new_volume = timed()
    rows.append((old_cpu, new_cpu))
    print(f"{number:4d}  {old_cpu:11.3f}  {new_cpu:13.3f}  {old_cpu / new_cpu:5.2f}  "
          f"{old_wall:14.3f}  {new_wall:16.3f}  {stored_size(old):18d}  "
          f"{old_volume:11.4f}  {new_volume:13.4f}", flush=True)

mean = lambda values: sum(values) / len(values)  # noqa: E731
head, tail = rows[:5], rows[-5:]
print(f"SOUHRN: poměr stará/čerstvá v kolech 1–5: {mean([a / b for a, b in head]):.2f}, "
      f"v posledních 5 kolech: {mean([a / b for a, b in tail]):.2f}; "
      f"čerstvá průměr {mean([b for _, b in rows]):.2f} s CPU; "
      f"stará první kolo {rows[0][0]:.2f} s, poslední kolo {rows[-1][0]:.2f} s CPU", flush=True)
