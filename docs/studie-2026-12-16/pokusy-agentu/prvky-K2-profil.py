"""Pomůcka pokusu prvky-K2: kde se při kontrole STEP tráví čas.

Zopakuje kroky skodacad.step_probe._inspect_step_inner (stejná volání jádra ve stejném pořadí)
se stopkami u každého kroku. Běží ve vlastním procesu tohoto skriptu, program se nemění.
Použití: prvky-K2-profil.py soubor.step
"""
from __future__ import annotations

import io
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SKODACAD_HOME", str(Path(__file__).resolve().parent / "home"))

if __name__ == "__main__":
    path = Path(sys.argv[1])
    from build123d import Compound, Shape
    from OCP.BinTools import BinTools
    from OCP.collections import Sequence_TCollection_AsciiString
    from OCP.IFSelect import IFSelect_ItemsByEntity, IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.STEPControl import STEPControl_Reader
    from OCP.StepRepr import StepRepr_NextAssemblyUsageOccurrence

    from skodacad.geometry_validation import inspect_volume

    data = path.read_bytes()
    marks: list[tuple[str, float]] = []
    last = time.monotonic()

    def lap(label: str) -> None:
        global last
        now = time.monotonic()
        marks.append((label, now - last))
        last = now

    reader = STEPControl_Reader()
    previous = Interface_Static.CVal_s("FromSTEP.exec.op")
    Interface_Static.SetCVal_s("FromSTEP.exec.op", "")
    try:
        assert reader.ReadStream("zdroj.step", io.BytesIO(data)) == IFSelect_RetDone
        lap("čtení souboru (ReadStream)")
        output = io.BytesIO()
        reader.PrintCheckLoad(output, False, IFSelect_ItemsByEntity)
        lap("výpis upozornění čtení (PrintCheckLoad)")
        model = reader.StepModel()
        entities = model.NbEntities()
        assembly = any(isinstance(model.Value(i), StepRepr_NextAssemblyUsageOccurrence)
                       for i in range(1, entities + 1))
        lap(f"hledání sestavy ve {entities} entitách (smyčka v Pythonu)")
        length, angle, solid_angle = (Sequence_TCollection_AsciiString() for _ in range(3))
        reader.FileUnits(length, angle, solid_angle)
        reader.SetSystemLengthUnit(1.0)
        roots = reader.TransferRoots()
        lap("převod na těleso (TransferRoots)")
        output = io.BytesIO()
        reader.PrintCheckTransfer(output, False, IFSelect_ItemsByEntity)
        lap("výpis upozornění převodu (PrintCheckTransfer)")
        shape = Shape.cast(reader.OneShape())
        facts = inspect_volume(shape)
        lap("kontrola tělesa (inspect_volume)")
        box = shape.bounding_box()
        lap("obalový kvádr")
        stream = io.BytesIO()
        BinTools.Write_s(Compound([shape.solids()[0]]).wrapped, stream)
        lap("zápis tvaru pro přenos (BinTools)")
    finally:
        Interface_Static.SetCVal_s("FromSTEP.exec.op", previous)
    total = sum(seconds for _, seconds in marks)
    print(f"{path.name} ({len(data) / 1024 / 1024:.2f} MiB, ploch {len(shape.faces())}, "
          f"hran {len(shape.edges())}, sestava={assembly}, kořenů {roots}, těles {facts.solids}): "
          f"celkem {total:.1f} s")
    for label, seconds in marks:
        print(f"   {seconds:7.2f} s  {label}")
