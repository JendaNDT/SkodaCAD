"""Pokus session-K5: odebrání poslední NDT studie a zadání konstrukčního návrhu (ndt.design).

Spouští se z kořene repozitáře, nic v něm nemění (ukázka se jen čte, nic se neukládá).
"""
import json
import os

os.environ["SKODACAD_HOME"] = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"

from skodacad.document import DocumentError  # noqa: E402
from skodacad.session import ModelSession  # noqa: E402


def stav(session: ModelSession, nadpis: str) -> None:
    ndt = session.document.ndt
    studie = [s["id"] for s in (ndt or {}).get("studies", [])]
    design = (ndt or {}).get("design")
    print(f"  [{nadpis}] ndt je None: {ndt is None}; studie: {studie}; "
          f"design: {json.dumps(design, ensure_ascii=False) if design else design}; "
          f"can_undo={session.can_undo} kroků Zpět={len(session._undo)}")


print("=== A) cílová studie návrhu (s3) mezi více studiemi ===")
a = ModelSession()
a.open_template("examples/ndt/navrh_kapsa.json")
stav(a, "po otevření")
try:
    a.remove_ndt_study("s3")
    print("  remove_ndt_study('s3'): PŘIJATO bez chyby")
except DocumentError as exc:
    print(f"  remove_ndt_study('s3'): DocumentError: {exc}")
stav(a, "po pokusu o odebrání s3")

print()
print("=== B) táž studie s3, ale jako POSLEDNÍ studie modelu ===")
b = ModelSession()
b.open_template("examples/ndt/navrh_kapsa.json")
for sid in ("s1", "s2"):
    b.remove_ndt_study(sid)
stav(b, "po odebrání s1 a s2")
print(f"  ndt_design_settings() před: {b.ndt_design_settings() is not None}")
try:
    vysledek = b.remove_ndt_study("s3")
    print(f"  remove_ndt_study('s3'): PŘIJATO bez chyby (výsledek ok={vysledek.ok})")
except DocumentError as exc:
    print(f"  remove_ndt_study('s3'): DocumentError: {exc}")
stav(b, "po odebrání s3")
print(f"  ndt_design_settings() po: {b.ndt_design_settings()}")
print(f"  'design' v to_dict(): {'design' in (b.document.to_dict().get('ndt') or {})}; "
      f"'ndt' v to_dict(): {'ndt' in b.document.to_dict()}")
b.undo()
stav(b, "po jednom Zpět")
print(f"  ndt_design_settings() po Zpět: {b.ndt_design_settings() is not None}")

print()
print("=== C) kontrola: jde zadání návrhu odebrat výslovně? (set_ndt_design(None)) ===")
c = ModelSession()
c.open_template("examples/ndt/navrh_kapsa.json")
c.set_ndt_design(None)
stav(c, "po set_ndt_design(None)")
try:
    c.remove_ndt_study("s3")
    print("  remove_ndt_study('s3') bez zadání návrhu: PŘIJATO")
except DocumentError as exc:
    print(f"  remove_ndt_study('s3') bez zadání návrhu: DocumentError: {exc}")
stav(c, "konec")
