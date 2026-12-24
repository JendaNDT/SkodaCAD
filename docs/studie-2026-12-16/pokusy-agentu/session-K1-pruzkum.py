"""Průzkum pro session-K1: jaké varianty dá rychlý návrh poloh na zebro.json (synchronně)."""
import os
import sys
import time

os.environ["SKODACAD_HOME"] = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
sys.dont_write_bytecode = True

from build123d import Vector  # noqa: E402

from skodacad.session import ModelSession  # noqa: E402


def face_at(part, x, y, z):
    point = Vector(x, y, z)
    return min(part.faces(), key=lambda face: face.distance_to(point))


if __name__ == "__main__":
    options = eval(sys.argv[1]) if len(sys.argv) > 1 else {
        "step_mm": 40, "direction_step_deg": 90, "bounces": (0,), "angles": (60,)}
    s = ModelSession()
    s.open_template("examples/ndt/zebro.json")
    probe = s.ndt_probe("s1")
    print("sonda studie:", probe.kind, "beta", probe.beam_angle, "odrazy", probe.bounces)
    print("cíl studie:", s.ndt_study("s1").get("target"))
    contact = s.ndt_access_contact([face_at(s.result.part, 50, 0, 20).wrapped])
    started = time.perf_counter()
    result = s.compute_ndt_access("s1", options, contact)
    print(f"návrh poloh za {time.perf_counter() - started:.1f} s; variant {len(result.variants)}, "
          f"vyřazených {len(result.rejected)}")
    for rank, found in enumerate(result.variants):
        v = found.variant
        at = found.best_reference["face"]["at"] if found.best_reference else None
        print(f"  {rank}: beta={v.beta} odrazy={v.bounces} směr={v.direction!r} "
              f"úhel={v.angle_deg} pokryto={found.covered:.2f} % nejlepší poloha={at}")
