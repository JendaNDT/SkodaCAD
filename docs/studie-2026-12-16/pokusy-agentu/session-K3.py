"""Pokus session-K3: úprava, která nemění geometrii (název dílu, název/poznámka jiné studie,
popisové pole výkresu), spustí celý přepočet dílu a zneplatní spočítané pohledy NDT.

Počítadlo: obal kolem skodacad.session.rebuild jen měří (počet volání a čas), nic nemění.
Ukázky se jen čtou (open_template), nic se neukládá.
"""
import dataclasses
import os
import sys
import time

os.environ["SKODACAD_HOME"] = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
sys.dont_write_bytecode = True

from build123d import Vector  # noqa: E402

import skodacad.session as session_module  # noqa: E402
from skodacad.document import DocumentError  # noqa: E402
from skodacad.ndt.pt import PtSettings  # noqa: E402
from skodacad.session import ModelSession  # noqa: E402

CALLS: list[float] = []
_original_rebuild = session_module.rebuild


def _counted_rebuild(document, *args, **kwargs):
    started = time.perf_counter()
    try:
        return _original_rebuild(document, *args, **kwargs)
    finally:
        CALLS.append(time.perf_counter() - started)


session_module.rebuild = _counted_rebuild


def face_at(part, x, y, z):
    point = Vector(x, y, z)
    return min(part.faces(), key=lambda face: face.distance_to(point))


def edit(session: ModelSession, title: str, change) -> None:
    """Provede úpravu a vypíše, co udělala s přepočtem a výsledkem."""
    before, count = session.result, len(CALLS)
    signature, volume = before.model_signature, before.part.volume
    started = time.perf_counter()
    change()
    took = time.perf_counter() - started
    after = session.result
    print(f"  úprava „{title}“: přepočtů dílu +{len(CALLS) - count} "
          f"(trval {sum(CALLS[count:]):.2f} s, celá úprava {took:.2f} s); "
          f"nový objekt výsledku: {after is not before}; "
          f"otisk geometrie stejný: {after.model_signature == signature}; "
          f"objem stejný: {abs(after.part.volume - volume) < 1e-9}")


def part_1() -> None:
    print("=== 1) otvor.json: mapa RT, pokrytí UT, audit a přiložená sonda → přejmenování dílu ===")
    s = ModelSession()
    s.open_template("examples/ndt/otvor.json")
    s.set_ndt_rt_settings("s2", dataclasses.replace(s.ndt_rt_settings("s2"), step_mm=10,
                                                    image_step_mm=20))
    started = time.perf_counter()
    rt = s.compute_ndt_rt("s2")
    print(f"  mapa RT spočítaná za {time.perf_counter() - started:.1f} s ({len(rt.samples)} míst)")
    s.place_ndt_probe("s1", [face_at(s.result.part, 60, 0, 20).wrapped], (60, 0, 20))
    placement = s.ndt_placement
    coverage = s.compute_ndt_coverage(mode="line", step_mm=10, length_mm=10)
    started = time.perf_counter()
    audit = s.compute_ndt_audit(include=["s2"])
    print(f"  audit (jen s2) za {time.perf_counter() - started:.1f} s")
    rt = s.ndt_rt_map  # audit mapu RT spočítal znovu – beru tu platnou
    print(f"  před úpravou platí: mapa RT {s.ndt_rt_map is not None}, pokrytí UT "
          f"{s.ndt_coverage is coverage}, audit {s.ndt_audit is audit}, přiložení "
          f"{s.ndt_placement is placement}; studie {[(r.id, r.state) for r in s.ndt_studies]}")
    edit(s, "název dílu (set_info name)", lambda: s.set_info(name="Deska s otvorem – nový název"))
    print(f"  po úpravě: ndt_rt_map={'platí' if s.ndt_rt_map is rt else s.ndt_rt_map}, "
          f"ndt_coverage={'platí' if s.ndt_coverage is coverage else s.ndt_coverage}, "
          f"ndt_audit={'platí' if s.ndt_audit is audit else s.ndt_audit}, "
          f"přiložení je týž objekt: {s.ndt_placement is placement} "
          f"(nové přiložení existuje: {s.ndt_placement is not None}); "
          f"studie {[(r.id, r.state) for r in s.ndt_studies]}")
    try:
        s.export_ndt_rt("/tmp/claude-0/s/881969570313/scratchpad/pokusy/home/rt-K3.csv")
        print("  export mapy RT: prošel")
    except DocumentError as exc:
        print(f"  export mapy RT po přejmenování: DocumentError: {exc}")
    edit(s, "popis dílu (set_info description)", lambda: s.set_info(description="jen popis"))
    edit(s, "popisové pole výkresu", lambda: s.set_drawing_title_block(
        "V-001", "A", "J. N.", "2026-12-16"))
    edit(s, "název jiné studie (s1)", lambda: s.rename_ndt_study("s1", "UT – jiný název"))
    edit(s, "poznámka jiné studie (s1)", lambda: s.set_ndt_note("s1", "jen poznámka"))


def part_2() -> None:
    print("=== 2) sterbina.json: mapa PT studie s1 → přejmenování JINÉ studie (s2) ===")
    s = ModelSession()
    s.open_template("examples/ndt/sterbina.json")
    s.set_ndt_pt_settings("s1", PtSettings(step_mm=20))
    started = time.perf_counter()
    pt = s.compute_ndt_pt("s1")
    print(f"  mapa PT spočítaná za {time.perf_counter() - started:.1f} s "
          f"({len(pt.samples)} vzorků); platí: {s.ndt_pt_map is pt}")
    record = repr(s.ndt_study("s1"))
    edit(s, "název jiné studie (s2)", lambda: s.rename_ndt_study("s2", "PT stěn – nový název"))
    print(f"  záznam studie s1 beze změny: {repr(s.ndt_study('s1')) == record}; "
          f"po úpravě ndt_pt_map={'platí' if s.ndt_pt_map is pt else s.ndt_pt_map}")


def part_3() -> None:
    print("=== 3) deska.json: mapa MT studie s2 → poznámka u JINÉ studie (s1) ===")
    s = ModelSession()
    s.open_template("examples/ndt/deska.json")
    s.set_ndt_mt_settings("s2", {"step_mm": 25, "center_step_mm": 50, "apply": False,
                                 "inspect": False})
    started = time.perf_counter()
    mt = s.compute_ndt_mt("s2")
    print(f"  mapa MT spočítaná za {time.perf_counter() - started:.1f} s; platí: "
          f"{s.ndt_mt_map is mt}")
    edit(s, "poznámka jiné studie (s1)", lambda: s.set_ndt_note("s1", "jen poznámka"))
    print(f"  po úpravě ndt_mt_map={'platí' if s.ndt_mt_map is mt else s.ndt_mt_map}")


def part_4() -> None:
    print("=== 4) cena: přejmenování dílu u pomalejších modelů (synchronně) ===")
    for path in ("examples/kryt.json", "examples/drzak_loziska.json"):
        s = ModelSession()
        started = time.perf_counter()
        s.open_template(path)
        print(f"  {path}: otevření (1 přepočet) {time.perf_counter() - started:.2f} s")
        edit(s, "název dílu", lambda s=s: s.set_info(name="Jiný název"))
    s = ModelSession()
    s.new_document()
    s.add_feature("sketch")
    s.add_feature("extrude")
    started = time.perf_counter()
    s.add_feature("hole", values={"size": "M5", "through_all": True, "modeled_thread": True})
    print(f"  blok 40×30×10 s vymodelovaným závitem M5: přidání díry {time.perf_counter() - started:.2f} s")
    edit(s, "název dílu", lambda: s.set_info(name="Deska se závitem"))


if __name__ == "__main__":
    part_1()
    print()
    part_2()
    print()
    part_3()
    print()
    part_4()
