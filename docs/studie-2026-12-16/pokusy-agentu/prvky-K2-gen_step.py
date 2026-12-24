"""Pomůcka pokusů: vyrobí do složky pokusů větší STEP (hranol s ozubeným obrysem o N zubech).

Použití: gen_step.py N výstup.step   (soubor vzniká jen ve složce pokusů)
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path


def main() -> None:
    teeth = int(sys.argv[1])
    target = Path(sys.argv[2]).resolve()
    assert str(target).startswith("/tmp/claude-0/s/881969570313/scratchpad/pokusy/"), target

    from build123d import Face, Solid, Vector, Wire, export_step

    started = time.monotonic()
    points = []
    for index in range(2 * teeth):
        radius = 100.0 if index % 2 == 0 else 97.0
        angle = math.pi * index / teeth
        points.append((radius * math.cos(angle), radius * math.sin(angle), 0.0))
    wire = Wire.make_polygon(points, close=True)
    solid = Solid.extrude(Face(wire), Vector(0, 0, 10))
    built = time.monotonic() - started
    started = time.monotonic()
    export_step(solid, target, timestamp="2026-01-01T00:00:00")
    print(f"zubů {teeth}: ploch {len(solid.faces())}, objem {solid.volume:.3f} mm³, platné "
          f"{solid.is_valid}, stavba {built:.1f} s, zápis STEP {time.monotonic() - started:.1f} s, "
          f"velikost {target.stat().st_size / 1024 / 1024:.2f} MiB → {target}")


if __name__ == "__main__":
    main()
