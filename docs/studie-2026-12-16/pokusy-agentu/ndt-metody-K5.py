"""Pokus ndt-metody-K5: moduly NDT sahají na privátní jména jiných modulů.

A) dnešní chování: privátní funkce obalím počítadlem (jen v paměti) a pustím skutečný výpočet
   dané větve – volá se opravdu?
B) „přejmenování“ napodobím jen v paměti tohoto procesu (soubory repozitáře se nemění):
   jméno smažu z modulu / třídy a pustím větev, která ho potřebuje, i větev, která ne.
C) PT: thickness_map._Surface se bere už při importu modulu – zkouška v čistém podprocesu.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import time

HOME = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
os.environ.setdefault("SKODACAD_HOME", HOME)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
NDT = "examples/ndt"


def load(name: str, change=None) -> dict:
    """Ukázka (jen čtení) jako slovník s otisky studií pro případně upravený recept."""
    from skodacad.document import Document
    from skodacad.ndt.study import part_fingerprint

    with open(f"{NDT}/{name}", encoding="utf-8") as stream:
        data = json.load(stream)
    if change is not None:
        change(data)
    fingerprint = part_fingerprint(Document.from_dict(copy.deepcopy(data)))
    for study in data["ndt"]["studies"]:
        study["part"] = fingerprint
    return data


def session_of(data: dict):
    from skodacad.document import Document
    from skodacad.session import ModelSession

    session = ModelSession()
    session.document = Document.from_dict(copy.deepcopy(data))
    session.rebuild()
    return session


def quick_rt(data: dict) -> None:
    for study in data["ndt"]["studies"]:
        if study["method"] == "RT":
            study["rt"] = {**study["rt"], "step_mm": 5, "image_step_mm": 20}


def counted(owner, name: str, calls: list):
    original = getattr(owner, name)

    def wrapper(*args, **kwargs):
        calls.append(name)
        return original(*args, **kwargs)

    setattr(owner, name, wrapper)
    return original


def main() -> int:
    import skodacad.ndt.pt as pt
    import skodacad.ndt.volume_coverage as volume_coverage
    import skodacad.thickness_map as thickness_map
    from skodacad.document import DocumentError
    from skodacad.ndt.design import Design, baseline, evaluate
    from skodacad.session import ModelSession

    weld = load("cilove_objemy/tupy_svar_objem.json", quick_rt)
    hole = load("otvor.json", quick_rt)

    # --- A) dnešní chování -------------------------------------------------------------
    print("== A) volají se privátní jména při skutečném výpočtu?")
    calls: list[str] = []
    real_sample = counted(volume_coverage, "_sample_volume", calls)
    started = time.monotonic()
    result = session_of(weld).compute_ndt_rt("s2")
    print(f"RT objem svaru (s2, krok 5 mm): druh {result.kind}, buněk {len(result.samples)}, "
          f"{time.monotonic() - started:.1f} s; volání volume_coverage._sample_volume: "
          f"{calls.count('_sample_volume')}")
    calls.clear()
    result = session_of(hole).compute_ndt_rt("s2")
    print(f"RT plochy (otvor s2): druh {result.kind}, míst {len(result.samples)}; volání "
          f"_sample_volume: {calls.count('_sample_volume')}")
    volume_coverage._sample_volume = real_sample

    rib = ModelSession()
    rib.open(f"{NDT}/zebro.json")  # jen čtení; plán se ukládá do paměti, ne do souboru
    rib.set_ndt_device("s1", {"kind": "angle", "length": 40, "width": 20, "front": 12,
                              "beam_angle": 45, "height": 25, "bounces": 0,
                              "max_gap": 0.5, "reserve": 5})
    started = time.monotonic()
    rib.compute_ndt_plan("s1", passes=[{
        "face": {"at": [50, 0, 20], "normal": [0, 0, 1], "type": "plane"},
        "point": [50, 0, 20], "angle_deg": 180, "beta": 45, "bounces": 0}],
        options={"row_step_mm": 25})
    print(f"UT plán desky se žebrem sestaven za {time.monotonic() - started:.1f} s, soubor "
          f"ukázky beze změny: dirty={rib.dirty}, path={rib.path}")
    rib_data = rib.document.to_dict()
    design = Design.from_dict({"study": "s1", "parameters": [{"name": "s", "values": [50]}],
                               "options": {"verify": False}})
    base = baseline(rib_data, design)
    calls.clear()
    real_run = counted(ModelSession, "_run_plan", calls)
    started = time.monotonic()
    original = evaluate(base, design, 0, {})
    print(f"návrh s UT plánem, původní díl: stav {original.status}, cílová studie "
          f"{original.target.status}, dobrý stav {original.target.good_pct:.2f} %, "
          f"{time.monotonic() - started:.1f} s; volání ModelSession._run_plan z návrhu: "
          f"{calls.count('_run_plan')}")
    ModelSession._run_plan = real_run
    print("pt._Surface je thickness_map._Surface:", pt._Surface is thickness_map._Surface)

    # --- B) napodobené přejmenování (jen v paměti) --------------------------------------
    print("\n== B) napodobené přejmenování (jen v paměti procesu)")
    volume_coverage._sample_volume_prejmenovano = volume_coverage._sample_volume
    del volume_coverage._sample_volume
    try:
        import importlib

        import skodacad.ndt.rt as rt

        importlib.reload(rt)  # import modulu rt projde i bez _sample_volume?
        print("import skodacad.ndt.rt po přejmenování: OK")
        result = session_of(hole).compute_ndt_rt("s2")
        print(f"RT plochy (otvor s2) po přejmenování: OK, míst {len(result.samples)}")
        try:
            session_of(weld).compute_ndt_rt("s2")
            print("RT objem svaru po přejmenování: OK (nečekané)")
        except DocumentError as exc:
            print("RT objem svaru po přejmenování: DocumentError:", exc)
        audit = session_of(weld).compute_ndt_audit(["s2"])
        entry = next(e for e in audit.entries if e.study_id == "s2")
        print(f"audit téže studie: stav {entry.status!r}, důvod: {entry.reason}")
    finally:
        volume_coverage._sample_volume = volume_coverage._sample_volume_prejmenovano
        del volume_coverage._sample_volume_prejmenovano

    ModelSession._run_plan_prejmenovano = ModelSession._run_plan
    del ModelSession._run_plan
    try:
        variant = evaluate(base, design, 0, {})
        print(f"návrh s UT plánem po přejmenování _run_plan: stav varianty {variant.status!r}, "
              f"důvody: {variant.reasons}")
        check = Design.from_dict({"study": "s1", "parameters": [{"name": "s", "values": [50]}],
                                  "options": {"verify": False, "ut": "check"}})
        variant = evaluate(baseline(rib_data, check), check, 0, {})
        print(f"tentýž návrh s volbou UT „jen ověřit plán“ (větev bez _run_plan): stav "
              f"{variant.status!r}, cílová studie {variant.target.status!r}")
    finally:
        ModelSession._run_plan = ModelSession._run_plan_prejmenovano
        del ModelSession._run_plan_prejmenovano

    # --- C) PT: import v čistém podprocesu ----------------------------------------------
    print("\n== C) thickness_map._Surface: čistý podproces, jméno smazané před importem PT")
    code = ("import skodacad.thickness_map as t\n"
            "t._Surface_prejmenovano = t._Surface\n"
            "del t._Surface\n"
            "try:\n"
            "    import skodacad.ndt.pt\n"
            "    print('import skodacad.ndt.pt: OK')\n"
            "except ImportError as exc:\n"
            "    print('import skodacad.ndt.pt: ImportError:', exc)\n"
            "try:\n"
            "    import skodacad.session\n"
            "    print('import skodacad.session: OK')\n"
            "except ImportError as exc:\n"
            "    print('import skodacad.session: ImportError:', exc)\n")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          timeout=120, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    print(done.stdout.strip() or done.stderr.strip()[-600:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
