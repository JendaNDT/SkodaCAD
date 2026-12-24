"""K2: TypeError z funkcí ve výrazech (poloha, vazba, otevření, CLI)."""
import json, shutil, tempfile, subprocess, sys, traceback
from pathlib import Path
from skodacad import expressions
from skodacad.assembly_session import AssemblySession

REPO = Path("/home/user/SkodaCAD")
work = Path(tempfile.mkdtemp(prefix="k2-", dir=Path(__file__).parent))
proj = work / "projekt"
shutil.copytree(REPO / "examples/sestavy", proj / "sestavy")
shutil.copy(REPO / "examples/krabicka.json", proj / "krabicka.json")

def attempt(tag, fn):
    try:
        out = fn()
        print(tag, "-> OK", repr(out)[:80])
    except Exception as exc:
        print(tag, "->", type(exc).__module__ + "." + type(exc).__name__ + ":", exc)

print("== 1 evaluate přímo")
for text in ("round(H, 1)", "max(3)", "sqrt()", "round(H)", "min(1, 2)"):
    attempt(f"evaluate({text!r})", lambda t=text: expressions.evaluate(t, {"H": 12.34}))

print("== 2 poloha z formuláře (session.set_placement)")
s = AssemblySession()
s.open(proj / "sestavy/krabicka_s_vickem.json")
before = s.assembly.to_dict()
attempt("set_placement z='round(H, 1)'", lambda: s.set_placement("vicko", position=[0, 0, "round(H, 1)"]))
print("   recept beze změny:", s.assembly.to_dict() == before, "| can_undo:", s.can_undo)

print("== 3 vzdálenost vazby")
s2 = AssemblySession()
s2.open(proj / "sestavy/krabicka_s_vazbami.json")
dist = [c for c in s2.assembly.constraints if c.type == "distance"]
print("   vazby vzdálenosti:", [(c.id, c.value) for c in dist])
if dist:
    attempt("set_constraint value='max(3)'", lambda: s2.set_constraint(dist[0].id, value="max(3)"))

print("== 4 otevření ručně upraveného souboru")
bad = proj / "sestavy/rucne.json"
data = json.loads((proj / "sestavy/krabicka_s_vickem.json").read_text(encoding="utf-8"))
for c in data["components"]:
    if c["id"] == "vicko":
        c["placement"]["position"][2] = "round(H, 1)"
bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
s3 = AssemblySession()
s3.open(proj / "sestavy/krabicka_s_vazbami.json")
old_result, old_name = s3.result, s3.assembly.name
attempt("open(rucne.json)", lambda: s3.open(bad))
print("   assembly.name teď:", s3.assembly.name, "(dřív:", old_name + ")", "| path:", s3.path.name,
      "| result je starý:", s3.result is old_result,
      "| komponent v result:", len(s3.result.statuses), "v assembly:", len(s3.assembly.components))

print("== 5 příkazová řádka")
p = subprocess.run([sys.executable, "-m", "skodacad.cli", "sestava", str(bad)],
                   capture_output=True, text=True, timeout=100)
print("   návratový kód:", p.returncode)
print("   stdout:", p.stdout[-300:])
print("   stderr (konec):", p.stderr[-400:])
