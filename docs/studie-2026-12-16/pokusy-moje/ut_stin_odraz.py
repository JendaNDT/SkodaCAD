"""Stín po odrazu: rovná stěna proti rozvinutému 2D výpočtu, zakřivená proti přesně vedeným paprskům."""
import math, time
from build123d import Box, Cylinder, Pos, Rot
from skodacad import Document, rebuild
from skodacad.ndt.coverage import compute
from skodacad.ndt.devices import Probe, place
from skodacad.ndt.geometry import PartGeometry
from skodacad.ndt.ut import trace_beam

T, HX, HZ, R = 20, 14, 12, 2  # deska tl. 20, příčná díra Ø4 v x=14, z=12
part = Pos(20, 0, T/2) * Box(160, 60, T) - Pos(HX, 0, HZ) * Rot(90, 0, 0) * Cylinder(R, 80)
geo = PartGeometry(part)
placed = place(geo, Probe.angle(beam_angle=45), (0, 0, T), angle=0)
print("uložení", placed.state)
SP = 12
def free(p, q, holes):
    for c in holes:
        d = (q[0]-p[0], q[1]-p[1]); t = max(0, min(1, ((c[0]-p[0])*d[0]+(c[1]-p[1])*d[1])/(d[0]**2+d[1]**2)))
        if math.hypot(p[0]+t*d[0]-c[0], p[1]+t*d[1]-c[1]) <= R: return False
    return True
beam = trace_beam(geo, placed, 45, 1)
print([(l.index, l.start, l.end, l.certain) for l in beam.legs])
def want(x, z):
    out = False
    o = (0, T); ax = (math.sin(math.pi/4), -math.cos(math.pi/4)); L = T*math.sqrt(2)
    for n, q in ((1, (x, z)), (2, (x, -z))):
        v = (q[0]-o[0], q[1]-o[1]); s = v[0]*ax[0]+v[1]*ax[1]; h = abs(v[0]*ax[1]-v[1]*ax[0])
        if not (n-1)*L <= s <= n*L or h > s*math.tan(math.radians(SP)): continue
        out |= free(o, q, [(HX, HZ), (HX, -HZ)])
    return "covered" if out else "uncovered"
pts = [(x+.13, 0.0, z+.17) for x in range(0, 50) for z in range(0, T)]
pts = [p for p in pts if math.hypot(p[0]-HX, p[2]-HZ) > R+.01]
t = time.monotonic()
r = compute(geo, placed, points=pts, mode="line", length_mm=0, spread_deg=SP, bounces=1, tolerance_mm=0)
bad = [(p, a, want(p[0], p[2])) for p, a in zip(pts, r.states) if a != want(p[0], p[2])]
print({s: r.states.count(s) for s in set(r.states)}, "odraz", sum(h is not None and h.leg == 2 for h in r.hits), "stín", r.assumptions["shadowed_samples"], "neshod", len(bad), bad[:5], f"{r.seconds:.1f}s")

tube = PartGeometry(rebuild(Document.load("examples/ndt/trubka.json")).part)
pr = Probe.angle(beam_angle=45)
for ang, name in ((0, "podél"), (90, "napříč")):
    pl = place(tube, pr, (0, 0, 57.15), angle=ang)
    if not pl.ok: print(name, pl.state, pl.text[:80] if hasattr(pl, "text") else "")
    for beta in (40, 42, 44, 45.5, 47, 49):
        b = trace_beam(tube, pl, beta, 1)
        if len(b.legs) < 2: print(name, beta, "bez odrazu", b.reasons); continue
        l = b.legs[1]
        ps = [tuple(a + d*l.length*f for a, d in zip(l.start, l.direction)) for f in (.1, .4, .8)]
        r = compute(tube, pl, points=ps, mode="line", length_mm=0, spread_deg=6, bounces=1, tolerance_mm=0, beta=45, angle_deg=ang)
        r2 = compute(tube, pl, points=ps, mode="line", length_mm=0, spread_deg=0.4, bounces=1, tolerance_mm=0, beta=45, angle_deg=ang)
        print(name, beta, r.states, [h and h.leg for h in r.hits], "| rozevření 0,4:", r2.states, r.positions, r.valid_positions, r.uncertain_positions)
