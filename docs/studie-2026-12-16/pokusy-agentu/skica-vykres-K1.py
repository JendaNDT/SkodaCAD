"""Pokus skica-vykres-K1: souhrn mapy tloušťky „vyhovuje“, i když část bodů změřit nešla.

Díl: deska 60 × 40 × 10 mm s ostrou V drážkou zespodu (hloubka 9 mm, stěny 20° od svislice).
Nad špičkou drážky zbývá stěna 1 mm. Paprsek shora tam ale dopadne na strmou stěnu drážky
(natočenou o 70°), takže místo zůstane „šedé“ (nezměřeno).
Mez mapy = 5 mm.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")

MODEL = {
    "format": "skodacad",
    "version": 13,
    "name": "K1 deska s V drážkou",
    "units": "mm",
    "material": "ocel",
    "parameters": {},
    "features": [
        {"id": "prurez", "type": "sketch", "name": "Průřez", "plane": "XZ",
         "elements": [{"shape": "polygon",
                       "points": [[-30, 0], [-3.276, 0], [0, 9], [3.276, 0], [30, 0],
                                  [30, 10], [-30, 10]]}]},
        {"id": "deska", "type": "extrude", "name": "Deska", "sketch": "prurez", "distance": 40},
    ],
    "thickness_map": {"limit": 5, "step": 2},
}


def main() -> None:
    from skodacad.document import Document
    from skodacad.measure import RayCaster
    from skodacad.rebuild import rebuild
    from skodacad.session import ModelSession

    document = Document.from_dict(MODEL)
    result = rebuild(document, with_map=True)
    print("stavy prvků:", [(s.id, s.status, s.message) for s in result.statuses])
    box = result.part.bounding_box()
    print("obálka dílu:", [round(v, 3) for v in (box.min.X, box.min.Y, box.min.Z,
                                                 box.max.X, box.max.Y, box.max.Z)])
    print("objem:", round(result.part.volume, 3), "(očekávaný 60*40*10 - 0.5*6.552*9*40 =",
          round(60 * 40 * 10 - 0.5 * 6.552 * 9 * 40, 3), ")")

    found = result.thickness_map
    print("map_error:", repr(result.map_error))
    none_count = sum(1 for v in found.values if v is None)
    none_area = sum(a for v, a in zip(found.values, found.areas) if v is None)
    print(f"bodů celkem: {len(found.values)}, nezměřených (None): {none_count}")
    print(f"plocha celkem: {found.total_area:.1f} mm², nezměřená: {none_area:.1f} mm² "
          f"= {100 * none_area / found.total_area:.2f} %")
    print("nejmenší ZMĚŘENÁ tloušťka:", found.minimum, " area_below:", found.area_below)
    print("--- ThicknessMap.summary() ---")
    for line in found.summary():
        print("  ", line)

    # Skutečný materiál nad drážkou: první průsečík paprsku shora (bez pravidla koncového echa)
    y = (box.min.Y + box.max.Y) / 2
    rays = RayCaster(result.part)
    for x in (0.05, 0.5, 1.0):
        value = rays.thickness((x, y, 10.0), (0.0, 0.0, -1.0))
        inter = rays._intersector
        from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
        inter.Perform(gp_Lin(gp_Pnt(x, y, 10.0), gp_Dir(0, 0, -1)), 1e-6, 1e9)
        depths = sorted(inter.WParameter(i) for i in range(1, inter.NbPnt() + 1))
        print(f"bod nahoře x={x}: RayCaster.thickness -> {value}; první průsečík dolů "
              f"(skutečný materiál pod bodem) = {depths[0]:.3f} mm")

    # --- NDT audit (ModelSession) ---
    model_path = HERE / "skica-vykres-K1-model.json"
    model_path.write_text(json.dumps(MODEL, ensure_ascii=False, indent=1), encoding="utf-8")
    session = ModelSession()
    session.open(model_path)
    audit = session.compute_ndt_audit()
    entry = audit.entry("tl")
    print("--- audit ---")
    print("přehled:", audit.overview(entry))
    print("podíly:", [(label, round(pct, 2)) for _s, label, pct in entry.shares()])
    print("uncertain_percent (sloupec „Nelze spolehlivě vyhodnotit“):",
          round(entry.uncertain_percent(), 2))
    print("souhrn metody v auditu:")
    for line in entry.summary():
        print("  ", line)
    html = audit.html()
    print("HTML zprávy obsahuje slovo „vyhovuje“:", "vyhovuje" in html)
    for line in html.splitlines():
        if "vyhovuje" in line:
            print("   řádek HTML:", line.strip()[:200])
    print("HTML obsahuje „Tloušťku nejde změřit“:", "Tloušťku nejde změřit" in html)
    folder = HERE / "skica-vykres-K1-audit"
    written = audit.write_folder(folder)
    print("zapsáno:", [str(p) for p in written])
    places = [p for p in audit.places() if p.study_id == "tl"]
    for p in places:
        print(f"  místo {p.id}: {p.label}, {p.amount:.1f} {p.unit} ({p.share:.2f} %), "
              f"střed {p.center}")

    # --- příkazová řádka ---
    out = HERE / "skica-vykres-K1-out"
    cli = subprocess.run(
        [sys.executable, "-m", "skodacad.cli", "build", str(model_path), "--out", str(out),
         "--format", "step"],
        capture_output=True, text=True, timeout=200, env=dict(os.environ))
    print("--- CLI (návratový kód", cli.returncode, ") ---")
    print(cli.stdout)
    if cli.stderr.strip():
        print("stderr:", cli.stderr[-800:])


if __name__ == "__main__":
    main()
