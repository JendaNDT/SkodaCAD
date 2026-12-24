"""Uloží stav studie ze scratchpadu do repozitáře: docs/studie-2026-12-16/ (data, mapy, nástroje, pokusy, přehled nálezů).

Spuštění:  python3 uloz.py      (jde pouštět opakovaně – složku data/mapy/pokusy přepíše aktuálním stavem)
README.md ve složce studie se nepřepisuje (píše se ručně).
"""
import glob
import json
import os
import shutil
import subprocess
from collections import Counter, defaultdict

SRC = "/tmp/claude-0/s/881969570313/scratchpad"
DST = "/home/user/SkodaCAD/docs/studie-2026-12-16"

AREAS = [
    ("jadro", "Jádro dílu, formát souboru, příkazová řádka a AI asistent"),
    ("prvky", "Výběr ploch a hran, pokročilé prvky modelování a import STEP"),
    ("skica-vykres", "Skica a řešič vazeb, měření, řez, mapa tloušťky a výkres"),
    ("session", "ModelSession (otevřený model) a přepočet na pozadí"),
    ("sestavy", "Sestavy: formát, sestavení, vazby, kontroly a okno sestavy"),
    ("ndt-ut", "NDT: geometrie, sonda, UT paprsek, pokrytí, návrh poloh, plán dráhy"),
    ("ndt-metody", "NDT: PT, MT, RT, předběžný audit a konstrukční návrh"),
    ("okno", "Hlavní okno: rám, karty, lišta, paleta, strom, pilulka, hledání"),
    ("prohlizec-selftest", "3D prohlížeč OCCT, spuštění aplikace a self-test"),
    ("panely", "Pravá karta: editor prvku, panely NDT, průvodce, audit, dialogy, AI"),
    ("testy-ci", "Testy, GitHub Actions, sestavení balíčků a výkonnostní měření"),
    ("dokumentace", "Dokumentace, roadmapa a skutečný stav projektu"),
]


def load(name, default):
    path = os.path.join(SRC, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


def save(name, value):
    with open(os.path.join(SRC, name), "w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=1)


def merge():
    """Přidá ruční doplněk (doplnek.py) k datům, která sber.py a verdikty.py právě přepsaly."""
    maps, findings = load("mapy.json", {}), load("nalezy.json", [])
    known = {f["id"] for f in findings}
    for key, area in load("mapy-doplnek.json", {}).items():
        maps[key] = area
        for letter, kind, name in (("R", "rozpor", "rozpory"), ("K", "riziko", "rizika")):
            for j, item in enumerate(area.get(name) or [], 1):
                if f"{key}-{letter}{j}" not in known:
                    findings.append({"id": f"{key}-{letter}{j}", "druh": kind, "oblast": area["oblast"], **item})
        lines = [f"OBLAST: {area['oblast']}", "", f"SHRNUTÍ: {area['shrnuti']}"]
        for name in ("jak_to_funguje", "vstupni_body", "invarianty_a_pasti", "otevrene_body", "doporuceni", "neprecteno"):
            lines += ["", f"{name.upper()}:", *(f" • {x}" for x in area[name])]
        lines += ["", f"TESTY: {area['testy']}", "", "KLÍČOVÉ SOUBORY:"]
        lines += [f" • {f['soubor']} [{f['precteno']}] – {f['uloha']}" for f in area["klicove_soubory"]]
        lines += ["", "ROZPORY A RIZIKA: viz nalezy.md", ""]
        with open(os.path.join(SRC, f"mapa-{key}.txt"), "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines))
    save("mapy.json", maps)
    save("nalezy.json", findings)
    save("verdikty.json", {**load("verdikty.json", {}), **load("verdikty-doplnek.json", {})})
    save("pokusy.json", {**load("pokusy.json", {}), **load("pokusy-doplnek.json", {})})


def cell(text, limit=None):
    text = " ".join(str(text or "").split()).replace("|", "\\|")
    if limit and len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def area_of(finding_id):
    return finding_id.rsplit("-", 1)[0]


def main():
    subprocess.run(["python3", os.path.join(SRC, "verdikty.py"), "stav"], check=True, capture_output=True)
    subprocess.run(["python3", os.path.join(SRC, "sber.py"), "stav"], check=False, capture_output=True)

    subprocess.run(["python3", os.path.join(SRC, "doplnek.py")], check=True, capture_output=True)
    merge()

    for sub in ("data", "mapy", "nastroje", "pokusy-agentu", "pokusy-moje", "behy"):
        shutil.rmtree(os.path.join(DST, sub), ignore_errors=True)

    for name in ("mapy.json", "nalezy.json", "verdikty.json", "pokusy.json", "moje-pokusy.json"):
        if os.path.exists(os.path.join(SRC, name)):
            copy(os.path.join(SRC, name), os.path.join(DST, "data", name))
    for path in sorted(glob.glob(os.path.join(SRC, "mapa-*.txt"))):
        if os.path.getsize(path) > 0:
            copy(path, os.path.join(DST, "mapy", os.path.basename(path)))
    for name in ("sber.py", "verdikty.py", "davka.py", "davka_pokusy.py", "pokryti.py", "uloz.py",
                 "ctenari.js", "overeni.js", "pokusy.js", "doplnek.py"):
        if os.path.exists(os.path.join(SRC, name)):
            copy(os.path.join(SRC, name), os.path.join(DST, "nastroje", name))
    for path in sorted(glob.glob(os.path.join(SRC, "davka-*.json")) + glob.glob(os.path.join(SRC, "pokusy-davka-*.json"))):
        copy(path, os.path.join(DST, "nastroje", "davky", os.path.basename(path)))
    for path in sorted(glob.glob(os.path.join(SRC, "pokusy", "*.py")) + glob.glob(os.path.join(SRC, "pokusy", "*.out"))):
        copy(path, os.path.join(DST, "pokusy-agentu", os.path.basename(path)))
    for path in sorted(glob.glob(os.path.join(SRC, "overeni", "*.py"))):
        copy(path, os.path.join(DST, "pokusy-agentu", "overeni-" + os.path.basename(path)))
    for name in ("zavit_mereni.py", "zavit_par.py", "zavit_starnuti.py", "alt_kolecko.py", "okno_vyraz.py",
                 "nahled_harness.py", "selftest_stopky.py"):
        if os.path.exists(os.path.join(SRC, name)):
            copy(os.path.join(SRC, name), os.path.join(DST, "pokusy-moje", name))
    for path in sorted(glob.glob(os.path.join(SRC, "pokusy2", "*.py")) + glob.glob(os.path.join(SRC, "pokusy2", "*.out"))):
        copy(path, os.path.join(DST, "pokusy-moje", os.path.basename(path)))
    for path in sorted(glob.glob(os.path.join(SRC, "zavit", "*.txt"))):
        copy(path, os.path.join(DST, "pokusy-moje", "zavit-" + os.path.basename(path)))
    extra = {
        os.path.join(SRC, "pytest", "vystup.txt"): "behy/pytest-cela-sada.txt",
        "/home/user/SkodaCAD/out/self-test.txt": "behy/self-test-1-chyba.txt",
        "/home/user/SkodaCAD/out/self-test-2.txt": "behy/self-test-2-ok.txt",
        "/home/user/SkodaCAD/out/okno.png": "behy/okno.png",
    }
    for src, rel in extra.items():
        if os.path.exists(src):
            copy(src, os.path.join(DST, rel))

    findings = load("nalezy.json", [])
    verdicts = load("verdikty.json", {})
    trials = load("pokusy.json", {})
    mine = load("moje-pokusy.json", {})
    maps = load("mapy.json", {})

    by_area = defaultdict(list)
    for finding in findings:
        by_area[area_of(finding["id"])].append(finding)

    count_v = Counter(verdicts[f["id"]]["vysledek"] if f["id"] in verdicts else "čeká" for f in findings)
    count_t = Counter(trials[f["id"]]["vysledek"] for f in findings if f["id"] in trials)

    lines = [
        "# Nálezy studie ŠkodaCAD – přehled (generováno `nastroje/uloz.py`)",
        "",
        "Tento soubor se **nepíše ručně**. Vzniká z `data/nalezy.json` (nálezy čtenářů), `data/verdikty.json`",
        "(nezávislé ověření čtením kódu), `data/pokusy.json` (pokusy spuštěním) a `data/moje-pokusy.json`",
        "(pokusy hlavního modelu). Plná znění, důkazy a skripty jsou v těch souborech a ve složkách `pokusy-*`.",
        "",
        f"- Nálezů celkem: **{len(findings)}**",
        "- Ověření čtením: " + ", ".join(f"{k} {v}" for k, v in sorted(count_v.items())),
        "- Pokusy spuštěním: " + (", ".join(f"{k} {v}" for k, v in sorted(count_t.items())) or "žádné"),
        f"- Vlastní pokusy hlavního modelu: {len(mine)} (viz konec souboru)",
        "",
        "Význam sloupců: **R** = nesoulad dokumentace a kódu, **K** = riziko nebo chyba chování.",
        "Ověření: *potvrzeno* / *castecne* (platí s upřesněním) / *vyvraceno* / *čeká* (ověřovatel nedoběhl).",
        "Pokus: *reprodukovano* = chování se podařilo vyvolat spuštěním; prázdné = pokus nebyl zadán nebo nedoběhl.",
        "",
        "| Oblast | Mapa | Nálezů | Ověřeno | Čeká | Pokusů |",
        "|---|---|---|---|---|---|",
    ]
    for key, title in AREAS:
        items = by_area.get(key, [])
        done = sum(1 for f in items if f["id"] in verdicts)
        tried = sum(1 for f in items if f["id"] in trials or f["id"] in mine)
        has_map = "ano" if key in maps else "**chybí**"
        lines.append(f"| `{key}` – {title} | {has_map} | {len(items)} | {done} | {len(items) - done} | {tried} |")
    lines.append("")

    for key, title in AREAS:
        items = by_area.get(key, [])
        lines += [f"## {key} – {title}", ""]
        if not items:
            lines += ["Žádné nálezy (mapa oblasti není hotová nebo čtenář nic nenašel).", ""]
            continue
        lines += ["| Id | Záv. | Co čtenář tvrdí | Ověření čtením | Pokus |", "|---|---|---|---|---|"]
        for finding in items:
            fid = finding["id"]
            verdict = verdicts.get(fid)
            trial = trials.get(fid)
            own = mine.get(fid)
            claim = finding.get("skutecnost") or finding.get("popis") or finding.get("tvrzeni") or ""
            v_text = "čeká"
            if verdict:
                v_text = f"**{verdict['vysledek']}** – {cell(verdict.get('opravene_zneni') or verdict.get('zduvodneni'), 360)}"
            t_parts = []
            if trial:
                t_parts.append(f"**{trial['vysledek']}** – {cell(trial.get('dopad') or trial.get('vystup'), 300)}")
            if own:
                t_parts.append(f"vlastní: **{cell(own.get('vysledek'))}** – {cell(own.get('vystup'), 240)}")
            lines.append(
                f"| `{fid}` | {cell(finding.get('zavaznost'))} | {cell(claim, 380)} | {v_text} | {' <br> '.join(t_parts)} |"
            )
        lines.append("")

    lines += ["## Vlastní pokusy hlavního modelu", "", "| Klíč | Výsledek | Co vyšlo |", "|---|---|---|"]
    for key, record in mine.items():
        lines.append(f"| `{key}` | {cell(record.get('vysledek'))} | {cell(record.get('vystup'), 900)} |")
    lines.append("")

    os.makedirs(DST, exist_ok=True)
    with open(os.path.join(DST, "nalezy.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    print(f"nálezů {len(findings)} | ověření {dict(count_v)} | pokusy {dict(count_t)} | vlastní {len(mine)} | map {len(maps)}")


if __name__ == "__main__":
    main()
