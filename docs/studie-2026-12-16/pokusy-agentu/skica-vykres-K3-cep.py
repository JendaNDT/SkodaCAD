"""Průzkum pro skica-vykres-K3: čas výkresu u čepu podle počtu příčných děr."""

import json
import os
import sys
import time
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")
REPO = Path("/home/user/SkodaCAD")


def model(holes: int) -> dict:
    data = json.loads((REPO / "examples" / "cep.json").read_text(encoding="utf-8"))
    for feature in data["features"]:
        if feature["id"] == "zavlacka":
            feature["positions"] = [[32 - 8 * i, 0] for i in range(holes)]
    data["name"] = f"K3 čep, {holes} příčných děr"
    return data


def main() -> None:
    from skodacad.document import Document, DocumentError
    from skodacad.drawing_geometry import DrawingGeometryError
    from skodacad.drawing_sheet import layout
    from skodacad.rebuild import rebuild

    for holes in [int(v) for v in sys.argv[1:]] or [1, 2]:
        document = Document.from_dict(model(holes))
        started = time.monotonic()
        result = rebuild(document)
        built = time.monotonic() - started
        assert result.ok, [s.message for s in result.statuses]
        started = time.monotonic()
        try:
            sheet = layout(document, result, paper="A3", scale=1)
            took = time.monotonic() - started
            counts = [(v.name, len(v.geometry.visible), len(v.geometry.hidden))
                      for v in sheet.views]
            print(f"{holes} děr: přepočet dílu {built:.2f} s, hran {len(result.part.edges())}, "
                  f"výkres za {took:.2f} s, pohledy {counts}", flush=True)
        except (DocumentError, DrawingGeometryError) as exc:
            took = time.monotonic() - started
            print(f"{holes} děr: přepočet dílu {built:.2f} s, výkres po {took:.2f} s CHYBA: "
                  f"{exc}", flush=True)


if __name__ == "__main__":
    main()
