"""Pokus ndt-metody-K3: původ hodnot prohlídky ve výstupu MT a PT (souhrn, CSV, zpráva auditu).

Malá ocelová deska 200 x 150 x 20, MT studie (s1) a PT studie (s2) horní plochy, hrubé kroky.
Spočítá se skutečná mapa MT a PT a skutečný audit; z výstupů se vypíše řádek „Prohlídka“.
Pro srovnání původ hodnot, jak ho ukazuje dialog Nastavení MT / PT (offscreen).
"""

from __future__ import annotations

import os
import re
import sys

HOME = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
OUT = "/tmp/claude-0/s/881969570313/scratchpad/pokusy"
os.environ.setdefault("SKODACAD_HOME", HOME)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

TOP = {"kind": "faces", "faces": [
    {"face": {"at": [0, 0, 20], "normal": [0, 0, 1], "type": "plane"}}]}
MODEL = {
    "format": "skodacad", "version": 24, "name": "K3 deska", "units": "mm", "material": "ocel",
    "parameters": {"A": 200, "B": 150, "H": 20},
    "features": [
        {"id": "obrys", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "rectangle", "width": "A", "height": "B"}]},
        {"id": "blok", "type": "extrude", "sketch": "obrys", "distance": "H"},
    ],
    "ndt": {"studies": [
        {"id": "s1", "name": "MT horní plochy", "method": "MT", "target": TOP,
         "mt": {"step_mm": 50, "center_step_mm": 50}},
        {"id": "s2", "name": "PT horní plochy", "method": "PT", "target": TOP,
         "pt": {"step_mm": 50}},
    ]},
}
MARKS = {"zdroj ASME/BINDT": ("ASME", "BINDT"), "označení „zvoleno pro výpočet“": ("zvoleno",)}


def flags(text: str) -> str:
    return ", ".join(f"{name}: {'ANO' if all(m in text for m in marks) else 'NE'}"
                     for name, marks in MARKS.items())


def view_line(lines) -> str:
    found = [line for line in lines if line.startswith("Prohlídka: aspoň")]
    assert len(found) == 1, found
    return found[0]


def main() -> int:
    from skodacad.document import Document
    from skodacad.ndt.mt import MtSettings
    from skodacad.ndt.pt import PtSettings
    from skodacad.ndt.study import part_fingerprint
    from skodacad.session import ModelSession

    print("== 1) řádek předpokladů ze samotného nastavení (výchozí hodnoty)")
    mt_line = view_line(MtSettings().lines())
    pt_line = view_line(PtSettings().lines())
    print("MT:", mt_line)
    print("    ->", flags(mt_line))
    print("PT:", pt_line)
    print("    ->", flags(pt_line))
    inside = re.search(r"\(šikmo aspoň ([\d,]+)°\).*?\(([^()]*ASME[^()]*)\)", pt_line)
    print("PT: šikmá mez", inside.group(1), "° stojí před závorkou zdroje:", inside.group(2))

    fingerprint = part_fingerprint(Document.from_dict(MODEL))
    for study in MODEL["ndt"]["studies"]:
        study["part"] = fingerprint
    session = ModelSession()
    session.document = Document.from_dict(MODEL)
    session.rebuild()
    print("\n== 2) skutečný výpočet: díl", session.result.ok,
          [(s.id, s.state) for s in session.ndt_studies])
    mt_map = session.compute_ndt_mt("s1")
    line = view_line(mt_map.summary())
    print("MT souhrn (míst %d, poloh jha %d):" % (len(mt_map.samples), mt_map.placements))
    print("   ", line)
    print("    ->", flags(line))
    csv_path = mt_map.write_csv(f"{OUT}/ndt-metody-K3-mt.csv")
    head = csv_path.read_text(encoding="utf-8-sig").split("x [mm]")[0]
    line = view_line(row.strip().strip('"') for row in head.splitlines())
    print("MT CSV hlavička:", line)
    print("    ->", flags(line))
    all_mt = [row for row in mt_map.settings.lines()]
    print("MT řádky předpokladů a jejich označení původu:")
    for row in all_mt:
        marks = [m for m in ("zvoleno pro výpočet", "ISO", "ASTM", "ASME", "BINDT") if m in row]
        print("   -", row.split(":")[0], "=>", marks if marks else "BEZ údaje o původu")

    pt_map = session.compute_ndt_pt("s2")
    line = view_line(pt_map.summary())
    print("PT souhrn:", line)
    print("    ->", flags(line))

    print("\n== 3) zpráva auditu (HTML) a podrobné CSV studie")
    audit = session.compute_ndt_audit()
    print("studie auditu:", [(e.study_id, e.method, e.status) for e in audit.entries])
    html = audit.html()
    rows = re.findall(r"<li>(Prohlídka: aspoň[^<]*)</li>", html)
    for row in rows:
        print("HTML:", row)
        print("    ->", flags(row))
    written = audit.write_folder(f"{OUT}/ndt-metody-K3-audit")
    print("soubory zprávy:", sorted(p.name for p in written))
    for path in written:
        if path.suffix == ".csv" and path.name != "mista.csv":
            text = path.read_text(encoding="utf-8-sig")
            found = [r.strip().strip('"') for r in text.splitlines()
                     if r.strip().strip('"').startswith("Prohlídka: aspoň")]
            for row in found:
                print(f"{path.name}:", row)
                print("    ->", flags(row))

    print("\n== 4) co ukazuje dialog nastavení (původ hodnoty u pole)")
    from PySide6.QtWidgets import QApplication

    from skodacad.gui.mt_dialog import MtDialog
    from skodacad.gui.pt_dialog import PtDialog

    app = QApplication.instance() or QApplication([])
    for name, dialog in (("MT", MtDialog(None, MtSettings())), ("PT", PtDialog(None, PtSettings()))):
        for key in ("view_deg", "view_limit_deg", "view_distance_mm", "eye_mm"):
            edit = dialog.edits[key]
            print(f"dialog {name} {key} = {edit.text()}: {edit.toolTip()}")
        dialog.deleteLater()
    app.processEvents()

    print("\n== 5) požadavek vymezení MT (docs/ndt/22-vymezeni-mt.md, ř. 56–58)")
    with open("docs/ndt/22-vymezeni-mt.md", encoding="utf-8") as stream:
        doc = stream.read().splitlines()
    print(" ".join(doc[55:58]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
