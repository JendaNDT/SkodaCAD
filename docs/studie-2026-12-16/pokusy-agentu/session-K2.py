"""Pokus session-K2: Zastavit (cancel) během přepočtu po Zpět a historie Zpět/Znovu.

ModelSession se skutečným pomocným procesem (BackgroundRebuilder). Ukázka priruba.json se
jen čte (open_template), nic se neukládá. Stavy modelu rozlišuji parametrem t:
D0 = t 18 (ukázka), D1 = t 20, D2 = t 24.
"""
import os

os.environ["SKODACAD_HOME"] = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"

from skodacad.session import ModelSession  # noqa: E402
from skodacad.worker import BackgroundRebuilder  # noqa: E402

NAMES = {18: "D0", 20: "D1", 24: "D2", 30: "D3"}


def name(document) -> str:
    return NAMES.get(document.parameters["t"], f"t={document.parameters['t']}")


def state(session: ModelSession, title: str) -> None:
    shown = session.result.parameters["t"] if session.result is not None else None
    print(f"  [{title}] dokument={name(session.document)}  _undo={[name(d) for d in session._undo]}"
          f"  _redo={[name(d) for d in session._redo]}  spočítaný={name(session._computed)}"
          f"  těleso má t={shown:g}  computing={session.computing}")


def prepare(runner: BackgroundRebuilder) -> ModelSession:
    """D0 → D1 → D2, vše dopočítané; pak Zpět (běží přepočet D1) a hned Zastavit."""
    session = ModelSession(runner)
    session.open_template("examples/priruba.json")
    assert session.wait()
    session.set_parameter("t", "20")
    assert session.wait()
    session.set_parameter("t", "24")
    assert session.wait()
    state(session, "výchozí: D0→D1→D2 hotovo")
    session.undo()
    assert session.computing  # přepočet D1 běží na pozadí
    state(session, "po Zpět (přepočet běží)")
    stopped = session.cancel()
    state(session, f"po Zastavit (cancel vrátil {stopped})")
    return session


if __name__ == "__main__":
    runner = BackgroundRebuilder()
    try:
        print("=== 1) stav historie po: Zpět → Zastavit ===")
        s = prepare(runner)
        print(f"  očekávané při správné historii: dokument=D2, _undo=[D0, D1], _redo=[] "
              f"(nebo dokument=D1 dopočítaný)")
        print()
        print("=== 2) další Zpět (má vést na D1) ===")
        s.undo()
        assert s.wait()
        state(s, "po dalším Zpět")
        print(f"  → další Zpět skončil na {name(s.document)}"
              f" ({'D1 PŘESKOČENO' if name(s.document) != 'D1' else 'D1 – v pořádku'})")
        print()
        print("=== 3) místo toho Znovu, Znovu (kam vede) ===")
        s = prepare(runner)
        s.redo()
        assert s.wait()
        state(s, "po 1. Znovu")
        s.redo()
        assert s.wait()
        state(s, "po 2. Znovu")
        print()
        print("=== 4) místo toho nová úprava (t=30 → D3) ===")
        s = prepare(runner)
        s.set_parameter("t", "30")
        assert s.wait()
        state(s, "po nové úpravě")
        everything = [name(d) for d in (*s._undo, s.document, *s._redo)]
        print(f"  stavy dosažitelné přes Zpět/Znovu: {everything}"
              f" → D1 {'v historii NENÍ' if 'D1' not in everything else 'v historii je'}")
        walk = []
        while s.can_undo:
            s.undo()
            assert s.wait()
            walk.append(name(s.document))
        print(f"  opakované Zpět prochází: {walk}")
        print()
        print("=== 5) srovnání: Zastavit po dopředné úpravě (pokryté testy) ===")
        s = ModelSession(runner)
        s.open_template("examples/priruba.json")
        assert s.wait()
        s.set_parameter("t", "20")
        assert s.wait()
        s.set_parameter("t", "24")
        assert s.computing
        s.cancel()
        state(s, "D0→D1 hotovo, D2 zastaveno")
    finally:
        runner.close()
