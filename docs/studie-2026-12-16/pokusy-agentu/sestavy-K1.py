"""K1: Zpět po uložení ukázky jinam (copy_parts) a po Uložit jako do jiné složky."""
import shutil, tempfile
from pathlib import Path
from skodacad.assembly_session import AssemblySession

REPO = Path("/home/user/SkodaCAD")
work = Path(tempfile.mkdtemp(prefix="k1-", dir=Path(__file__).parent))

def show(tag, s):
    r = s.result
    print(tag, "| path:", s.path.relative_to(work) if work in s.path.parents else s.path,
          "| complete:", r.complete, "| dirty:", s.dirty)
    for c in s.assembly.components:
        st = r.status(c.id)
        print("   ", c.id, "path=", c.path, "state=", st.state, "reason=", st.reason, "pos=", c.position)

# --- A: ukázka přímo z examples (jen čtení), uložení jinam s kopií dílů
s = AssemblySession()
s.open(REPO / "examples/sestavy/krabicka_s_vickem.json")
show("A0 otevřeno", s)
s.set_placement("vicko", position=[0, 0, "H + t + 5"])
show("A1 posun víčka", s)
target = work / "A" / "moje.json"
target.parent.mkdir()
s.save(target, copy_parts=True)
show("A2 uloženo jinam (copy_parts)", s)
print("   can_undo:", s.can_undo)
s.undo()
show("A3 po Zpět", s)
s.save()
print("   uložený soubor po dalším Uložit:", [ (c["id"], c["source"]["path"]) for c in __import__("json").loads(target.read_text())["components"]])

# --- B: vlastní projekt, Uložit jako do jiné složky (bez kopie dílů)
proj = work / "B" / "projekt"
shutil.copytree(REPO / "examples/sestavy", proj / "sestavy")
shutil.copy(REPO / "examples/krabicka.json", proj / "krabicka.json")
s = AssemblySession()
s.open(proj / "sestavy/krabicka_s_vickem.json")
s.set_placement("vicko", position=[0, 0, "H + t + 5"])
other = work / "B" / "jinde" / "hlouba" / "kopie.json"
other.parent.mkdir(parents=True)
s.save(other)
show("B2 Uložit jako jinam", s)
s.undo()
show("B3 po Zpět", s)
