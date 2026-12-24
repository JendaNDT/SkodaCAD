"""K3: poloha s nevyhodnotitelným výrazem se přijme jako krok Zpět."""
import shutil, tempfile
from pathlib import Path
from skodacad.assembly import AssemblyError
from skodacad.assembly_session import AssemblySession

REPO = Path("/home/user/SkodaCAD")
work = Path(tempfile.mkdtemp(prefix="k3-", dir=Path(__file__).parent))
proj = work / "projekt"
shutil.copytree(REPO / "examples/sestavy", proj / "sestavy")
shutil.copy(REPO / "examples/krabicka.json", proj / "krabicka.json")

def attempt(tag, fn):
    try:
        out = fn()
        print(tag, "-> OK", repr(out)[:100])
    except Exception as exc:
        print(tag, "->", type(exc).__name__ + ":", str(exc)[:230])

s = AssemblySession()
s.open(proj / "sestavy/krabicka_s_vazbami.json")
r = s.result
print("před: complete", r.complete, "| instancí", len(r.instances), "| objem", round(r.volume_mm3, 2),
      "| can_undo", s.can_undo, "| dirty", s.dirty)
comp = "nozicka_1"
print("poloha", comp, s.assembly.component(comp).position)
attempt("set_placement x='H + neznamy'", lambda: s.set_placement(comp, position=["H + neznamy", 0, 0]) and "přijato")
r = s.result
st = r.status(comp)
print("po: complete", r.complete, "| instancí", len(r.instances), "| objem", round(r.volume_mm3, 2),
      "| can_undo", s.can_undo, "| dirty", s.dirty)
print("stav komponenty:", st.state, "|", st.reason)
print("zapsaná poloha:", s.assembly.component(comp).position)
attempt("check()", s.check)
attempt("bill() (jen řádky v paměti)", lambda: len(s.bill()))
attempt("write_bill (CSV)", lambda: s.write_bill(work / "kus.csv"))
attempt("export_step", lambda: s.export_step(work / "x.step"))
attempt("move_many_by", lambda: s.move_many_by(["vicko"], (1, 0, 0)))
print("-- srovnání: stejná chyba u parametru a u vzdálenosti vazby")
s.undo()
attempt("set_parameters {'mezera': 'H + neznamy'}", lambda: s.set_parameters({**s.assembly.parameters, "mezera": "H + neznamy"}))
attempt("set_constraint v1 value='H + neznamy'", lambda: s.set_constraint("v1", value="H + neznamy"))
print("po srovnání: complete", s.result.complete, "| can_undo", s.can_undo)
