"""Pokus ndt-metody-K2: zastavení konstrukčního návrhu během ověřování polovičním krokem.

Malý kvádr A x B x H s PT studií horní plochy, návrh mění A (70, 80), verify = True
(výchozí). Skutečný pomocný proces (BackgroundRebuilder), nic se nenapodobuje.

1) kontrola: celý běh na pozadí doběhne -> kolik řádků variant;
2) pokus: nový běh, počkám na první zprávu ověření (pending["variants"] delší než počet
   variant) a zavolám session.cancel() -> indexy variant v neúplném výsledku;
3) pokus: totéž, ale místo cancel() ukončím vlastní pomocný proces (pád procesu).
"""

from __future__ import annotations

import collections
import os
import sys
import time

HOME = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
OUT = "/tmp/claude-0/s/881969570313/scratchpad/pokusy"
os.environ.setdefault("SKODACAD_HOME", HOME)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

MODEL = {
    "format": "skodacad", "version": 24, "name": "K2 kvádr", "units": "mm",
    "material": "ocel",
    "parameters": {"A": 60, "B": 40, "H": 10},
    "features": [
        {"id": "obrys", "type": "sketch", "plane": "XY",
         "elements": [{"shape": "rectangle", "width": "A", "height": "B"}]},
        {"id": "blok", "type": "extrude", "sketch": "obrys", "distance": "H"},
    ],
    "ndt": {
        "studies": [{
            "id": "s1", "name": "PT horní plochy", "method": "PT",
            "target": {"kind": "faces", "faces": [
                {"face": {"at": [0, 0, 10], "normal": [0, 0, 1], "type": "plane"}}]},
            "pt": {"step_mm": 10},
        }],
        "design": {"study": "s1", "parameters": [{"name": "A", "values": [70, 80]}]},
    },
}


def indices(result) -> list[int]:
    return [v.index for v in result.variants]


def report(title: str, session) -> None:
    result = session.ndt_design
    print(f"--- {title}")
    print("failure:", repr(session.failure))
    if result is None:
        print("ndt_design: None")
        return
    idx = indices(result)
    print("complete:", result.complete)
    print("indexy variant v result.variants:", idx)
    print("verify u variant:", [(v.label, v.verify is not None) for v in result.variants])
    dup = {k: n for k, n in collections.Counter(idx).items() if n > 1}
    print("zdvojené indexy:", dup if dup else "žádné")
    rows = [result.row(v) for v in result.ranked()]
    print("řádky tabulky (ranked):", [(r["variant"], r["verify"] or "-") for r in rows])
    lines = result.summary()
    start = lines.index("Varianty:")
    print("souhrn, část Varianty:")
    for line in lines[start + 1:]:
        if line.startswith("  "):
            print("   ", line.strip()[:150])
    name = title.split()[0].strip(":").replace(")", "")
    csv_path = result.write_csv(f"{OUT}/ndt-metody-K2-{name}.csv")
    text = csv_path.read_text(encoding="utf-8-sig").splitlines()
    head = next(i for i, line in enumerate(text) if line.startswith("varianta;"))
    print("CSV řádky variant:", [line.split(";")[0] for line in text[head + 1:]])


def wait_for_verify(session, count: int, limit: float = 200.0) -> bool:
    """Čeká, až od pomocného procesu přijde víc zpráv design_variant, než je variant."""
    end = time.monotonic() + limit
    while time.monotonic() < end:
        session.poll()
        pending = session._design_pending
        if pending is None:
            return False  # doběhlo dřív
        if len(pending["variants"]) > count:
            return True
        time.sleep(0.01)
    return False


def main() -> int:
    from skodacad.document import Document
    from skodacad.ndt.study import part_fingerprint
    from skodacad.session import ModelSession
    from skodacad.worker import BackgroundRebuilder

    data = MODEL
    data["ndt"]["studies"][0]["part"] = part_fingerprint(Document.from_dict(data))
    runner = BackgroundRebuilder()
    try:
        session = ModelSession(runner)
        session.document = Document.from_dict(data)
        session.rebuild()
        assert session.wait(120), session.failure
        print("díl:", session.result.ok, "studie:", [(s.id, s.state) for s in session.ndt_studies])
        count = 3  # původní díl + V1 + V2

        # 1) kontrola: celý běh
        started = time.monotonic()
        assert session.start_ndt_design() is None
        assert session.wait(240), "nedoběhlo"
        print(f"celý běh: {time.monotonic() - started:.1f} s")
        report("1) dokončený běh", session)

        # 2a) zastavení po PRVNÍ zprávě ověření (ověřený je zatím jen původní díl)
        started = time.monotonic()
        session.start_ndt_design()
        got = wait_for_verify(session, count)
        seen = len(session._design_pending["variants"]) if session._design_pending else None
        print(f"\nčekání na 1. zprávu ověření: {got}, zpráv design_variant: {seen}, "
              f"progress: {session.ndt_design_progress!r}, {time.monotonic() - started:.1f} s")
        if not got:
            print("NEPODAŘILO SE trefit okno ověřování")
            return 1
        print("cancel():", session.cancel())
        report("2a) zastaveno po 1. zprávě ověření", session)

        # 2b) zastavení po DRUHÉ zprávě ověření (ověřený je původní díl a V1)
        started = time.monotonic()
        session.start_ndt_design()
        got = wait_for_verify(session, count + 1)
        seen = len(session._design_pending["variants"]) if session._design_pending else None
        print(f"\nčekání na 2. zprávu ověření: {got}, zpráv design_variant: {seen}, "
              f"progress: {session.ndt_design_progress!r}, {time.monotonic() - started:.1f} s")
        if not got:
            print("NEPODAŘILO SE trefit okno ověřování")
            return 1
        print("cancel():", session.cancel())
        report("2b) zastaveno po 2. zprávě ověření", session)

        # 3) pád pomocného procesu po druhé zprávě ověření (ukončuji jen vlastní proces)
        started = time.monotonic()
        session.start_ndt_design()
        got = wait_for_verify(session, count + 1)
        print(f"\nčekání na 2. zprávu ověření: {got}, {time.monotonic() - started:.1f} s")
        if not got:
            print("NEPODAŘILO SE trefit okno ověřování")
            return 1
        worker = runner._active
        print("ukončuji vlastní pomocný proces pid", worker.process.pid)
        worker.process.kill()
        worker.process.join(timeout=10)
        assert session.wait(30)
        report("3) pád pomocného procesu po 2. zprávě ověření", session)
    finally:
        runner.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
