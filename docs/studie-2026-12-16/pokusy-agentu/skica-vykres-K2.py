"""Pokus skica-vykres-K2: Face.radius = None u válce (díra přes okraj dílu).

Díl: deska 40 × 30 × 10, výřez kružnice Ø10 se středem [0, 12] (okraj desky y = 15) – díra
okraj protíná. build123d u její válcové plochy vrací Face.radius = None.
Zkouším: (a) měření jedné plochy, (b) uložení měření dvojice, (c) kótu průměru na výkresu.
"""

import json
import os
import traceback
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")


def model(center):
    return {
        "format": "skodacad", "version": 23, "name": "K2 deska s dirou", "material": "ocel",
        "parameters": {},
        "features": [
            {"id": "obrys", "type": "sketch", "plane": "XY",
             "elements": [{"shape": "rectangle", "width": 40, "height": 30}]},
            {"id": "deska", "type": "extrude", "sketch": "obrys", "distance": 10},
            {"id": "dira_skica", "type": "sketch", "plane": "XY",
             "elements": [{"shape": "circle", "diameter": 10, "center": center}]},
            {"id": "dira", "type": "extrude", "sketch": "dira_skica", "operation": "cut",
             "through_all": True},
        ],
    }


def open_session(name, center):
    from skodacad.session import ModelSession

    path = HERE / f"skica-vykres-K2-{name}.json"
    path.write_text(json.dumps(model(center), ensure_ascii=False, indent=1), encoding="utf-8")
    session = ModelSession()
    session.open(path)
    assert session.result.ok, [s.message for s in session.result.statuses]
    return session


def faces_of(session):
    from build123d import GeomType

    part = session.result.part
    cylinder = next(f for f in part.faces() if f.geom_type == GeomType.CYLINDER)
    top = max((f for f in part.faces() if f.geom_type == GeomType.PLANE),
              key=lambda f: f.center().Z)
    return cylinder, top


def main() -> None:
    from skodacad import measure
    from skodacad.document import DocumentError

    for name, center in (("uvnitr", [0, 0]), ("pres-okraj", [0, 12])):
        print(f"\n===== díra {name}, střed {center} =====")
        session = open_session(name, center)
        cylinder, top = faces_of(session)
        print("Face.radius válce:", repr(cylinder.radius),
              "| povrch:", type(cylinder.geom_adaptor()).__name__)

        # (a) měření jedné plochy
        values = session.measure_selection([cylinder.wrapped])
        print("(a) session.measure_selection([válec]) ->", [v.text for v in values])
        try:
            direct = measure.measure([cylinder], [], None, session.result.part)
            print("    measure.measure přímo ->", [v.text for v in direct])
        except Exception as exc:  # noqa: BLE001
            print(f"    measure.measure přímo -> {type(exc).__name__}: {exc}")

        # (b) dvojice válec + horní plocha: změřit jde, uložit?
        pair = session.measure_selection([cylinder.wrapped, top.wrapped])
        print("(b) session.measure_selection([válec, horní plocha]) ->", [v.text for v in pair])
        if pair:
            try:
                mid = session.add_measurement([cylinder.wrapped, top.wrapped], pair[0].kind)
                print("    add_measurement ->", mid, "|",
                      [m.text for m in session.measurements])
            except DocumentError as exc:
                print(f"    add_measurement -> DocumentError (česká chyba): {exc}")
            except Exception as exc:  # noqa: BLE001
                print(f"    add_measurement -> NEOŠETŘENÁ {type(exc).__name__}: {exc}")
                print("    " + traceback.format_exc().strip().splitlines()[-3].strip())

        # (c) kóta průměru na výkresu (plochy znovu z aktuálního dílu – po uložení měření
        # proběhl přepočet a staré plochy už k dílu nepatří)
        cylinder, top = faces_of(session)
        try:
            did = session.add_drawing_dimension("diameter", face=cylinder.wrapped)
            print("(c) add_drawing_dimension('diameter') ->", did)
        except DocumentError as exc:
            print(f"(c) add_drawing_dimension -> DocumentError: {exc}")
            continue
        except Exception as exc:  # noqa: BLE001
            print(f"(c) add_drawing_dimension -> NEOŠETŘENÁ {type(exc).__name__}: {exc}")
            continue
        for item in session.drawing_dimensions():
            print("    drawing_dimensions():", item)
        from skodacad.drawing_annotations import annotations
        from skodacad.drawing_sheet import layout

        paper, scale = session.drawing_sheet()
        sheet = layout(session.document, session.result, paper=paper, scale=scale,
                       views=session.drawing_views())
        found = annotations(session.document, session.result, sheet)
        print("    kóty na listu:", [(a.id, a.view, a.text) for a in found.items])
        print("    upozornění na listu:", list(found.warnings))
        from skodacad.drawing_export import export

        target = HERE / f"skica-vykres-K2-{name}.dxf"
        try:
            written = export(session.document, session.result, sheet, target)
            print("    export DXF ->", written.name, written.stat().st_size, "bajtů")
        except DocumentError as exc:
            print(f"    export DXF -> DocumentError: {exc}")
        except Exception as exc:  # noqa: BLE001
            print(f"    export DXF -> NEOŠETŘENÁ {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
