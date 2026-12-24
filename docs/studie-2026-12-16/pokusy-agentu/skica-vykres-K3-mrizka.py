"""Průzkum pro skica-vykres-K3: čas rozvržení výkresu u desky s mřížkou N × N děr."""

import os
import sys
import time
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")


def model(n: int) -> dict:
    size = 10 * n + 10
    return {
        "format": "skodacad", "version": 23, "name": f"K3 deska {n}x{n} der",
        "material": "ocel", "parameters": {},
        "features": [
            {"id": "obrys", "type": "sketch", "plane": "XY",
             "elements": [{"shape": "rectangle", "width": size, "height": size}]},
            {"id": "deska", "type": "extrude", "sketch": "obrys", "distance": 8},
            {"id": "dira_skica", "type": "sketch", "plane": "XY",
             "elements": [{"shape": "circle", "diameter": 5,
                           "center": [-(n - 1) * 5, -(n - 1) * 5]}]},
            {"id": "dira", "type": "extrude", "sketch": "dira_skica", "operation": "cut",
             "through_all": True},
            {"id": "pole", "type": "pattern", "features": ["dira"], "kind": "linear",
             "count": n, "direction": "X", "spacing": 10, "direction2": "Y", "count2": n,
             "spacing2": 10},
        ],
    }


def main() -> None:
    from skodacad.document import Document, DocumentError
    from skodacad.drawing_geometry import DrawingGeometryError
    from skodacad.drawing_sheet import layout
    from skodacad.rebuild import rebuild

    for n in [int(v) for v in sys.argv[1:]] or [4, 6]:
        document = Document.from_dict(model(n))
        started = time.monotonic()
        result = rebuild(document)
        built = time.monotonic() - started
        assert result.ok, [s.message for s in result.statuses]
        edges = len(result.part.edges())
        started = time.monotonic()
        try:
            sheet = layout(document, result, paper="A3", scale=1)
            took = time.monotonic() - started
            counts = [(v.name, len(v.geometry.visible), len(v.geometry.hidden))
                      for v in sheet.views]
            print(f"{n}×{n} děr: přepočet dílu {built:.2f} s, hran {edges}, výkres za "
                  f"{took:.2f} s, pohledy {counts}", flush=True)
        except (DocumentError, DrawingGeometryError) as exc:
            took = time.monotonic() - started
            print(f"{n}×{n} děr: přepočet dílu {built:.2f} s, hran {edges}, výkres po "
                  f"{took:.2f} s CHYBA: {exc}", flush=True)


if __name__ == "__main__":
    main()
