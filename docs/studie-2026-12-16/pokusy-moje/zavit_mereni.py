"""Měření: zpomaluje se opakovaný přepočet dílu s vymodelovaným závitem?

Hypotéza čtenáře: drážka závitu se pamatuje (lru_cache) a všechny přepočty sdílejí
týž tvar; kdyby řez do sdílených hran zapisoval, každý další přepočet by byl pomalejší.

Režimy (argv[1]):
  pamet  – běžný stav, drážka zůstává v paměti mezi přepočty
  cista  – před každým přepočtem se paměť drážek vymaže (kontrola)
Každé kolo navíc měří pevnou kontrolní úlohu bez závitu (šum zatíženého stroje)
a velikost uloženého tvaru drážky (přímý ukazatel, zda do ní řez něco zapsal).
Nic v repozitáři nemění.
"""
import io
import sys
import time

from build123d import Box, Cylinder, Pos

from skodacad import rebuild, threads
from skodacad import features as features_module
from skodacad.document import Document

MODE = sys.argv[1]
ROUNDS = int(sys.argv[2]) if len(sys.argv) > 2 else 30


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


seen = []
original = features_module.thread_groove


def recording(*args, **kwargs):
    solid = original(*args, **kwargs)
    seen.append(solid)
    return solid


features_module.thread_groove = recording


def stored_size(solid):
    from OCP.BinTools import BinTools
    stream = io.BytesIO()
    BinTools.Write_s(solid.wrapped, stream)
    return len(stream.getvalue())


def control():
    start = time.perf_counter()
    part = Box(60, 40, 20)
    for i in range(12):
        part = part - Pos(-25 + 4.5 * i, 0, 0) * Cylinder(1.5, 30)
    assert part.is_valid
    return time.perf_counter() - start


print(f"režim {MODE}, kol {ROUNDS}", flush=True)
print("kolo  přepočet_s  kontrola_s  poměr   objem_mm3     drážka_bajtů  nová_drážka", flush=True)
rows = []
for number in range(1, ROUNDS + 1):
    if MODE == "cista":
        threads.thread_groove.cache_clear()
    seen.clear()
    doc = document()
    start = time.perf_counter()
    result = rebuild(doc)
    spent = time.perf_counter() - start
    assert result.ok, result.first_error
    assert result.part.is_valid
    info = threads.thread_groove.cache_info()
    size = stored_size(seen[-1]) if seen else -1
    reference = control()
    rows.append((spent, reference, result.part.volume, size))
    print(f"{number:4d}  {spent:9.3f}  {reference:9.3f}  {spent / reference:6.2f}  "
          f"{result.part.volume:12.4f}  {size:12d}  misses={info.misses} hits={info.hits}",
          flush=True)

first = rows[1:6]
last = rows[-5:]
mean = lambda values: sum(values) / len(values)  # noqa: E731
a, b = mean([r[0] for r in first]), mean([r[0] for r in last])
ra, rb = mean([r[0] / r[1] for r in first]), mean([r[0] / r[1] for r in last])
print(f"SOUHRN {MODE}: přepočet kola 2–6 průměr {a:.3f} s, posledních 5 průměr {b:.3f} s "
      f"({(b / a - 1) * 100:+.1f} %); poměr k kontrole {ra:.2f} → {rb:.2f} "
      f"({(rb / ra - 1) * 100:+.1f} %); drážka {rows[0][3]} → {rows[-1][3]} bajtů; "
      f"objem {rows[0][2]:.4f} → {rows[-1][2]:.4f}", flush=True)
