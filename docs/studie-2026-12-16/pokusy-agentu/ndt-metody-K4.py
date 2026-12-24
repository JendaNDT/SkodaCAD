"""Pokus ndt-metody-K4: dosah náhledu RT zapsaný dvakrát (session.PREVIEW_REACH a audit).

Malá deska 100 x 60 x 10 s otvorem, dvě RT studie: s1 oblast z ploch, s2 objem (hranol).
1) dnes: náhled z panelu (ModelSession.ndt_rt_preview) a obrázek zprávy auditu
   (AuditResult.rt_previews) se stejným měřítkem – jsou bajt po bajtu stejné?
2) „změna jedné hodnoty“ jen v paměti tohoto procesu (soubory repozitáře se nemění):
   session.PREVIEW_REACH se zdvojnásobí -> změní se náhled panelu? změní se obrázek auditu?
"""

from __future__ import annotations

import inspect
import os
import re
import sys

HOME = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
OUT = "/tmp/claude-0/s/881969570313/scratchpad/pokusy"
os.environ.setdefault("SKODACAD_HOME", HOME)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

RT = {"class": "B", "image_step_mm": 2, "detector_width_mm": 40, "detector_length_mm": 60,
      "projections": [{"name": "P1", "aim": [20, 0, 10], "direction": [0, 0, 1],
                       "distance_mm": 300, "detector": "contact"}]}
MODEL = {
    "format": "skodacad", "version": 24, "name": "K4 deska s otvorem", "units": "mm",
    "material": "ocel",
    "parameters": {"A": 100, "B": 60, "H": 10, "d": 10},
    "features": [
        {"id": "obrys", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "rectangle", "width": "A", "height": "B"},
                      {"shape": "circle", "diameter": "d", "mode": "subtract"}]},
        {"id": "blok", "type": "extrude", "sketch": "obrys", "distance": "H"},
    ],
    "ndt": {"studies": [
        {"id": "s1", "name": "RT horní plochy", "method": "RT",
         "target": {"kind": "faces", "faces": [
             {"face": {"at": [20, 0, 10], "normal": [0, 0, 1], "type": "plane"}}]},
         "rt": {**RT, "step_mm": 6}},
        {"id": "s2", "name": "RT hranolu", "method": "RT",
         "target": {"kind": "volume",
                    "frame": {"origin": [10, -10, 0], "axis": [0, 1, 0], "across": [1, 0, 0]},
                    "length_mm": 20, "profile_mm": [[0, 0], [20, 0], [20, 10], [0, 10]]},
         "rt": {**RT, "step_mm": 5}},
    ]},
}


def differing(a: bytes, b: bytes) -> int:
    """Počet bodů RGB, které se liší."""
    assert len(a) == len(b)
    return sum(1 for i in range(0, len(a), 3) if a[i:i + 3] != b[i:i + 3])


def main() -> int:
    import skodacad.session as session_module
    from skodacad.document import Document
    from skodacad.ndt.audit import AuditResult
    from skodacad.ndt.rt import png_bytes
    from skodacad.ndt.study import part_fingerprint
    from skodacad.session import ModelSession

    source = inspect.getsource(AuditResult.rt_previews)
    literals = re.findall(r"radius = ([\d.]+) \* e\.result\.step_mm", source)
    print("session.PREVIEW_REACH =", session_module.PREVIEW_REACH)
    print("čísla natvrdo v AuditResult.rt_previews:", literals,
          "| odkaz na PREVIEW_REACH v audit.py:", "PREVIEW_REACH" in source)

    fingerprint = part_fingerprint(Document.from_dict(MODEL))
    for study in MODEL["ndt"]["studies"]:
        study["part"] = fingerprint
    session = ModelSession()
    session.document = Document.from_dict(MODEL)
    session.rebuild()
    print("díl:", session.result.ok, "objem", round(session.result.part.volume, 1),
          [(s.id, s.state) for s in session.ndt_studies])

    audit = session.compute_ndt_audit()
    print("audit:", [(e.study_id, e.status, getattr(e.result, "kind", None),
                      len(e.result.samples) if e.result is not None else None)
                     for e in audit.entries])
    report = {sid: items[0][1] for sid, items in audit.rt_previews().items()}
    for sid, png in report.items():
        with open(f"{OUT}/ndt-metody-K4-audit-{sid}.png", "wb") as stream:
            stream.write(png)

    original = dict(session_module.PREVIEW_REACH)
    for sid in ("s1", "s2"):
        result = session.compute_ndt_rt(sid)
        image = result.images[0]
        scale = max(1, 480 // max(image.columns, 1))  # měřítko, které používá zpráva auditu
        marks = result.marks(0)
        print(f"\n--- {sid}: druh {result.kind}, krok {result.step_mm:g} mm, míst "
              f"{len(result.samples)}, na detektoru {len(marks)}, náhled {image.columns} x "
              f"{image.rows} buněk, měřítko {scale}")
        panel = session.ndt_rt_preview("P1", scale)
        same = png_bytes(*panel) == report[sid]
        print("dnes: PNG z panelu == PNG ze zprávy auditu:", same)

        session_module.PREVIEW_REACH = {key: 2 * value for key, value in original.items()}
        try:
            changed = session.ndt_rt_preview("P1", scale)
            report_after = {s: items[0][1] for s, items in audit.rt_previews().items()}[sid]
        finally:
            session_module.PREVIEW_REACH = dict(original)
        pixels = len(panel[2]) // 3
        diff = differing(panel[2], changed[2])
        print(f"po změně PREVIEW_REACH na dvojnásobek (jen v paměti): panel se změnil v "
              f"{diff} z {pixels} bodů ({100 * diff / pixels:.1f} %)")
        print("obrázek zprávy auditu se změnil:", report_after != report[sid])
        print("panel == zpráva auditu po změně:", png_bytes(*changed) == report_after)
        with open(f"{OUT}/ndt-metody-K4-panel-zmeneny-{sid}.png", "wb") as stream:
            stream.write(png_bytes(*changed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
