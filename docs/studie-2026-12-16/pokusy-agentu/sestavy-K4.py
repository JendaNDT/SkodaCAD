"""K4: (a) _offset_value a float(), (b) Assembly.load v jiném kódování."""
import json, shutil, tempfile
from pathlib import Path
from skodacad.assembly import Assembly
from skodacad.assembly_session import AssemblySession, _offset_value

REPO = Path("/home/user/SkodaCAD")
work = Path(tempfile.mkdtemp(prefix="k4-", dir=Path(__file__).parent))
proj = work / "projekt"
shutil.copytree(REPO / "examples/sestavy", proj / "sestavy")
shutil.copy(REPO / "examples/krabicka.json", proj / "krabicka.json")

def attempt(tag, fn):
    try:
        out = fn()
        print(tag, "-> OK", repr(out)[:120])
    except Exception as exc:
        print(tag, "->", type(exc).__name__ + ":", str(exc)[:300])

print("== a1 _offset_value přímo")
for value, amount in (("(D) + (E)", 1.0), ("(H) + (1-2)", 1.0), ("(a) * (b) + (3)", -3.0),
                      ("(a) * (b) + (3)", 2.0), ("(H) + (2.5)", 1.0)):
    attempt(f"_offset_value({value!r}, {amount})", lambda v=value, a=amount: _offset_value(v, a))

print("== a2 přes session.move_many_by (hromadný posun vybraných komponent)")
src = json.loads((proj / "sestavy/krabicka_s_vickem.json").read_text(encoding="utf-8"))
src["parameters"].update({"D": 3, "E": 2, "a": 2, "b": 4})
for c in src["components"]:
    if c["id"] == "nozicka_1":
        c["placement"]["position"][0] = "(D) + (E)"
    if c["id"] == "nozicka_2":
        c["placement"]["position"][0] = "(a) * (b) + (3)"
f = proj / "sestavy/vyrazy.json"
f.write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
s = AssemblySession()
s.open(f)
print("   complete:", s.result.complete, "| fixed:", [(c.id, c.fixed) for c in s.assembly.components][:3])
attempt("move_many_by(['nozicka_1'], (1,0,0))  x='(D) + (E)'", lambda: s.move_many_by(["nozicka_1"], (1, 0, 0)) and "přijato")
attempt("move_many_by(['nozicka_2'], (-3,0,0)) x='(a) * (b) + (3)'", lambda: s.move_many_by(["nozicka_2"], (-3, 0, 0)) and "přijato")
attempt("move_many_by(['nozicka_2'], (2,0,0))  x='(a) * (b) + (3)'", lambda: s.move_many_by(["nozicka_2"], (2, 0, 0)) and "přijato")
print("   poloha nozicka_2 po posunu o 2:", s.assembly.component("nozicka_2").position,
      "| skutečné x:", [round(i.part.bounding_box().center().X, 6) for i in s.result.instances if i.ids == ("nozicka_2",)],
      "(a*b+3+2 = 13)")

print("== b Assembly.load / session.open se souborem v cp1250")
text = (proj / "sestavy/krabicka_s_vickem.json").read_text(encoding="utf-8")
g = proj / "sestavy/cp1250.json"
g.write_bytes(text.encode("cp1250"))
attempt("Assembly.load(cp1250.json)", lambda: Assembly.load(g))
attempt("AssemblySession().open(cp1250.json)", lambda: AssemblySession().open(g))
print("   UnicodeDecodeError je podtřída ValueError:", issubclass(UnicodeDecodeError, ValueError),
      "| OSError:", issubclass(UnicodeDecodeError, OSError))
