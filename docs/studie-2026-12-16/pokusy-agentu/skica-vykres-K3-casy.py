"""Průzkum pro skica-vykres-K3: jak dlouho trvá rozvržení výkresu (3 pohledy) u ukázek."""

import os
import sys
import time
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
REPO = Path("/home/user/SkodaCAD")


def main() -> None:
    from skodacad.document import Document, DocumentError
    from skodacad.drawing_geometry import DrawingGeometryError
    from skodacad.drawing_sheet import layout
    from skodacad.rebuild import rebuild

    names = sys.argv[1:] or ["deska", "kryt", "drzak_loziska", "krabicka", "ram", "priruba",
                             "paka", "hridel", "koleno", "vysypka", "prilozka", "cep"]
    for name in names:
        path = REPO / "examples" / f"{name}.json"
        document = Document.load(path)
        started = time.monotonic()
        result = rebuild(document)
        built = time.monotonic() - started
        if not result.ok or result.part is None:
            print(f"{name}: přepočet selhal")
            continue
        edges = len(result.part.edges())
        for paper, scale in (("A3", 1), ("A3", 0.5), ("A3", 0.2)):
            started = time.monotonic()
            try:
                sheet = layout(document, result, paper=paper, scale=scale)
                took = time.monotonic() - started
                counts = [(v.name, len(v.geometry.visible), len(v.geometry.hidden))
                          for v in sheet.views]
                print(f"{name}: přepočet {built:.2f} s, hran dílu {edges}, výkres {paper} "
                      f"1:{1 / scale:g} za {took:.2f} s, pohledy {counts}", flush=True)
                break
            except (DocumentError, DrawingGeometryError) as exc:
                took = time.monotonic() - started
                print(f"{name}: přepočet {built:.2f} s, hran dílu {edges}, výkres {paper} "
                      f"1:{1 / scale:g} po {took:.2f} s CHYBA: {exc}", flush=True)


if __name__ == "__main__":
    main()
