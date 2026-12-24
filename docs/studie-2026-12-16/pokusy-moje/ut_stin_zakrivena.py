"""Odraz od zakřivené stěny: místa leží na přesně vedených paprscích jiného úhlu z téže polohy sondy."""
import time
from build123d import Box, Cylinder, Pos, Rot
from skodacad.ndt.coverage import compute
from skodacad.ndt.devices import Probe, place
from skodacad.ndt.geometry import PartGeometry
from skodacad.ndt.ut import trace_beam
Y = Rot(90, 0, 0)
blok = Pos(0, 0, 30) * Box(200, 60, 60)
SHAPES = {
    "vypuklá stěna (velký kanál R150 zdola)": blok - Pos(20, 0, -130) * Y * Cylinder(150, 80),
    "vydutá stěna (půlkulatina R120)": (Pos(0, 0, -60) * Box(300, 60, 240) & Pos(0, 0, 60) * Y * Cylinder(120, 60)),
}
pr = Probe.angle(beam_angle=45)
for name, part in SHAPES.items():
    geo = PartGeometry(part)
    pl = place(geo, pr, (-10, 0, 60), angle=0)
    print(name, pl.state, "objem", round(part.volume))
    axis = trace_beam(geo, pl, 45, 1)
    print("  osa:", [(tuple(round(v, 1) for v in l.end), l.hit.face.geom_type.name) for l in axis.legs])
    for beta in (40, 42, 44, 46, 48, 50, 53):
        b = trace_beam(geo, pl, beta, 1)
        if len(b.legs) < 2: print("  ", beta, "bez odrazu"); continue
        l = b.legs[1]
        ps = [tuple(a + d*l.length*f for a, d in zip(l.start, l.direction, strict=True)) for f in (.05, .3, .6, .9)]
        out = [compute(geo, pl, points=ps, mode="line", length_mm=0, spread_deg=s, bounces=1, tolerance_mm=0) for s in (6, 20)]
        print("  ", beta, l.hit.face.geom_type.name, [r.states for r in out], [[h and h.leg for h in r.hits] for r in out], f"{sum(r.seconds for r in out):.2f}s")
