"""Pokus okno-K3: skutečný skript responzivity (docs/p7-64-responzivita.py) beze změny,
jen s menší sadou velikostí, výstupem a profilem v pokusné složce.

Použití:  okno-K3.py VÝSTUP 960x600[,1024x700…] [leva]
  „leva“ = po každém Workspace.reset() se levá karta znovu otevře (jako F9 / tlačítko
  Model) – tím se stejnými měřítky skriptu změří kombinace, kterou skript sám neměří.
"""
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

POKUSY = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
REPO = Path("/home/user/SkodaCAD")
sys.dont_write_bytecode = True
os.environ["SKODACAD_HOME"] = str(POKUSY / "home")
os.environ.pop("ANTHROPIC_API_KEY", None)


def main():
    out = Path(sys.argv[1])
    sizes = tuple(tuple(int(n) for n in item.split("x")) for item in sys.argv[2].split(","))
    variant = sys.argv[3] if len(sys.argv) > 3 else ""
    tempfile.tempdir = str(POKUSY / "tmp-okno")  # mkdtemp profilu skriptu mimo repozitář
    spec = importlib.util.spec_from_file_location("p764", REPO / "docs" / "p7-64-responzivita.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    print("SIZES ve skriptu:", module.SIZES, "→ pro pokus:", sizes, "| varianta:",
          variant or "beze změny", flush=True)
    module.SIZES = sizes
    resets = []
    from skodacad.gui.workspace import Workspace
    original = Workspace.reset

    def reset(self):
        original(self)
        hidden = self.window.model_dock.isHidden()
        resets.append((self.window.width(), self.window.height(), hidden))
        if variant == "leva":
            self.model_action.setChecked(True)
            self.window.model_dock.setVisible(True)

    Workspace.reset = reset  # jen záznam (a ve variantě „leva“ znovuotevření levé karty)
    sys.argv = [sys.argv[0], str(out)]
    failed = None
    try:
        module.main()
    except SystemExit as exc:
        failed = exc
    print("volání Workspace.reset() – (šířka, výška okna, levá karta skrytá):")
    for item in sorted(set(resets)):
        print("  ", item, "×", resets.count(item))
    report = json.loads((out / "zprava.json").read_text(encoding="utf-8"))
    for size, frames in report.items():
        print("VELIKOST", size)
        for frame, data in frames.items():
            cards = sorted(data["cards"])
            print(f"  {frame:17s} levá karta {'ANO' if 'model_dock' in cards else 'NE '}"
                  f"  volno pro 3D {data['free_width']:4d} px  karty: {', '.join(cards)}")
            for problem in data["problems"]:
                print("      ! " + problem)
    if failed is not None:
        print("SKRIPT SKONČIL CHYBOU:", failed)


if __name__ == "__main__":
    main()
