"""Doplněk studie (24. 12. 2026): mapa ndt-ut, ruční verdikty 34 zbylých nálezů a nové pokusy.

Zapíše mapy-doplnek.json, verdikty-doplnek.json a pokusy-doplnek.json; do přehledu je sloučí uloz.py
(verdikty.py a sber.py své soubory při každém spuštění přepisují z deníků, proto zvláštní soubory).
"""
import json
import os

OUT = os.path.dirname(os.path.abspath(__file__))

UT = {
    "oblast": "NDT: geometrie, sonda, UT paprsek, pokrytí, návrh poloh, plán dráhy",
    "shrnuti": (
        "Dvanáct modulů v src/skodacad/ndt (asi 5 800 řádků) počítá čistou geometrii nad přesným tělesem: kudy vede "
        "paprsek, kam jde přiložit sonda, co paprsek z platných poloh zasáhne, odkud je nejlepší zkoušet a jak má sonda "
        "jet. Výsledky jsou jen pohled; do modelu jde studie (oblast, sonda, materiál), zakázané zóny a plán dráhy. "
        "Při čtení se našly dvě chyby plánu dráhy (opraveno ve f7d7244) a jeden předpoklad, který mohl pokrytí nadhodnotit "
        "(rozevření svazku nevidělo stín za dírou) – opraveno 24. 12. 2026 po rozhodnutí autora."),
    "jak_to_funguje": [
        "Studie (study.py): záznam v sekci ndt modelu. Otisk dílu part_fingerprint (181-190) je z receptu (parametry, prvky bez názvů, materiál), ne z tvaru. evaluate (243-297) dá stav: neplatná vazba > zastaralá > neúplná > platná; otisk smí změnit jen založení a potvrzení studie. Ověření nese otisk dílu a u objemu i otisk cíle (300-317).",
        "Geometrické jádro (geometry.py): cast (232) najde průsečíky, každý úsek mezi nimi ověří bodem uprostřed (uvnitř / vně / na povrchu) a hraniční případy (po povrchu, přes hranu, tečně) označí jako nejisté s českým důvodem. collision a overlap jdou přes _common (163) s SetNonDestructive, aby se výpočet opakováním nezpomaloval.",
        "Sonda (devices.py): place (279-366) přiloží sondu do tečné roviny, 45 (úhlová) nebo 25 (přímá) paprsky změří mezeru a přesah, přesný průnik najde kolizi a vůle se měří jen nad rovinou přiložení. Pořadí stavů: kolize > přesah > mezera > těsno > nejisté > přiloženo. aim (405) je levné zamíření bez kontrol a nikdy nenahrazuje place.",
        "Paprsek (ut.py): trace_beam (256-377) vede střední paprsek jako lomenou čáru se zrcadlovými odrazy (0–10); nejistý dopad další odraz zastaví. Lom (refract, 82) jen s výslovně zadanými rychlostmi.",
        "Pokrytí ploch a bodů (coverage.py): polohy sondy po mřížce plochy nebo po čáře, v každé platné poloze se trasuje paprsek a hledají se vzorky blízko osy. Tolerance je jen poloměr hledání: na rovině _resolve_axis_hit (220-287) dopočítá přesnou mezipolohu, sondu v ní znovu přiloží a paprsek znovu trasuje. Na zakřivené ploše je takový zásah nejvýš nejistý. První rameno na ploše přiložení se nepočítá (_on_contact, 421).",
        "Pokrytí objemu (volume_coverage.py): cíl se rozřeže na buňky přesným průnikem, každý kus zastupuje jeden vnitřní bod a jeho objem v mm³; součet vah se kontroluje bez přenormování (_check_volume, 198). Výchozí krok = šestina menšího rozměru průřezu (54).",
        "Citlivost na krok: check_convergence (547) a check_volume_convergence (373) porovnají krok a dvojnásobek; hrubý běh hledá aspoň tak hustě jako jemný. Je to zkouška, ne důkaz přesnosti.",
        "Návrh poloh (access.py): varianta = rovinná plocha × směr × úhel × odrazy. 1. a 2. kolo vyřadí varianty, kde paprsek k cíli nemíří nebo se sonda nevejde, 3. kolo spočítá pokrytí stávajícím výpočtem (nejvýš 40 variant). rank (462) řadí podle pokrytí, v rozdílu do 1 p. b. podle počtu platných poloh; finish (479) složí kombinaci nejvýš tří a union (361) sjednotí mapy vzorek po vzorku.",
        "Plán dráhy (plan.py): Planner.build (1015) sestaví úseky cik-cak jen tam, kde se sonda vejde a paprsek míří k cíli, a opraví je po 1 mm; check (1212) ověří každou polohu, nájezd a přesuny; coverage (1380) počítá pokrytí z poloh plánu a pásů jeho úseků (PlanRegion). Souřadnice jsou zaokrouhlené na 1 nm, aby uložený plán dal totéž.",
        "Pohled × uložené: mapa pokrytí, návrh poloh, přiložení a přehrávání jsou jen pohled v ModelSession (platí pro daný díl, sondu a cíl). Ukládá se sonda (v14, úhel a odrazy v15), cílový objem (v16), materiál a původ hodnot (v17), plán a zóny (v18). Použít variantu a uložení plánu = jeden krok Zpět.",
        "Vymezení UT: povinné upozornění je konstanta UT_DISCLAIMER v ndt/__init__.py; na začátku souhrnu i CSV ho mají coverage.py:120 a 149, volume_coverage.py:105 a 129, access.py:282 a 334, plan.py (summary), dále cli.py:487 a 1083, audit a návrh; v okně ndt_panel.py:296. test_ndt_scope.py porovnává text s citací v dokumentu a hledá 12 zakázaných označení v src a README.",
    ],
    "klicove_soubory": [
        {"soubor": f"src/skodacad/ndt/{name}", "uloha": role, "precteno": read} for name, role, read in [
            ("__init__.py", "Povinná upozornění a doporučené názvy.", "cele"),
            ("study.py", "Záznam studie, otisky, stav po přepočtu, založení a znovuukotvení.", "cele"),
            ("geometry.py", "Paprsek, bod uvnitř/vně, plocha, viditelnost, kolize.", "cele"),
            ("devices.py", "Virtuální sonda, přiložení, zamíření, posun po přímce.", "ř. 150–500 celé, zbytek zčásti"),
            ("ut.py", "Snellův zákon a dráha paprsku s odrazy.", "ř. 60–401"),
            ("coverage.py", "Pokrytí ploch a bodů, tolerance, citlivost.", "cele"),
            ("volume_coverage.py", "Pokrytí objemu po buňkách v mm³.", "cele"),
            ("welds.py", "Cílové objemy a svary, kontrola v materiálu.", "zčásti (resolve_target)"),
            ("library.py", "Obecné sondy, materiály, Moje sondy, přepočet úhlu.", "cele"),
            ("access.py", "Návrh poloh, pořadí, kombinace, sjednocení map.", "cele"),
            ("plan.py", "Plán dráhy, ověření, pokrytí, zóny.", "cele"),
            ("volume_drawing.py", "Obarvený povrch cíle podle buněk.", "jen seznam funkcí"),
        ]],
    "vstupni_body": [
        "ModelSession: add_ndt_study, confirm_ndt_study, verify_ndt_study (session.py:1816, 1860, 1984)",
        "ModelSession: place_ndt_probe, move_ndt_probe, shift_ndt_probe (2094, 2122, 2143)",
        "ModelSession: compute_ndt_coverage / start_ndt_coverage (2322, 2410)",
        "ModelSession: compute_ndt_access / show_ndt_access_variant / apply_ndt_access_variant (3859, 3958, 3975)",
        "ModelSession: compute_ndt_plan / check_ndt_plan / remove_ndt_useless_segments (4253, 4270, 4478)",
        "Příkazy: skodacad paprsek, sonda, pokryti, polohy, draha",
    ],
    "invarianty_a_pasti": [
        "Procento pokrytí platí pro zvolený krok, toleranci a rozevření; samo o sobě nic neříká o nálezu vady.",
        "Dva průchody plánu na téže ploše mají polohy na stejných místech – zásah nelze přiřadit jen podle blízkosti (proto oprava K1).",
        "Řádky cik-cak mají opačný směr jízdy; cokoli „napříč“ se musí srovnat na společnou stranu (proto oprava K2).",
        "Mapy jdou sjednotit jen se stejnou mřížkou cíle; váhy se nepřenormovávají.",
        "Paměť přiložení (reuse_placements) smí žít jen po dobu jedné analýzy.",
    ],
    "rozpory": [
        {"tvrzeni": "Průnik v NDT jen přes geometry._common (SetNonDestructive).",
         "zdroj_tvrzeni": "CLAUDE.md, Známé pasti (NDT geometrické jádro)",
         "skutecnost": "Cílový objem se s dílem protíná běžným operátorem build123d `requested & part`, ne přes _common. Volá se při každém přepočtu dílu se svarem i v každé analýze.",
         "dukaz": "src/skodacad/ndt/welds.py:261; volá ho study.evaluate (243), access.target_box (431), volume_coverage._sample_volume (220)",
         "zavaznost": "nizka"},
        {"tvrzeni": "ALGORITHM = „ndt-geometrie 1“ – verze algoritmu (do protokolu).",
         "zdroj_tvrzeni": "src/skodacad/ndt/geometry.py:22; docs/ndt/04-zavazne-vymezeni-ut.md, Výsledky a jejich význam („Uvádět použitou verzi geometrie“)",
         "skutecnost": "Verzi jádra vypisuje jen skodacad paprsek a zpráva auditu. Souhrn ani CSV pokrytí, návrhu poloh a plánu ji nenesou (mají otisk dílu a verze ostatních algoritmů).",
         "dukaz": "src/skodacad/ndt/audit.py:135, 156; src/skodacad/cli.py:403; coverage.py – slovník assumptions v _evaluate_samples; vlastní CSV z příkazu pokryti",
         "zavaznost": "nizka"},
    ],
    "rizika": [
        {"popis": "OPRAVENO v f7d7244. Úseky bez přínosu: první zásah se přiřazoval nejbližší poloze celého plánu, ne průchodu, který vzorek pokryl. U dvou úhlů z téže plochy se zásahy druhého průchodu připsaly prvnímu; příkaz „Smazat úseky bez přínosu“ pak smazal potřebné úseky, ač sliboval, že se pokrytí nezmenší.",
         "dukaz": "původní plan.py:1479-1495 (_first_positions); session.py:4478-4494 (remove_ndt_useless_segments); pokusy-moje/ut_dva_uhly.out",
         "zavaznost": "vysoka"},
        {"popis": "OPRAVENO v f7d7244. Odolnost plánu (posun řádků o ± půl rozteče) posouvala řádky podle směru jízdy. Cik-cak řádky jedou střídavě, takže se dvojice řádků srazily na jedno místo a vedle vznikla mezera; číslo vycházelo příliš nízko. Žádný test odolnost nepočítal.",
         "dukaz": "původní plan.py:1314-1333 (_region); docs/ndt/18-navrh-etapa-10.md:164; pokusy-moje/ut_odolnost.out",
         "zavaznost": "stredni"},
        {"popis": "OPRAVENO 24. 12. 2026 (rozhodnutí autora, ndt-ut-pokryti 3). Rozevření svazku větší než 0° nevidělo stín: vzorek uvnitř kužele se označil „geometricky pokryto“, i když přímka od sondy k němu prochází dírou. Ověřoval se jen střední paprsek. Výchozí rozevření je 0°, takže se to týkalo jen výslovně zadaného rozevření.",
         "dukaz": "původní coverage.py:496-500 (zásah uvnitř physical_radius se bere bez ověření přímky); docs/ndt/11-navrh-etapa-06.md:85-86; pokusy-moje/ut_kuzel.out",
         "zavaznost": "stredni"},
        {"popis": "Kontrola zakázaných označení hledá 12 přesných slovních spojení jen v src/**/*.py a README.md. Jinou formulaci téhož slibu ani text v ukázkách, poznámkách vydání (workflow) a ostatních dokumentech nezachytí – to hlídá jen postup.",
         "dukaz": "tests/test_ndt_scope.py:62-77",
         "zavaznost": "nizka"},
        {"popis": "Při hrubém kroku pojezdu po čáře chybí proužek těsně vedle stínu díry: osa nejbližší polohy míří do díry a její rameno tam končí, takže místa hlouběji se z ní nehledají, a další poloha je už za tolerancí. Čára po 8 mm dala 40 % místo 56 %, po 4 mm správně. Pokrytí to jen podhodnocuje a zjemnění kroku to spraví; porovnání citlivosti na krok na to upozorní.",
         "dukaz": "coverage.py, _evaluate_samples (projection > leg.length); pokusy-moje/ut_prouzek.out",
         "zavaznost": "nizka"},
        {"popis": "Osa paprsku, která se díry přesně dotkne, se počítá jako jistá („pokryto“), ač pravidlo projektu má tečný dotyk za nejistý. Úsek v materiálu nese jen důvody na svém začátku a konci, ne dotyk cestou. Projeví se jen v jediném místě přesně na tečně (x = ±5 u díry Ø 10).",
         "dukaz": "geometry._segments (důvody jen z entry a exit); ut.trace_beam (leg_reasons = first.reasons); pokusy-moje/ut_prouzek.out (64 % = i x = ±5)",
         "zavaznost": "nizka"},
    ],
    "testy": ("16 souborů, asi 4 100 řádků (test_ndt_scope, study, geometry, devices, ut, coverage, volume_*, welds, library, "
              "access, plan, examples, session). Ověřují ručně spočítané výsledky referenčních dílů, ne jen běh. Úplná sada na "
              "06de9f5 prošla; po opravě f7d7244 znovu test_ndt_plan (17), test_ndt_design a test_ndt_scope (28) a vybrané testy okna a auditu (12). "
              "Mezery nalezené při studii: odolnost plánu a dva úhly z jedné plochy (nově pokryto)."),
    "otevrene_body": [
        "Zakřivené kontaktní plochy se v návrhu poloh nezkoušejí a zásahy z nich jsou nejvýš nejisté (schválené omezení).",
        "Tvarovaná předsádka (08C) odložena; odborná validace NDT-17 nezahájena.",
    ],
    "neprecteno": [
        "devices.py ř. 1–149 a 500–594, ut.py ř. 1–59, welds.py mimo resolve_target, volume_drawing.py – jen seznam funkcí nebo úryvky",
        "Testy oblasti: celé jen test_ndt_scope.py, u ostatních názvy a úryvky",
        "ndt_panel.py a session.py patří do jiných oblastí, zde jen odkazy",
    ],
    "doporuceni": [
        "Doplnit verzi geometrického jádra do CSV pokrytí, návrhu poloh a plánu (R2) – malá úprava.",
    ],
}


def verdict(result, why, proof, fixed=None):
    data = {"vysledek": result, "zduvodneni": why, "dukaz": proof}
    if fixed:
        data["opravene_zneni"] = fixed
    return data


OK, PART = "potvrzeno", "castecne"
V = {
    "ndt-ut-R1": verdict(OK, "V kódu je `effective = requested & part`. Pokus: zpomalení se opakováním neprojevilo, jde tedy jen o odchylku od pravidla.", "welds.py:261; ut_prunik.out"),
    "ndt-ut-R2": verdict(OK, "Slovník předpokladů ve skutečném CSV z příkazu pokryti obsahuje otisk dílu a verze ndt-ut-paprsek a ndt-ut-pokryti, verzi jádra ne.", "coverage.py (assumptions v _evaluate_samples); audit.py:135"),
    "ndt-ut-K1": verdict(OK, "Reprodukováno a opraveno (f7d7244), nový test na starém kódu selže.", "tests/test_ndt_plan.py::test_two_angles_from_one_face_keep_segments_that_cover_alone"),
    "ndt-ut-K2": verdict(OK, "Reprodukováno a opraveno (f7d7244), nový test na starém kódu selže.", "tests/test_ndt_plan.py::test_robustness_moves_all_rows_the_same_way"),
    "ndt-ut-K3": verdict(OK, "Reprodukováno a po rozhodnutí autora opraveno, nové testy na starém kódu selžou.", "tests/test_ndt_coverage.py::test_spread_beam_does_not_reach_behind_a_hole a další"),
    "ndt-ut-K5": verdict(OK, "Reprodukováno pokusem, neopraveno.", "ut_prouzek.out"),
    "ndt-ut-K6": verdict(OK, "Reprodukováno pokusem, neopraveno.", "ut_prouzek.out"),
    "ndt-ut-K4": verdict(OK, "Test prochází jen src/**/*.py a README.md a hledá přesná spojení. V ukázkách, balení, workflow a docs/ndt/README.md se dnes žádné ze čtyř UT označení nenašlo.", "tests/test_ndt_scope.py:62-77; grep 24. 12. 2026"),

    "prohlizec-selftest-R1": verdict(OK, "Všechny tři PR jsou sloučené v historii main.", "git log: 68df322, 69c9b5f, 06de9f5"),
    "prohlizec-selftest-R2": verdict(OK, "Na Macu se zakládá Aspect_NeutralWindow; _as_capsule se volá jen ve Windows.", "gui/viewer.py:1833-1841"),
    "prohlizec-selftest-R3": verdict(OK, "Extra dev = pytest a ruff, PySide6 je v extra gui.", "pyproject.toml"),
    "prohlizec-selftest-R4": verdict(OK, "Poznámka vydání stále říká, že verze není ověřená na skutečném Macu.", ".github/workflows/macos.yml:179"),
    "prohlizec-selftest-R5": verdict(OK, "16 importů OCP/build123d v app.py (vše self-test) a jeden v drawing_preview.py.", "gui/app.py; gui/drawing_preview.py:4"),
    "prohlizec-selftest-R6": verdict(OK, "Čtyři scénáře čtou viewer._view.Proj() bez kontroly ready. Jen čtení, bez 3D nespuštěno.", "gui/app.py:4213, 4323, 4436, 4552"),
    "prohlizec-selftest-K1": verdict(OK, "faulthandler se zapíná jen v self-testu, balíček je bez konzole.", "gui/app.py:153, 157; packaging/skodacad.spec (console=False)"),
    "prohlizec-selftest-K2": verdict(OK, "308 přístupů a 64 funkcí souhlasí; v testech se skutečně volá 9 z nich.", "gui/app.py; tests/"),
    "prohlizec-selftest-K3": verdict(OK, "Výjimka v 3D části přeskočí 34 pozdějších scénářů; zpráva pak nese jediný řádek ✗.", "gui/app.py:2269; packaging/skodacad-gui.py"),
    "prohlizec-selftest-K4": verdict(OK, "Výsledek dump se jen vypíše, neznámá varianta probe_drawing se nakreslí jako výchozí.", "gui/app.py (kreslení značek)"),
    "prohlizec-selftest-K5": verdict(PART, "Pokus se skutečným časovačem: otevřený je vždy nejvýš jeden dialog, protože časovač se během vlastní obsluhy znovu nespustí.", "panely2.out", "Dialogy se nevrší. Trvalá chyba v _poll se ale může po každém zavření hlásit znovu."),
    "prohlizec-selftest-K6": verdict(OK, "Filtry cest README ani docs/ndt neobsahují, balíček je přitom přibaluje.", ".github/workflows/windows.yml, macos.yml; packaging/skodacad.spec"),

    "panely-R1": verdict(OK, "Třída Wizard má set_states, vlastní update nemá.", "gui/ndt_wizard.py; CLAUDE.md:856 a 871"),
    "panely-R2": verdict(OK, "PR jsou sloučené, text CLAUDE.md je „v PR“.", "git log main; CLAUDE.md, tabulka Plán"),
    "panely-R3": verdict(OK, "Vypsáno: PT 1234,567 → „1234,57“, 0,1234567 → „0,123457“; RT ponechá 1234,567.", "panely.out"),
    "panely-R4": verdict(OK, "Pole sondy jsou QDoubleSpinBox se 2 (frekvence a měnič 1) desetinnými místy.", "gui/probe_dialog.py"),
    "panely-R5": verdict(OK, "Kromě viewer.py importuje OCP/build123d app.py (self-test) a drawing_preview.py.", "gui/app.py; gui/drawing_preview.py:4"),
    "panely-K1": verdict(OK, "preview() počítá variantu synchronně při změně výběru řádku. Čtením, doba neměřena.", "gui/design_panel.py:322, 496-497, 598-610"),
    "panely-K2": verdict(OK, "Reprodukováno v dialogu Sonda; editor cíle stejnou cestou jen čtením.", "panely.out"),
    "panely-K3": verdict(OK, "Reprodukováno: jádro rozsah 40:105:20 přijme (40, 60, 80, 100), dialog ho odmítne.", "panely.out"),
    "panely-K4": verdict(OK, "Reprodukováno s náhradním vláknem: AttributeError 'NoneType' … 'wait'.", "panely2.out; gui/assistant_panel.py (shutdown)"),
    "panely-K5": verdict(OK, "Reprodukováno: Enter v poli jen pro čtení u ukázky promenne_zaobleni.json uloží prvek a přidá krok Zpět.", "panely.out"),
    "panely-K6": verdict(PART, "start_plan opravdu vyhodí chybu mimo _apply, ale akce je dostupná jen s platným odhadem.", "panely2.out; gui/ndt_panel.py:2216", "Běžným klikem se k chybě uživatel nedostane; jde o chybějící pojistku."),

    "dokumentace-R12": verdict(OK, "P6.16 oba kandidáty uzavírá jako meze, formát je dnes 38.", "docs/p6-16-…; document.py"),
    "dokumentace-R13": verdict(OK, "967 řádků / 41 308 B proti 1029 / 43 099 B, 122 odlišných řádků.", "docs/VYZKUM_3D_CAD.md; docs/zprava-hluboky-vyzkum.md"),
    "dokumentace-R14": verdict(OK, "Protokol P0 a pozdější ověření na M4 existují, bod je dál nezaškrtnutý.", "docs/p0-rucni-overeni-macos-2026-10-20.md; CLAUDE.md, Plán"),
    "dokumentace-R15": verdict(OK, "119 modulů, 29 chybí v tabulce; workflow je 11, tabulka jmenuje dva.", "src/skodacad; .github/workflows"),
    "dokumentace-R16": verdict(OK, "Podbody hotové a sloučené, nadřazené body nezaškrtnuté.", "CLAUDE.md, Plán"),
    "dokumentace-K1": verdict(OK, "GitHub vrací protected: false a žádné rulesets.", "gh api repos/…/branches/main, /rulesets"),
    "dokumentace-K2": verdict(OK, "Filtry cest dokumentaci vynechávají.", ".github/workflows/windows.yml, macos.yml"),
    "dokumentace-K3": verdict(OK, "Do pokynu AI jde celý oddíl README, test hlídá jen dva nadpisy.", "assistant.py; tests/test_assistant.py"),
    "dokumentace-K4": verdict(OK, "Stav žije na třech místech a zapisuje se před sloučením (CLAUDE.md má 218 550 B).", "CLAUDE.md; docs/roadmapa-vyvoje.md; README.md"),
    "dokumentace-K5": verdict(OK, "Vydání se smaže a teprve pak založí; starší vydání k návratu není (jen dvě značky).", ".github/workflows/windows.yml, macos.yml"),
    "dokumentace-K6": verdict(OK, "Reprodukováno: uložení nastavení AI nad poškozeným souborem ztratí ostatní položky.", "panely.out"),
}


def trial(result, ran, output, impact, script):
    return {"vysledek": result, "co_jsem_spustil": ran, "vystup": output, "dopad": impact, "skript": script}


R, N = "reprodukovano", "nereprodukovano"
P = {
    "ndt-ut-R1": trial(N, "120× vyhodnocení cílového objemu V svaru, mezi tím přiložení sondy", "cíl stále 44–48 ms, přiložení 19–27 ms, objem beze změny", "Zpomalení se neprojevilo – jen odchylka od pravidla v CLAUDE.md.", "ut_prunik.py"),
    "ndt-ut-K1": trial(R, "Deska 110 × 40 × 20, průchody 45° a 70° z horní plochy, 3 body dna a 3 body čela; pak smazání úseků „bez přínosu“", "Před opravou: průchod 70° označen celý jako bez přínosu, po smazání pokrytí 100 → 50 %. Po opravě: žádný úsek bez přínosu, 100 %.", "Uživatel mohl podle rady programu smazat půlku účinného plánu. Opraveno v f7d7244.", "ut_plan.py dva_uhly"),
    "ndt-ut-K2": trial(R, "Deska 80 × 60 × 20, přímá sonda, rozteč 10; odolnost proti nezávisle posunutému plánu", "Před opravou program hlásil 36,91 %, skutečně posunutý plán 65,62 %. Po opravě obojí 65,62 %.", "Odolnost vypadala o polovinu horší, než je. Opraveno v f7d7244.", "ut_plan.py odolnost"),
    "ndt-ut-K3": trial(R, "Kvádr s vodorovnou dírou Ø 10, přímá sonda vedle osy díry, rozevření 15°, tři body u dna", "Před opravou: dva body za dírou „pokryto“, ač přímka od sondy k nim vede dírou (materiál 33,36 z 39,81 mm); na dně 161 z 1 560 míst jinak než ruční výpočet. Po opravě 0 neshod, po odrazu 0 z 989.", "Pokrytí se zadaným rozevřením mohlo vyjít vyšší. Opraveno 24. 12. 2026.", "ut_plan.py kuzel, ut_stin.py, ut_stin_odraz.py"),
    "ndt-ut-K5": trial(R, "Kvádr s dírou Ø 10, čára po 8, 4 a 2 mm, 25 míst u dna", "40 % / 56 % / 64 % (správně 56 %, x = ±5 je tečna)", "Podhodnocení při hrubém kroku.", "ut_prouzek.py"),
    "ndt-ut-K6": trial(R, "Tentýž pokus, poloha sondy přesně nad tečnou k díře", "místa x = ±5 „pokryto“", "Jediné místo přesně na hranici stínu.", "ut_prouzek.py"),
    "prohlizec-selftest-K5": trial(N, "Skutečný časovač s trvalou chybou, 0,8 s", "otevřený nejvýš 1 dialog", "Vršení dialogů se nepotvrdilo.", "panely2.py"),
    "panely-R3": trial(R, "Předvyplnění polí dialogů PT a RT", "1234.567 → „1234,57“; 0.1234567 → „0,123457“; RT přesně", "OK beze změny může číslo zaokrouhlit.", "panely.py"),
    "panely-K2": trial(R, "Ověřená studie desky, dialog Sonda, OK beze změny", "verified → nic, +1 krok Zpět, model „neuložený“", "Ověření kolegou zmizí, aniž se něco změnilo.", "panely.py"),
    "panely-K3": trial(R, "Rozsah parametru 40:105:20 v jádru a v dialogu", "jádro 40, 60, 80, 100; dialog chyba", "Zadání z příkazové řádky nejde v okně upravit.", "panely.py"),
    "panely-K4": trial(R, "Zavření okna s náhradním vláknem AI, které skončí během shutdown", "AttributeError: 'NoneType' object has no attribute 'wait'", "Vzácná chyba při zavírání okna během práce AI.", "panely2.py"),
    "panely-K5": trial(R, "Enter v poli jen pro čtení, ukázka promenne_zaobleni.json", "+1 krok Zpět, záznam prvku změněn (zmizelo reverse: false)", "Prohlížení může model tiše upravit; tvar zůstává.", "panely.py"),
    "panely-K6": trial(R, "start_plan bez přiložené sondy", "DocumentError mimo ochranu _apply", "Běžným klikem nedostupné (tlačítko je vypnuté).", "panely2.py"),
    "dokumentace-K6": trial(R, "Uložení nastavení AI nad poškozeným nastaveni.json", "ostatní položky chybí", "Ztráta nastavení po přerušeném zápisu.", "panely.py"),
    "sestavy-K1": trial(R, "Ukázka krabičky: Uložit jako do jiné složky, potom Zpět", "všech 6 komponent „chybí“, sestava neúplná", "Zpět po uložení jinam rozbije odkazy; Znovu je vrátí.", "sestavy.py"),
    "sestavy-K2": trial(R, "round(5, 1) v poloze komponenty", "syrová chyba TypeError", "Uživatel dostane anglickou chybu.", "sestavy.py"),
    "sestavy-K3": trial(R, "Poloha „neznamy+1“", "přijato, komponenta ve stavu chyba, +1 krok Zpět", "Překlep ve výrazu shodí komponentu místo odmítnutí.", "sestavy.py"),
    "sestavy-K4": trial(R, "Hromadný posun s výrazem „(D) + (E)“; soubor sestavy v kódování cp1250", "ValueError: could not convert string to float: 'E'; UnicodeDecodeError", "Dvě syrové chyby místo české hlášky.", "sestavy.py"),
}

for name, data in (("mapy-doplnek.json", {"ndt-ut": UT}), ("verdikty-doplnek.json", V), ("pokusy-doplnek.json", P)):
    for key, value in (data.items() if name != "mapy-doplnek.json" else ()):
        value["id"] = key
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1)
print(len(V), "verdiktů,", len(P), "pokusů")
