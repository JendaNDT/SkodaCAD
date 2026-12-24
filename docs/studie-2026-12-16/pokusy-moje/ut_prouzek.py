"""Proužek vedle stínu díry: přímá sonda, kvádr s dírou Ø 10, místa 1 mm nade dnem (správně 56 % = |x| > 5)."""
from build123d import Box, Cylinder, Pos, Rot
from skodacad.ndt.coverage import compute
from skodacad.ndt.devices import Probe, place
from skodacad.ndt.geometry import PartGeometry
geo = PartGeometry(Pos(0, 0, 20) * Box(100, 60, 40) - Pos(0, 0, 20) * Rot(90, 0, 0) * Cylinder(5, 80))
points = [(x, 0.0, 1.0) for x in range(-12, 13)]
start = place(geo, Probe.straight(6), (-12, 0, 40))
for step in (8, 4, 2):
    line = compute(geo, start, points=points, mode="line", length_mm=24, scan_step=step)
    face = compute(geo, start, points=points, mode="face", scan_step=step) if step > 2 else None
    miss = lambda r: [p[0] for p, s in zip(points, r.states) if s != "covered" and abs(p[0]) > 5]
    print(f"krok {step}: čára {line.percent('covered'):.0f} %, chybí x = {miss(line)}" + (f"; plocha {face.percent('covered'):.0f} %, chybí x = {miss(face)}" if face else ""))
