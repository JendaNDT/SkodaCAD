"""Průzkum pro K4: doba přepočtu ukázek (jen čtení examples/), abych vybral pomalý díl."""
import json
import os
import sys
import time
from pathlib import Path

os.environ["SKODACAD_HOME"] = "/tmp/claude-0/s/881969570313/scratchpad/pokusy/home"
REPO = Path("/home/user/SkodaCAD")


def main() -> None:
    from skodacad.document import Document
    from skodacad.rebuild import rebuild

    rows = []
    budget = time.monotonic() + 200
    for path in sorted((REPO / "examples").glob("*.json")):
        if time.monotonic() > budget:
            print("limit času – končím dřív")
            break
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("kind") == "assembly":
            continue
        started = time.monotonic()
        try:
            result = rebuild(Document.from_dict(data))
            edges = len(result.part.edges()) if result.part is not None else 0
            rows.append((time.monotonic() - started, path.name, edges, result.ok))
        except Exception as exc:  # noqa: BLE001
            rows.append((time.monotonic() - started, path.name, -1, repr(exc)[:60]))
    for took, name, edges, ok in sorted(rows, reverse=True)[:15]:
        print(f"{took:6.2f} s  {name:34s} hran {edges:5d}  ok={ok}")


if __name__ == "__main__":
    main()
