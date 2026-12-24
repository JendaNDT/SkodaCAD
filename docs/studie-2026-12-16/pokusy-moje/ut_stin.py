"""Stín za dírou při rozevřeném svazku: porovnání s nezávislým analytickým výpočtem a doba."""
import math, time
from build123d import Box, Cylinder, Pos, Rot, Align
from skodacad.ndt.coverage import compute, SHADOW
from skodacad.ndt.devices import Probe, place
from skodacad.ndt.geometry import PartGeometry

part = Pos(0, 0, 20) * Box(100, 60, 40) - Pos(0, 0, 20) * Rot(90, 0, 0) * Cylinder(5, 80)
geo = PartGeometry(part)
probe = Probe.straight(6)
bottom = next(f for f in part.faces() if abs(f.center().Z) < 1e-6)

def analytic(x, y, x0, slope):  # 2D v x,z: úsečka (x0,40)->(x,0) proti kružnici střed (0,20) r 5
    dx, dz = x - x0, -40
    if (dx*dx + y*y) > (40*slope)**2: return "uncovered"
    t = max(0, min(1, ((0-x0)*dx + (20-40)*dz) / (dx*dx+dz*dz)))
    d = math.hypot(x0 + t*dx, 40 + t*dz - 20)
    return "covered" if d > 5 else "uncovered"

for x0 in (8, 0, 12):
    placed = place(geo, probe, (x0, 0, 40), angle=0)
    pts = [(x/2 + .13, y*2+.07, 0.5e-9 if False else 0.0) for x in range(-40, 80) for y in range(-6, 7)]
    r = compute(geo, placed, points=pts, mode="line", length_mm=0, scan_step=1, spread_deg=20, bounces=0, tolerance_mm=0)
    slope = math.tan(math.radians(20))
    want = [analytic(p[0], p[1], x0, slope) for p in pts]
    bad = [(p, a, b) for p, a, b in zip(pts, r.states, want) if a != b]
    print(x0, {s: r.states.count(s) for s in set(r.states)}, "stín", r.assumptions["shadowed_samples"], "neshod", len(bad), bad[:3], f"{r.seconds:.2f}s")

placed = place(geo, probe, (20, 0, 40), angle=0)
last = {}
for spread in (0, 5, 15, 30, 45):
    r = compute(geo, placed, faces=[bottom], scan_step=5, target_step=5, spread_deg=spread)
    print("plocha", spread, {s: round(r.percent(s), 2) for s in ("covered", "uncovered", "uncertain")}, "stín", r.assumptions["shadowed_samples"], f"{r.seconds:.1f}s")
