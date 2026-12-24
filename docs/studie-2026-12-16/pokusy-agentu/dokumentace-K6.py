"""Pokus dokumentace-K6: nastavení AI (nastaveni.json) se zapisuje přímo do cílového souboru.

Spuštění z kořene repozitáře:
  cd /home/user/SkodaCAD && SKODACAD_HOME=.../pokusy/home PYTHONDONTWRITEBYTECODE=1 \
      timeout 120 .venv/bin/python .../pokusy/dokumentace-K6.py

Rodič spouští malé podprocesy (režimy níže). Vše se zapisuje jen do
.../pokusy/home/dokumentace-K6 (vlastní podsložka profilu, aby pokus nerušil jiné úlohy).
Klíč je smyšlený text, žádné volání sítě ani API.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

BASE = Path("/tmp/claude-0/s/881969570313/scratchpad/pokusy")
HOME = BASE / "home" / "dokumentace-K6"
FAKE_KEY = "sk-pokus-NENI-SKUTECNY-KLIC-0123456789"


# ----------------------------------------------------------------------------- podprocesy


def _hook(events: list[str], folder: str):
    wanted = {"open", "os.rename", "os.remove", "os.chmod", "os.mkdir", "tempfile.mkstemp"}

    def hook(event: str, args: tuple) -> None:
        if event not in wanted:
            return
        text = " ".join(str(a) for a in args if a is not None)
        if folder in text:
            events.append(f"{event}: " + ", ".join(
                str(a).replace(folder + "/", "") for a in args if a is not None))
    return hook


def _settings(model: str = "claude-opus-5-5"):
    from skodacad.assistant import AssistantSettings

    return AssistantSettings(api_key=FAKE_KEY, model=model, effort="high")


def _document():
    from skodacad.document import Document

    return Document.from_dict({
        "format": "skodacad", "version": 24, "name": "Pokus K6", "material": "ocel",
        "parameters": {"a": 40},
        "features": [
            {"id": "s1", "type": "sketch", "plane": "XY",
             "elements": [{"type": "rectangle", "width": "a", "height": 30}]},
            {"id": "e1", "type": "extrude", "sketch": "s1", "distance": 10},
        ]})


def _save(kind: str, path: Path, variant: str) -> None:
    if kind == "nastaveni":
        _settings(variant or "claude-opus-5-5").save(path)
    elif kind == "model":
        document = _document()
        if variant:
            document.name = variant
        document.save(path)
    elif kind == "knihovna":
        from skodacad.ndt import library

        profile = next(iter(library.PROBES.values()))
        library.save_user_probe(path, variant or "Moje sonda", profile.probe)
    else:
        raise SystemExit(f"neznámý druh {kind}")


def child(argv: list[str]) -> None:
    mode, kind, target = argv[0], argv[1], Path(argv[2])
    variant = argv[3] if len(argv) > 3 else ""
    if mode == "trace":
        events: list[str] = []
        # napřed importy (ať se do výpisu nepletou soubory modulů), pak teprve hák
        _settings()
        _document()
        from skodacad.ndt import library  # noqa: F401
        sys.addaudithook(_hook(events, str(target.parent)))
        _save(kind, target, variant)
        print(json.dumps(events, ensure_ascii=False))
    elif mode == "limit":
        import resource

        limit = int(argv[4])
        _settings()
        _document()
        from skodacad.ndt import library  # noqa: F401
        resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
        try:
            _save(kind, target, variant)
        except BaseException as exc:  # noqa: BLE001 – chceme vidět přesně, co vyletí
            print(json.dumps({"vyjimka": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        else:
            print(json.dumps({"vyjimka": None}))
    elif mode == "load":
        from skodacad.assistant import AssistantError, AssistantSettings, make_client, settings_path, user_dir

        os.environ.pop("ANTHROPIC_API_KEY", None)
        path = settings_path(user_dir())
        loaded = AssistantSettings.load(path)
        out = {"cesta": str(path), "api_key": loaded.api_key, "model": loaded.model,
               "effort": loaded.effort, "key()": loaded.key()}
        try:
            make_client(loaded)  # bez klíče jen vyhodí českou chybu, žádná síť
            out["make_client"] = "klient vytvořen (síť se nevolá)"
        except AssistantError as exc:
            out["make_client"] = f"AssistantError: {str(exc)[:60]}…"
        print(json.dumps(out, ensure_ascii=False))
    elif mode == "save-default":
        # přesně to, co udělá okno po potvrzení dialogu Nastavení AI (apply_settings → save)
        from skodacad.assistant import AssistantSettings, settings_path, user_dir

        path = settings_path(user_dir())
        loaded = AssistantSettings.load(path)
        loaded.model = "claude-sonnet-5-5"
        import warnings

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            loaded.save(path)
        print(json.dumps({"vyjimka": None, "varovani": [str(w.message) for w in caught]}))
    else:
        raise SystemExit(f"neznámý režim {mode}")


# ----------------------------------------------------------------------------- rodič


def run(*args: str) -> dict | list:
    env = dict(os.environ, SKODACAD_HOME=str(HOME), PYTHONDONTWRITEBYTECODE="1")
    env.pop("ANTHROPIC_API_KEY", None)
    done = subprocess.run([sys.executable, __file__, "--child", *args], env=env,
                          capture_output=True, text=True, timeout=100)
    if done.returncode != 0 or not done.stdout.strip():
        return {"navratovy_kod": done.returncode, "stderr": done.stderr.strip()[-400:]}
    return json.loads(done.stdout.strip().splitlines()[-1])


def state(path: Path) -> str:
    if not path.exists():
        return "NEEXISTUJE"
    raw = path.read_bytes()
    try:
        json.loads(raw.decode("utf-8"))
        valid = "platný JSON"
    except ValueError as exc:
        valid = f"NEPLATNÝ JSON ({exc})"
    return f"{len(raw)} B, inode {path.stat().st_ino}, {valid}"


def listing(folder: Path) -> str:
    return ", ".join(sorted(p.name for p in folder.iterdir())) or "(prázdná)"


def main() -> None:
    import shutil

    if HOME.exists():
        shutil.rmtree(HOME)  # jen vlastní podsložka pokusu
    HOME.mkdir(parents=True)
    settings = HOME / "nastaveni.json"
    model = HOME / "model.json"
    library = HOME / "ndt-knihovna.json"

    print("== 1) Jak se soubory zapisují (audit událostí Pythonu, cesty vůči složce pokusu) ==")
    for kind, path in (("nastaveni", settings), ("model", model), ("knihovna", library)):
        run("trace", kind, str(path))                       # první uložení (soubor vznikne)
        before = path.stat().st_ino
        events = run("trace", kind, str(path), {"nastaveni": "claude-sonnet-5-5",
                                                "model": "Pokus K6 b",
                                                "knihovna": "Moje sonda"}[kind])
        after = path.stat().st_ino
        print(f"-- {kind}: druhé uložení přes existující soubor")
        for line in events:
            print("   ", line)
        print(f"    inode před {before}, po {after} →",
              "STEJNÝ soubor přepsán na místě" if before == after else "soubor vyměněn za nový")

    print()
    print("== 2) Přerušený zápis (RLIMIT_FSIZE = 60 B v podprocesu: zápis skončí po 60 bajtech) ==")
    # výchozí stav: platné soubory; do nastavení přidám i jinou položku (ostatní položky souboru)
    data = json.loads(settings.read_text(encoding="utf-8"))
    data["jina_polozka"] = {"poznamka": "nesouvisí s AI", "cislo": 42}
    settings.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    originals = {}
    for kind, path in (("nastaveni", settings), ("model", model), ("knihovna", library)):
        originals[kind] = path.read_bytes()
        print(f"-- {kind} před: {state(path)}")
        outcome = run("limit", kind, str(path), {"nastaveni": "claude-sonnet-5-5",
                                                 "model": "Pokus K6 c",
                                                 "knihovna": "Druha sonda"}[kind], "60")
        print(f"   uložení s limitem → {outcome}")
        print(f"   {kind} po:   {state(path)}")
        print("   původní obsah zachován:", path.read_bytes() == originals[kind])
        if path.read_bytes() != originals[kind]:
            print("   obsah souboru teď:", repr(path.read_text(encoding='utf-8', errors='replace')))
    print("   složka po pokusech:", listing(HOME))

    print()
    print("== 3) Co udělá aplikace s poškozeným nastaveni.json ==")
    print("   načtení (AssistantSettings.load + make_client):", run("load", "-", str(settings)))
    print("   další uložení (jako po potvrzení dialogu Nastavení AI):",
          run("save-default", "-", str(settings)))
    print("   nastaveni.json po dalším uložení:", state(settings))
    after = json.loads(settings.read_text(encoding="utf-8"))
    print("   klíče v souboru:", sorted(after), "| api_key:", repr(after["ai"]["api_key"]))
    print("   položka 'jina_polozka' přežila:", "jina_polozka" in after)
    print("   smyšlený klíč přežil:", after["ai"]["api_key"] == FAKE_KEY)
    print("   záloha poškozeného souboru ve složce:", listing(HOME))

    print()
    print("== 4) Kontrola: platný soubor s jinou položkou se při uložení zachová ==")
    data = {"ai": {"api_key": FAKE_KEY, "model": "claude-opus-5-5", "effort": "high"},
            "jina_polozka": {"cislo": 42}}
    settings.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    run("save-default", "-", str(settings))
    after = json.loads(settings.read_text(encoding="utf-8"))
    print("   klíče v souboru:", sorted(after), "| model:", after["ai"]["model"],
          "| klíč zachován:", after["ai"]["api_key"] == FAKE_KEY)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        child(sys.argv[2:])
    else:
        main()
