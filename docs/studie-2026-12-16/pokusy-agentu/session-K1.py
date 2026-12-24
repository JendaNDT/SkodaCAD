"""Pokus session-K1: mapa pokrytí UT na pozadí a sonda ukázané varianty (_probe_override).

Část A (jako okno, s pomocným procesem): návrh poloh na pozadí -> Ukázat variantu, jejíž
sonda má jiný úhel/odrazy než sonda studie -> Spočítat pokrytí na pozadí se stejnými
volbami, jaké posílá panel NDT (bez ``bounces``) -> jakou sondu mapa opravdu použila?
Srovnání: tentýž výpočet synchronně ve stejném stavu okna a se sondou studie na stejném místě.

Část B (synchronně): mapa spočítaná pro variantu X, pak Ukázat variantu Y na stejné poloze
a se stejným směrem, ale s jinou sondou -> je stará mapa dál vydávaná za platnou?

Nic se nezapisuje do repozitáře; ukázka se čte jako šablona.
"""
import os
import sys
import time

os.environ["SKODACAD_HOME"] = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
sys.dont_write_bytecode = True

from build123d import Vector  # noqa: E402

from skodacad.session import ModelSession  # noqa: E402
from skodacad.worker import BackgroundRebuilder  # noqa: E402

ACCESS = {"step_mm": 40, "direction_step_deg": 90, "bounces": (0, 1), "angles": (60,)}
# Stejná sada voleb, jakou posílá panel NDT (ndt_panel._coverage_options) – bez "bounces".
COVERAGE = {"mode": "face", "step_mm": 10.0, "spread_deg": 0.0, "length_mm": 50.0,
            "convergence": False}


def face_at(part, x, y, z):
    point = Vector(x, y, z)
    return min(part.faces(), key=lambda face: face.distance_to(point))


def probe_text(probe) -> str:
    if isinstance(probe, dict):
        return f"beta={probe.get('beam_angle')} odrazy={probe.get('bounces')}"
    return f"beta={probe.beam_angle} odrazy={probe.bounces}"


def map_text(found) -> str:
    return (f"sonda v mapě [{probe_text(found.assumptions['probe'])}], "
            f"pokryto {found.percent('covered'):.2f} %, nepokryto "
            f"{found.percent('uncovered'):.2f} %, nejisté {found.percent('uncertain'):.2f} %, "
            f"poloh {found.positions} (platných {found.valid_positions})")


def variant_text(rank, found) -> str:
    v = found.variant
    at = found.best_reference["face"]["at"] if found.best_reference else None
    return (f"č. {rank}: beta={v.beta} odrazy={v.bounces} směr={v.direction!r} "
            f"úhel={v.angle_deg} pokryto={found.covered:.2f} % poloha={at}")


def part_a() -> None:
    print("=== Část A: výpočet na pozadí (jako okno) ===")
    runner = BackgroundRebuilder()
    try:
        s = ModelSession(runner)
        s.open_template("examples/ndt/zebro.json")
        assert s.wait(120)
        study = s.ndt_probe("s1")
        print("sonda studie s1:", probe_text(study))
        contact = s.ndt_access_contact([face_at(s.result.part, 50, 0, 20).wrapped])
        started = time.perf_counter()
        assert s.start_ndt_access("s1", ACCESS, contact) is None
        assert s.wait(240), "návrh poloh se nestihl"
        access = s.ndt_access
        print(f"návrh poloh na pozadí: {len(access.variants)} variant za "
              f"{time.perf_counter() - started:.1f} s; chyba: {s.failure!r}")
        # Varianta s jinou sondou než má studie (jiný úhel i odrazy), nejlépe směrem k cíli.
        different = [(rank, f) for rank, f in enumerate(access.variants)
                     if f.best_reference is not None
                     and (f.variant.beta, f.variant.bounces) != (study.beam_angle, study.bounces)]
        both = [(rank, f) for rank, f in different
                if f.variant.beta != study.beam_angle and f.variant.bounces != study.bounces]
        rank, found = max(both or different, key=lambda item: item[1].covered)
        print("ukázaná varianta:", variant_text(rank, found))

        placed = s.show_ndt_access_variant(rank)
        print("po Ukázat variantu: přiložená sonda", probe_text(placed.probe),
              "| sonda studie", probe_text(s.ndt_probe("s1")),
              "| ndt_probe_preview", probe_text(s.ndt_probe_preview)
              if s.ndt_probe_preview is not None else None)

        started = time.perf_counter()
        assert s.start_ndt_coverage(**COVERAGE) is None
        print("coverage_pending:", s.coverage_pending)
        assert s.wait(240), "mapa se nestihla"
        background = s.ndt_coverage
        print(f"mapa z pozadí za {time.perf_counter() - started:.1f} s; chyba: {s.failure!r}; "
              f"ndt_coverage vrací mapu: {background is not None}")
        now = s.ndt_placement
        print("  stav okna po doběhnutí: přiložená sonda", probe_text(now.probe),
              "| ukázka trvá:", s.ndt_probe_preview is not None)
        print("  mapa z pozadí:", map_text(background))
        same = (background.assumptions["probe"]["beam_angle"] == now.probe.beam_angle
                and background.assumptions["probe"]["bounces"] == now.probe.bounces)
        print("  sonda v mapě = sonda přiložená v okně:", same)
        print("  řádky sondy v mapě (device_lines):", background.assumptions.get("device_lines"))

        # Srovnání 1: tentýž výpočet synchronně ve stejném stavu (používá přiloženou sondu).
        direct = s.compute_ndt_coverage(**COVERAGE)
        print("  synchronně ve stejném stavu:", map_text(direct))
        # Srovnání 2: sonda studie ručně na stejné místo a směr (ukázka se zruší).
        request = s.ndt_placement_request
        at = request[1]["face"]["at"]
        face = face_at(s.result.part, *at)
        s.place_ndt_probe("s1", [face.wrapped], tuple(at), request[2])
        print("  ruční přiložení sondy studie na totéž místo: přiložená sonda",
              probe_text(s.ndt_placement.probe), "| ukázka:", s.ndt_probe_preview)
        plain = s.compute_ndt_coverage(**COVERAGE)
        print("  synchronně se sondou studie:", map_text(plain))
        print("  stavy míst: pozadí == sonda studie:", background.states == plain.states,
              "| pozadí == ukázaná sonda:", background.states == direct.states,
              "| liší se míst (pozadí × ukázaná):",
              sum(a != b for a, b in zip(background.states, direct.states, strict=True)),
              "z", len(direct.states))
    finally:
        runner.close()


def part_b() -> None:
    print("=== Část B: klíč mapy bez sondy ukázky (synchronně) ===")
    s = ModelSession()
    s.open_template("examples/ndt/zebro.json")
    study = s.ndt_probe("s1")
    contact = s.ndt_access_contact([face_at(s.result.part, 50, 0, 20).wrapped])
    access = s.compute_ndt_access("s1", ACCESS, contact)
    pairs = []
    for i, a in enumerate(access.variants):
        for j, b in enumerate(access.variants):
            if i >= j or a.best_reference is None or b.best_reference is None:
                continue
            if (repr(a.best_reference) == repr(b.best_reference)
                    and a.variant.angle_deg == b.variant.angle_deg
                    and (a.variant.beta, a.variant.bounces) != (b.variant.beta, b.variant.bounces)):
                pairs.append((abs(a.covered - b.covered), i, j))
    print("dvojice variant se stejnou polohou a směrem, ale jinou sondou:",
          [(i, j) for _, i, j in sorted(pairs, reverse=True)])
    _, first, second = max(pairs)
    # X = varianta, která není sondou studie (aby ukázka opravdu platila).
    is_study = lambda f: (f.variant.beta, f.variant.bounces) == (study.beam_angle, study.bounces)  # noqa: E731
    if is_study(access.variants[first]):
        first, second = second, first
    x, y = access.variants[first], access.variants[second]
    print("X:", variant_text(first, x))
    print("Y:", variant_text(second, y))

    s.show_ndt_access_variant(first)
    print("Ukázat X: přiložená sonda", probe_text(s.ndt_placement.probe))
    map_x = s.compute_ndt_coverage(**COVERAGE)
    print("  mapa pro X:", map_text(map_x))
    request_x = repr(s.ndt_placement_request)

    s.show_ndt_access_variant(second)
    print("Ukázat Y: přiložená sonda", probe_text(s.ndt_placement.probe),
          "| žádost o přiložení stejná jako u X:", repr(s.ndt_placement_request) == request_x)
    kept = s.ndt_coverage
    print("  ndt_coverage po Ukázat Y:", "žádná (mapa zneplatněna)" if kept is None
          else "vrací mapu; je to táž mapa X: " + str(kept is map_x))
    if kept is not None:
        print("  platná mapa:", map_text(kept))
        print("  sonda v mapě = sonda přiložená v okně:",
              (kept.assumptions["probe"]["beam_angle"], kept.assumptions["probe"]["bounces"])
              == (s.ndt_placement.probe.beam_angle, s.ndt_placement.probe.bounces))
    map_y = s.compute_ndt_coverage(**COVERAGE)
    print("  nově spočítaná mapa pro Y:", map_text(map_y))
    print("  liší se míst (stará mapa × správná pro Y):",
          sum(a != b for a, b in zip(map_x.states, map_y.states, strict=True)),
          "z", len(map_y.states))


if __name__ == "__main__":
    started = time.perf_counter()
    part_a()
    part_b()
    print(f"celkem {time.perf_counter() - started:.1f} s")
