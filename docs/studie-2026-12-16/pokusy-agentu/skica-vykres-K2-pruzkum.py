"""Průzkum pro skica-vykres-K2: u kterých válcových ploch vrací build123d Face.radius None."""

import os
from pathlib import Path

HERE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
os.environ["SKODACAD_HOME"] = str(HERE / "home")

PLATE = [
    {"id": "obrys", "type": "sketch", "plane": "XY",
     "elements": [{"shape": "rectangle", "width": 40, "height": 30}]},
    {"id": "deska", "type": "extrude", "sketch": "obrys", "distance": 10},
]


def hole(center, diameter=10, plane="XY"):
    return [
        {"id": "dira_skica", "type": "sketch", "plane": plane,
         "elements": [{"shape": "circle", "diameter": diameter, "center": center}]},
        {"id": "dira", "type": "extrude", "sketch": "dira_skica", "operation": "cut",
         "through_all": True},
    ]


CASES = {
    "A díra uvnitř": PLATE + hole([0, 0]),
    "B díra přes okraj (střed y=12)": PLATE + hole([0, 12]),
    "C díra + pole po 12 mm v Y (kopie přes okraj)": PLATE + hole([0, 0]) + [
        {"id": "pole", "type": "pattern", "features": ["dira"], "kind": "linear", "count": 2,
         "direction": "Y", "spacing": 12}],
    "D díra + pole po 8 mm v Y (kopie uvnitř)": PLATE + hole([0, -4], 6) + [
        {"id": "pole", "type": "pattern", "features": ["dira"], "kind": "linear", "count": 2,
         "direction": "Y", "spacing": 8}],
    "E díra + zrcadlení (kopie uvnitř)": PLATE + hole([10, 0], 6) + [
        {"id": "zrc", "type": "mirror", "features": ["dira"], "plane": "YZ"}],
    "F díra přes roh": PLATE + hole([20, 15], 12),
    "G dvě díry v jedné skice": PLATE + [
        {"id": "dira_skica", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "circle", "diameter": 6, "center": [-8, 0]},
                      {"shape": "circle", "diameter": 6, "center": [8, 0]}]},
        {"id": "dira", "type": "extrude", "sketch": "dira_skica", "operation": "cut",
         "through_all": True}],
    "H čep (přidaný válec)": PLATE + [
        {"id": "cep_skica", "type": "sketch", "plane": "top",
         "elements": [{"shape": "circle", "diameter": 8}]},
        {"id": "cep", "type": "extrude", "sketch": "cep_skica", "distance": 5,
         "operation": "add"}],
    "I zaoblení svislých hran": PLATE + [
        {"id": "zaobleni", "type": "fillet", "edges": {"parallel": "Z"}, "radius": 3}],
    "J prvek hole (clearance M6)": PLATE + [
        {"id": "h", "type": "hole", "kind": "clearance", "size": "M6", "plane": "top",
         "through_all": True, "positions": [[0, 0]]}],
}


def main() -> None:
    from build123d import GeomType
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    from skodacad.document import Document
    from skodacad.rebuild import rebuild

    for name, features in CASES.items():
        document = Document.from_dict({"format": "skodacad", "version": 23, "name": name,
                                       "material": "ocel", "parameters": {},
                                       "features": features})
        result = rebuild(document)
        bad = [(s.id, s.message) for s in result.statuses if s.status != "ok"]
        print(f"== {name}: ok={result.ok} {bad if bad else ''}")
        if result.part is None:
            continue
        for face in result.part.faces():
            if face.geom_type != GeomType.CYLINDER:
                continue
            real = BRepAdaptor_Surface(face.wrapped).Cylinder().Radius()
            center = face.center()
            print(f"   válec: Face.radius={face.radius!r}  skutečný poloměr={real:g}  "
                  f"povrch={type(face.geom_adaptor()).__name__}  "
                  f"střed=({center.X:.2f}, {center.Y:.2f}, {center.Z:.2f})")


if __name__ == "__main__":
    main()
