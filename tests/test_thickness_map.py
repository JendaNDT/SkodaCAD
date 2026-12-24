"""Mapa tloušťky stěny: tloušťka v bodech po povrchu podle vzorců, síť bez děr, barvy, CSV."""

import math
from collections import Counter

import pytest
from build123d import Vector, Vertex

from conftest import box_features, face_at, make_doc
from skodacad import Document, rebuild
from skodacad.measure import MeasureError, wall_thickness
from skodacad.thickness_map import (
    BELOW_LIMIT,
    NO_MATERIAL,
    SCALE,
    MapError,
    MapSettings,
    color_for,
    compute,
)


def build_ok(features, parameters=None):
    result = rebuild(make_doc(features, parameters))
    assert result.ok, [(s.label, s.message) for s in result.statuses if s.status != "ok"]
    return result.part


def corroded_plate():
    """Deska 20 × 20 × 10, zespodu jamka Ø10 hloubky 6 (jako koroze): nad ní zbývají 4 mm."""
    return build_ok(box_features(20, 20, 10) + [
        {"id": "j", "type": "sketch", "plane": "bottom",
         "elements": [{"shape": "circle", "diameter": 10}]},
        {"id": "r", "type": "extrude", "sketch": "j", "operation": "cut", "distance": 6},
    ])


def test_corrosion_pit_is_the_thinnest_place_and_area_below_limit():
    part = corroded_plate()
    found = compute(part, MapSettings(limit=5, step=1.5))
    assert found.minimum == pytest.approx(4)
    x, y, _ = found.thinnest
    assert math.hypot(x, y) <= 5 + 1e-6  # nad jamkou nebo na jejím dně
    assert found.nominal == pytest.approx(10)  # nejvíc plochy má jmenovitou tloušťku desky
    assert found.scale == pytest.approx((4, 10))
    # pod 5 mm: dno jamky a horní plocha nad ní, obojí kruh Ø10 (body ve vzdálenosti
    # do kroku od kraje kruhu jsou podle toho, kam padne těžiště trojúhelníku)
    assert found.area_below == pytest.approx(2 * math.pi * 5**2, rel=0.15)
    assert found.total_area == pytest.approx(part.area, rel=1e-3)  # stěna jamky tětivami
    assert "Pod minimem 5.00 mm" in found.summary()[2]


def test_tube_wall_is_the_same_everywhere():
    tube = build_ok([  # trubka Ø60 × 5, délka 100
        {"id": "s", "type": "sketch", "plane": "XY", "elements": [{"shape": "circle",
                                                                   "diameter": 60}]},
        {"id": "e", "type": "extrude", "sketch": "s", "distance": 100},
        {"id": "v", "type": "sketch", "plane": "top", "elements": [{"shape": "circle",
                                                                    "diameter": 50}]},
        {"id": "r", "type": "extrude", "sketch": "v", "operation": "cut", "through_all": True},
    ])
    found = compute(tube, MapSettings(limit=4.5, step=8))
    on_mantle = [v for v, (x, y, _z) in zip(found.values, found.centers, strict=True)
                 if math.hypot(x, y) > 24.9 and 0.1 < _z < 99.9]
    assert on_mantle and all(v == pytest.approx(5, abs=1e-6) for v in on_mantle)
    assert found.minimum == pytest.approx(5) and found.maximum == pytest.approx(100)
    assert found.nominal == pytest.approx(5) and found.area_below == 0
    assert found.summary()[2] == "Pod minimem 4.50 mm: žádné změřené místo"
    assert found.total_area == pytest.approx(tube.area, rel=5e-3)  # tětivy místo oblouku
    assert found.area_unmeasured == 0 and len(found.summary()) == 4  # nic navíc se nehlásí


def test_summary_admits_places_that_cannot_be_measured():
    """Deska 60 × 40 × 10 s ostrou V drážkou zespodu (hloubka 9, stěny 20° od svislice): nad
    špičkou zbývá 1 mm, ale kolmý paprsek tam dopadá na stěnu drážky pod 70° – nezměřeno.

    Nezměřený povrch: pruh nad drážkou 6,552 × 40 + obě stěny drážky 2 × 9,578 × 40 bez pásku
    do výšky 0,241 mm, odkud paprsek dojde až na bok desky (kolmo do 60°)."""
    slope = math.tan(math.radians(20))
    half = 9 * slope
    part = build_ok([
        {"id": "s", "type": "sketch", "plane": "XZ", "elements": [{"shape": "polygon", "points": [
            [-30, 0], [-half, 0], [0, 9], [half, 0], [30, 0], [30, 10], [-30, 10]]}]},
        {"id": "e", "type": "extrude", "sketch": "s", "distance": 40}])
    found = compute(part, MapSettings(limit=5, step=2))
    reaches_side = (10 - (30 - half) * slope) / (1 + slope**2)
    walls = 2 * 40 * (9 - reaches_side) / math.cos(math.radians(20))
    assert found.area_below == 0  # nic ZMĚŘENÉHO pod mezí není, stěna 1 mm přesto existuje
    assert found.area_unmeasured == pytest.approx(2 * half * 40 + walls, rel=0.02)
    lines = found.summary()
    assert lines[2] == "Pod minimem 5.00 mm: žádné změřené místo"
    assert lines[3].startswith(f"Nešlo změřit: {found.unmeasured_percent:.2f} % povrchu (")
    assert "vyhov" not in " ".join(lines).lower()
    without = compute(part, MapSettings(step=4)).summary()  # přizná se i bez meze
    assert any(line.startswith("Nešlo změřit:") for line in without)


def test_mesh_is_fine_enough_on_the_surface_and_without_holes():
    part = corroded_plate()
    found = compute(part, MapSettings(step=2))
    for a, b, c in found.triangles:  # žádná strana delší než krok
        for i, j in ((a, b), (b, c), (c, a)):
            assert math.dist(found.nodes[i], found.nodes[j]) <= 2 + 1e-9
    for center in found.centers[::25]:  # měřené body leží na povrchu dílu
        assert part.distance_to(Vertex(*center)) < 1e-6
    # bez děr: hrana použitá jen jedním trojúhelníkem leží na hraně dílu (okraj plochy);
    # u kružnice Ø10 je to tětiva – její střed je od oblouku nejvýš o vzepětí (≈ 0,1 mm)
    uses = Counter(tuple(sorted(e)) for a, b, c in found.triangles
                   for e in ((a, b), (b, c), (c, a)))
    edges = list(part.edges())
    for (i, j), count in uses.items():
        assert count <= 2
        if count == 1:
            middle = Vector(*[(p + q) / 2 for p, q in zip(found.nodes[i], found.nodes[j],
                                                          strict=True)])
            assert min(edge.distance_to(middle) for edge in edges) < 0.11


def test_example_pipe_map_finds_the_pit(examples_dir):
    result = rebuild(Document.load(examples_dir / "trubka.json"))
    found = compute(result.part, MapSettings(limit=4))
    assert found.minimum == pytest.approx(6 - 3.5)  # zbytková stěna pod jamkou
    assert found.nominal == pytest.approx(6)
    assert 25_000 < len(found.values) < 35_000  # automatická jemnost ≈ 30 000 bodů


def test_oblique_back_wall_gives_no_reading(examples_dir):
    part = rebuild(Document.load(examples_dir / "trubka.json")).part
    outer = face_at(part, -100, 0, -57.15)
    rim = (38.54, 9.99, 56.27)  # na plášti těsně u okraje jamky – paprsek míjí její stěnu
    with pytest.raises(MeasureError, match="šikmo"):
        wall_thickness(part, outer, rim)
    found = compute(part, MapSettings(step=12))
    assert any(v is None for v in found.values)  # okraj jamky zůstane šedý


def test_colors_settings_and_csv(tmp_path):
    assert color_for(None, 2, 6) == NO_MATERIAL
    assert color_for(3, 2, 6, limit=4) == BELOW_LIMIT
    assert color_for(2, 2, 6) == SCALE[0][1]  # nejtenčí červeně
    assert color_for(9, 2, 6) == SCALE[-1][1]  # nad horní mezí modře
    assert MapSettings.from_dict({"limit": 4, "step": 2.5}).to_dict() == {"limit": 4,
                                                                          "step": 2.5}
    assert MapSettings.from_dict(None) == MapSettings()
    with pytest.raises(MapError, match="kladné číslo"):
        MapSettings.from_dict({"limit": -1})
    with pytest.raises(MapError, match="Neznámé"):
        MapSettings.from_dict({"barva": "červená"})
    with pytest.raises(MapError, match="potřebuje díl"):
        compute(None)

    found = compute(corroded_plate(), MapSettings(limit=5, step=4))
    path = found.write_csv(tmp_path / "mapa.csv")
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")  # BOM – Excel pozná češtinu
    rows = raw.decode("utf-8-sig").splitlines()
    assert rows[0] == "x [mm];y [mm];z [mm];tloušťka [mm];pod minimem"
    assert len(rows) == len(found.values) + 1
    thin = [row for row in rows[1:] if row.endswith(";ano")]
    assert thin and all(row.split(";")[3] == "4,000" for row in thin)


# --- mapa v modelu, přepočtu, okně bez Qt a příkazové řádce ------------------------------


def test_map_settings_are_saved_in_the_model():
    from skodacad.document import DocumentError

    base = {"format": "skodacad", "version": 10, "features": []}
    document = Document.from_dict({**base, "thickness_map": {"limit": 4}})
    assert document.to_dict()["thickness_map"] == {"limit": 4}
    assert "thickness_map" not in Document.from_dict(base).to_dict()  # bez nastavení nic
    with pytest.raises(DocumentError, match="kladné číslo"):
        Document.from_dict({**base, "thickness_map": {"step": 0}})
    assert Document.from_dict({**base, "version": 9}).thickness_map is None
    no_part = rebuild(Document.from_dict(base), with_map=True)
    assert no_part.thickness_map is None and "potřebuje díl" in no_part.map_error


def test_session_shows_map_recomputes_it_and_keeps_settings_with_undo(tmp_path):
    from skodacad.document import DocumentError
    from skodacad.session import ModelSession

    session = ModelSession()
    session.document = make_doc(box_features(20, 20, 10) + [
        {"id": "j", "type": "sketch", "plane": "bottom",
         "elements": [{"shape": "circle", "diameter": 10}]},
        {"id": "r", "type": "extrude", "sketch": "j", "operation": "cut", "distance": "h"},
    ], {"h": 6})
    session.rebuild()
    assert session.thickness_map is None  # bez zapnutí se nepočítá
    session.show_thickness_map(True)
    assert session.thickness_map.minimum == pytest.approx(4)
    session.set_map_setting("step", "2,5")
    session.set_map_setting("limit", "5")
    assert session.document.thickness_map == {"step": 2.5, "limit": 5}
    assert session.thickness_map.settings.limit == 5 and session.thickness_map.step == 2.5
    assert session.thickness_map.area_below > 0
    session.set_parameter("h", "7")  # hlubší jamka → mapa se přepočítá sama
    assert session.thickness_map.minimum == pytest.approx(3)
    session.undo()
    session.undo()
    assert session.document.thickness_map == {"step": 2.5}
    with pytest.raises(DocumentError, match="není číslo"):
        session.set_map_setting("limit", "tenká")
    with pytest.raises(DocumentError, match="kladné číslo"):
        session.set_map_setting("limit", "-2")
    session.set_map_setting("step", "")
    assert session.document.thickness_map == {}
    path = session.export_thickness_map(tmp_path / "mapa.csv")
    assert path.read_text(encoding="utf-8-sig").startswith("x [mm];y [mm]")
    session.show_thickness_map(False)
    session.set_parameter("h", "5")
    assert session.thickness_map is None  # vypnutá mapa zbytečně nezdržuje
    with pytest.raises(DocumentError, match="není spočítaná"):
        session.export_thickness_map(tmp_path / "x.csv")


def test_map_travels_from_the_background_process():
    import pickle

    from skodacad.worker import decode_result, encode_result

    result = rebuild(make_doc(box_features(10, 10, 4)), with_map=True)
    copied = decode_result(pickle.loads(pickle.dumps(encode_result(result))))
    assert copied.thickness_map == result.thickness_map
    assert copied.thickness_map.minimum == pytest.approx(4)


def test_cli_prints_map_summary_and_writes_csv(examples_dir, tmp_path, capsys):
    from skodacad.cli import main

    code = main(["build", str(examples_dir / "trubka.json"), "-o", str(tmp_path),
                 "--format", "step"])
    out = capsys.readouterr().out
    assert code == 0
    assert "Mapa tloušťky stěny:\n  Nejtenčí místo: 2.50 mm" in out
    assert "Pod minimem 4.00 mm:" in out
    assert (tmp_path / "trubka-tloustka.csv").exists()
    code = main(["build", str(examples_dir / "priruba.json"), "-o", str(tmp_path),
                 "--format", "step", "--mapa"])
    assert "Nejčastější tloušťka: 18.00 mm" in capsys.readouterr().out
