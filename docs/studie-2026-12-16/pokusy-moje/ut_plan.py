"""Pokusy ndt-ut: odolnost plánu, přiřazení prvních zásahů při dvou průchodech, kužel za dírou."""
import math
import sys
import time
from dataclasses import replace

from build123d import Box, Cylinder, Pos, Rot

from skodacad.ndt.coverage import compute
from skodacad.ndt.devices import Probe, place
from skodacad.ndt.geometry import PartGeometry
from skodacad.ndt.plan import PassSpec, Planner, PlanOptions, PlanSegment


def face_z(part, z):
    return next(f for f in part.faces() if abs(f.center().Z - z) < 1e-6
                and abs(abs(f.normal_at().Z) - 1) < 1e-6)


def odolnost():
    print("=== A: odolnost (posun řádků o ± půl rozteče) ===")
    part = Pos(0, 0, 10) * Box(80, 60, 20)
    geo = PartGeometry(part)
    top, bottom = face_z(part, 20), face_z(part, 0)
    probe = Probe.straight(10)
    options = PlanOptions(pattern="toward", row_step_mm=10, check_step_mm=5,
                          target_step_mm=5, robustness=True)
    planner = Planner(geo, probe, faces=[bottom], options=options)
    result = planner.run([PassSpec(top, (0, 0, 20), 0.0, 0.0, 0)])
    segs = result.plan.passes[0].segments
    print("řádky:", [(tuple(round(v, 1) for v in s.start), tuple(round(v, 1) for v in s.end))
                      for s in segs])
    print(f"pokryto {result.coverage.covered:.2f} %, program hlásí odolnost "
          f"{result.coverage.robustness[0]:.2f}–{result.coverage.robustness[1]:.2f} %")
    # Nezávisle: celý plán posunutý tuhým posunem (všechny řádky stejným směrem)
    plain = Planner(geo, probe, faces=[bottom], options=replace(options, robustness=False))
    for shift in (5.0, -5.0):
        moved = replace(result.plan, passes=(replace(result.plan.passes[0], segments=tuple(
            PlanSegment((s.start[0], s.start[1] + shift, s.start[2]),
                        (s.end[0], s.end[1] + shift, s.end[2])) for s in segs)),))
        check = plain.check(moved, [top], margins=False)
        cov = plain.coverage(moved, check, [top])
        print(f"tuhý posun všech řádků o {shift:+.0f} mm v Y: pokryto {cov.covered:.2f} %")
    # Jak program řádky skutečně posouvá
    check = result.check
    for shift in (5.0,):
        _, region = planner._region(result.plan, check, 0, shift,
                                    planner._frame(top, (0, 0, 20), 0.0))
        print("středy pásů po posunu +5 podle programu (Y):",
              [round(s[0][1], 1) for s in region.strips])


def prvni_zasahy():
    print("=== B: úseky bez přínosu při dvou průchodech na téže ploše ===")
    part = Pos(0, 0, 10) * Box(110, 40, 20)
    geo = PartGeometry(part)
    top = face_z(part, 20)
    probe = Probe.angle(25, 12, 20, 7, beam_angle=45, bounces=0)
    options = PlanOptions(pattern="toward", row_step_mm=10, check_step_mm=10,
                          target_step_mm=10)
    points = [(x, y, 0.0) for x in (-50, -45, -40, -30, -20, -10, 0, 10, 20, 30, 40, 45, 50)
              for y in (-10.0, 0.0, 10.0)]
    planner = Planner(geo, probe, points=[tuple(map(float, p)) for p in points],
                      options=options)
    specs = [PassSpec(top, (0, 0, 20), 0.0, 45.0, 0), PassSpec(top, (0, 0, 20), 180.0, 45.0, 0)]
    result = planner.run(specs)
    cov = result.coverage
    print("úseků:", [len(p.segments) for p in result.plan.passes],
          "pokryto", round(cov.covered, 2), "%")
    only = [planner._pass_coverage(result.plan, result.check, i, top).percent("covered")
            for i in range(2)]
    print("samotný průchod 1 a 2 [%]:", [round(v, 2) for v in only])
    print("první zásahy podle programu:", cov.segment_hits(result.check))
    useless = result.useless_segments()
    print("úseky bez přínosu podle programu:", useless)
    keep = replace(result.plan, passes=tuple(p for p in (
        replace(p, segments=tuple(s for j, s in enumerate(p.segments) if (i, j) not in useless))
        for i, p in enumerate(result.plan.passes)) if p.segments))
    if useless:
        again = planner.evaluate(keep, [top] * len(keep.passes))
        print("po smazání „bez přínosu“ pokryto", round(again.coverage.covered, 2), "%")


def dva_uhly():
    print("=== D: dva úhly (45° a 70°) z téže plochy a příkaz Smazat úseky bez přínosu ===")
    part = Pos(0, 0, 10) * Box(110, 40, 20)
    geo = PartGeometry(part)
    top = face_z(part, 20)
    probe = Probe.angle(25, 12, 20, 7, beam_angle=45, bounces=0)
    options = PlanOptions(pattern="toward", row_step_mm=10, check_step_mm=10,
                          target_step_mm=10)
    # 3 body dna (zasáhne 45°) a 3 body čela x = 55 ve výšce 15 mm (zasáhne jen 70°)
    points = [(0.0, y, 0.0) for y in (-10.0, 0.0, 10.0)] + [
        (55.0, y, 15.0) for y in (-10.0, 0.0, 10.0)]
    planner = Planner(geo, probe, points=points, options=options)
    result = planner.run([PassSpec(top, (0, 0, 20), 0.0, 45.0, 0),
                          PassSpec(top, (0, 0, 20), 0.0, 70.0, 0)])
    cov = result.coverage
    print("pokryto oběma průchody:", round(cov.covered, 2), "%")
    print("samotný průchod 45° a 70° [%]:",
          [round(planner._pass_coverage(result.plan, result.check, i, top).percent("covered"), 2)
           for i in range(2)])
    print("první zásahy podle programu:", cov.segment_hits(result.check))
    useless = result.useless_segments()
    print("úseky bez přínosu podle programu:", useless)
    print([line for line in result.summary() if "bez přínosu" in line])
    keep = replace(result.plan, passes=tuple(p for p in (
        replace(p, segments=tuple(s for j, s in enumerate(p.segments) if (i, j) not in useless))
        for i, p in enumerate(result.plan.passes)) if p.segments))
    again = planner.evaluate(keep, [top] * len(keep.passes))
    print("po smazání „bez přínosu“ pokryto:", round(again.coverage.covered, 2), "%")


def kuzel():
    print("=== C: rozevření svazku a stín za dírou ===")
    part = Pos(0, 0, 20) * Box(100, 60, 40) - Pos(0, 0, 20) * Rot(90, 0, 0) * Cylinder(5, 80)
    geo = PartGeometry(part)
    probe = Probe.straight(6)
    placed = place(geo, probe, (8, 0, 40), angle=0)
    print("přiložení:", placed.state)
    points = [(0.0, 0.0, 1.0), (1.0, 0.0, 1.0), (16.0, 0.0, 1.0)]
    result = compute(geo, placed, points=points, mode="line", length_mm=0.0, scan_step=1.0,
                     spread_deg=15.0, bounces=0)
    for point, state, hit in zip(points, result.states, result.hits, strict=True):
        d = tuple(b - a for a, b in zip(placed.origin, point, strict=True))
        length = math.sqrt(sum(v * v for v in d))
        ray = geo.cast(placed.origin, d, length)
        free = abs(ray.material_length - length) < 1e-3
        print(f"bod {point}: program {state}; přímka od sondy k bodu: materiál "
              f"{ray.material_length:.2f} z {length:.2f} mm → "
              f"{'volná' if free else 'PŘERUŠENÁ dírou'}")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        t = time.monotonic()
        globals()[name]()
        print(f"({time.monotonic() - t:.1f} s)")
