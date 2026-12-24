"""Pokus ndt-ut: resolve_target používá build123d `requested & part` (ne geometry._common) – zpomaluje se opakováním?"""
import time

from skodacad import Document, rebuild
from skodacad.ndt.devices import Probe, place
from skodacad.ndt.geometry import PartGeometry
from skodacad.ndt.welds import resolve_target

doc = Document.load("examples/ndt/cilove_objemy/tupy_svar_objem.json")
part = rebuild(doc).part
target = doc.ndt["studies"][0]["target"]
geo = PartGeometry(part)


def kolize(n=15):
    start = time.perf_counter()
    for _ in range(n):
        place(geo, Probe.angle(), (60, 0, 12), angle=180)
    return (time.perf_counter() - start) / n * 1000


def cil(n=20):
    start = time.perf_counter()
    for _ in range(n):
        volume = resolve_target(part, target).volume_mm3
    return (time.perf_counter() - start) / n * 1000, volume


print(f"přiložení na začátku {kolize():.1f} ms")
total = 0
for _ in range(6):
    ms, volume = cil()
    total += 20
    print(f"po {total:4d} vyhodnoceních cíle: cíl {ms:.1f} ms, přiložení {kolize():.1f} ms, objem {volume:.4f}", flush=True)
