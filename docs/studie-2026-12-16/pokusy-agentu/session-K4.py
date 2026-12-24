"""Pokus session-K4: mezipaměti kreseb s klíčem id() objektu, které open/new_document nemažou.

1) Stav po open(): přežije nastavení řezu a mezipaměť řezu s klíčem id() starého dílu?
   Je starý díl opravdu uvolněný (weakref)?
2) Skutečný zásah: s řezem zapnutým střídavě otevírám dva soubory (stejná stavba, jiná
   tloušťka 10 / 20 mm) a po každém otevření se ptám na ``session.section`` jako okno.
   Zastaralý zásah = řez vrácený pro nově otevřený díl má objem řezu STARÉHO dílu.
   Totéž s pomocným procesem (jako okno) a se dvěma stavbou různými díly.
3) Stejný mechanismus u náhledu objemového cíle NDT (klíč id(dílu) + cíl + rovina).

Soubory modelů si zapisuji do scratchpadu; do repozitáře se nezapisuje nic.
"""
import gc
import json
import os
import sys
import time
import weakref
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(SCRATCH / "home")
sys.dont_write_bytecode = True

from skodacad.document import Document  # noqa: E402
from skodacad.session import ModelSession  # noqa: E402
from skodacad.worker import BackgroundRebuilder  # noqa: E402

FOLDER = SCRATCH / "session-K4-modely"


def plate(name: str, t: float) -> dict:
    return {"format": "skodacad", "version": 1, "name": name, "units": "mm",
            "parameters": {"L": 100, "W": 60, "t": t},
            "features": [
                {"id": "obrys", "type": "sketch", "plane": "XY",
                 "elements": [{"shape": "rectangle", "width": "L", "height": "W"}]},
                {"id": "telo", "type": "extrude", "sketch": "obrys", "distance": "t"}]}


def write(name: str, data: dict) -> Path:
    FOLDER.mkdir(parents=True, exist_ok=True)
    path = FOLDER / name
    path.write_text(json.dumps(Document.from_dict(data).to_dict(), ensure_ascii=False, indent=1),
                    encoding="utf-8")
    return path


def part_1(v1: Path, v2: Path) -> None:
    print("=== 1) Co zůstane po open() ===")
    s = ModelSession()
    s.open(v1)
    s.set_section_axis("Y", 0.0)
    old_id = id(s.result.part)
    old_ref = weakref.ref(s.result.part)
    print(f"  deska 10: objem dílu {s.result.part.volume:.0f}, objem řezu "
          f"{s.section.part.volume:.0f}; klíč mezipaměti řezu = (id dílu, rovina): "
          f"{s._section_cache[0][0] == old_id}")
    s.open(v2)
    print(f"  po open(deska 20): nastavení řezu přežilo: {s.section_settings is not None}; "
          f"mezipaměť řezu přežila: {s._section_cache is not None}; "
          f"její klíč drží id starého dílu: {s._section_cache[0][0] == old_id}")
    print(f"  starý díl je uvolněný (weakref mrtvý): {old_ref() is None}; "
          f"nový díl má stejné id jako starý: {id(s.result.part) == old_id}")
    volume = s.section.part.volume
    print(f"  session.section pro desku 20: objem řezu {volume:.0f} "
          f"(správně {s.result.part.volume / 2:.0f}) → "
          f"{'ZASTARALÝ řez staré desky' if abs(volume - s.result.part.volume / 2) > 1 else 'správně'}")
    s.new_document()
    print(f"  po new_document(): nastavení řezu přežilo: {s.section_settings is not None}; "
          f"mezipaměť řezu přežila: {s._section_cache is not None}")


def cycle(s: ModelSession, paths: list[Path], count: int, wait: bool) -> tuple[int, int, list]:
    """Střídavě otevírá soubory; vrací (zásahů id, zastaralých řezů, příklady)."""
    same_id = stale = 0
    examples = []
    last_id = None
    for index in range(count):
        path = paths[index % len(paths)]
        s.open(path)
        if wait:
            assert s.wait(60)
        part_id = id(s.result.part)
        cached_id = s._section_cache[0][0] if s._section_cache else None
        hit = cached_id == part_id  # mezipaměť (ze starého dílu) má stejné id jako nový díl
        expected = s.result.part.volume / 2
        got = s.section.part.volume  # tak se ptá okno (display_part)
        if hit:
            same_id += 1
        if abs(got - expected) > 1.0:
            stale += 1
            if len(examples) < 3:
                examples.append((index, path.name, round(got), round(expected),
                                 part_id == last_id))
        last_id = part_id
    return same_id, stale, examples


def part_2(v1: Path, v2: Path, other: Path) -> None:
    print("=== 2) Skutečný zásah mezipaměti řezu při střídavém otevírání ===")
    for label, paths, count in (("stejná stavba, t 10 / 20 (synchronně)", [v1, v2], 200),
                                ("různá stavba: deska 10 / příruba (synchronně)",
                                 [v1, other], 100)):
        s = ModelSession()
        s.open(paths[0])
        s.set_section_axis("Y", 0.0)
        started = time.perf_counter()
        same_id, stale, examples = cycle(s, paths[::-1] + paths, count, wait=False)
        print(f"  {label}: {count} otevření za {time.perf_counter() - started:.1f} s → "
              f"nový díl dostal id z klíče mezipaměti {same_id}×, zastaralý řez vrácen {stale}×")
        for example in examples:
            print(f"    např. otevření č. {example[0]} ({example[1]}): objem řezu {example[2]}, "
                  f"správně {example[3]}")
    runner = BackgroundRebuilder()
    try:
        s = ModelSession(runner)
        s.open(v1)
        assert s.wait(120)
        s.set_section_axis("Y", 0.0)
        started = time.perf_counter()
        same_id, stale, examples = cycle(s, [v2, v1], 60, wait=True)
        print(f"  stejná stavba, t 10 / 20 (s pomocným procesem jako okno): 60 otevření za "
              f"{time.perf_counter() - started:.1f} s → stejné id {same_id}×, "
              f"zastaralý řez vrácen {stale}×")
        for example in examples:
            print(f"    např. otevření č. {example[0]} ({example[1]}): objem řezu {example[2]}, "
                  f"správně {example[3]}")
    finally:
        runner.close()


def part_3() -> None:
    print("=== 3) Náhled objemového cíle NDT (klíč id(dílu), cíl, rovina) ===")
    source = json.loads(Path("examples/ndt/cilove_objemy/tupy_svar_objem.json")
                        .read_text(encoding="utf-8"))
    names = sorted(source.get("parameters", {}))
    print(f"  parametry ukázky: {source.get('parameters')}")
    paths = []
    for label, change in (("a", {}), ("b", {"B": 60})):  # kratší plech: svar z dílu vyčnívá
        data = json.loads(json.dumps(source))
        applied = {k: v for k, v in change.items() if k in data.get("parameters", {})}
        data["parameters"].update(applied)
        paths.append(write(f"svar-{label}.json", data))
    if "B" not in names:
        print("  ukázka nemá parametr B – část 3 vynechána")
        return
    s = ModelSession()
    s.open(paths[0])
    study = s.document.ndt["studies"][0]["id"]
    stale = same = 0
    volumes = {}
    for index in range(80):
        path = paths[(index + 1) % 2]
        s.open(path)
        part_id = id(s.result.part)
        cached = s._target_preview_cache[0][0] if s._target_preview_cache else None
        preview = s.ndt_target_preview(study)
        volume = round(preview[0].volume, 3) if preview else None
        fresh_key = path.name
        if cached == part_id:
            same += 1
        if fresh_key in volumes and volumes[fresh_key] != volume:
            stale += 1
        elif cached != part_id:
            volumes[fresh_key] = volume  # poctivě spočítaná hodnota pro tento soubor
        del preview
    print(f"  objem náhledu cíle podle souboru (čerstvě spočítaný): {volumes}")
    print(f"  80 otevření: stejné id {same}×, zastaralý náhled cíle vrácen {stale}×")


if __name__ == "__main__":
    gc.collect()
    v1 = write("deska-10.json", plate("Deska 10", 10))
    v2 = write("deska-20.json", plate("Deska 20", 20))
    other = Path("examples/priruba.json")
    part_1(v1, v2)
    part_2(v1, v2, other)
    part_3()
