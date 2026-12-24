"""Pokusy sestavy-K1…K5 nad kopií ukázek (jádro AssemblySession, bez okna)."""
import shutil, tempfile, traceback
from pathlib import Path
from skodacad.assembly_session import AssemblySession
ROOT = Path("/home/user/SkodaCAD/examples")
tmp = Path(tempfile.mkdtemp(prefix="sestavy-", dir="/tmp/claude-0/s/881969570313/scratchpad/pokusy2"))
shutil.copytree(ROOT / "sestavy", tmp / "a" / "sestavy"); shutil.copy(ROOT / "krabicka.json", tmp / "a")
def states(s): return {x.ids: x.state for x in s.result.statuses}
def attempt(label, fn):
    try: r = fn(); print(f"{label}: proběhlo", "" if r is None else type(r).__name__)
    except Exception as e: print(f"{label}: {type(e).__name__}: {e}")
print("== K1 Zpět po Uložit jako jinam")
s = AssemblySession(); s.open(tmp / "a/sestavy/krabicka_s_vickem.json")
print("před:", states(s)); first = s.assembly.components[-1].id
s.set_placement(first, position=[0, 0, 5])
(tmp / "b/c/d").mkdir(parents=True); s.save(tmp / "b/c/d/kopie.json"); print("po uložení jinam:", states(s))
s.undo(); print("po Zpět:", states(s), "complete =", s.result.complete); print("cesty:", [c.path for c in s.assembly.components])
print("== K2 round/min v parametrech a poloze")
s = AssemblySession(); s.open(tmp / "a/sestavy/krabicka_s_vickem.json")
cid = s.assembly.components[-1].id
attempt("set_placement round(5, 1)", lambda: s.set_placement(cid, position=["round(5, 1)", 0, 0]))
print("== K3 nevyhodnotitelný výraz polohy")
s = AssemblySession(); s.open(tmp / "a/sestavy/krabicka_s_vickem.json"); n = len(s._undo)
attempt("set_placement neznamy+1", lambda: s.set_placement(cid, position=["neznamy + 1", 0, 0]))
print("stavy:", states(s), "complete =", s.result.complete, "kroků Zpět +", len(s._undo) - n)
print("== K4 posun výrazu (D) + (E); soubor mimo UTF-8")
s = AssemblySession(); s.open(tmp / "a/sestavy/krabicka_s_vickem.json")
attempt("parametry", lambda: s.set_parameters({**dict(s.assembly.parameters), "D": 1, "E": 2}))
attempt("poloha (D) + (E)", lambda: s.set_placement(cid, position=["(D) + (E)", 0, 0]))
attempt("move_many_by", lambda: s.move_many_by([cid], (1, 0, 0)))
bad = tmp / "a/sestavy/bad.json"; bad.write_bytes('{"kind": "assembly", "name": "krabi\xe8ka"}'.encode("latin-1"))
attempt("open cp1250", lambda: AssemblySession().open(bad))
