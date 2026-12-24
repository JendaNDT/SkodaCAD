# Studie projektu ŠkodaCAD (16. 12. 2026) – předávka

Autor zadal „Nastuduj si projekt“. Vznikla studie celého projektu: 12 čtenářů po oblastech,
nezávislé ověření každého nálezu čtením kódu a pokusy spuštěním. **Studie není dokončená** –
práce byla na pokyn autora uložena, pokračovat má jiný model. Tento soubor říká, co je hotové,
co je ověřené čísly, co zbývá a jak navázat.

**Kód projektu se nezměnil.** Studie nic neopravovala; všechny nálezy jsou jen popsané.
Výchozí stav: `main` = `06de9f5` (P6.19, PR #144). Tato složka je jediná změna ve větvi
`claude/relaxed-rubin-4oyrlm`.

## Co je ve složce

| Soubor / složka | Obsah |
|---|---|
| `nalezy.md` | přehled všech 154 nálezů po oblastech s výsledkem ověření a pokusu (generovaný) |
| `data/nalezy.json` | plná znění nálezů čtenářů (tvrzení, zdroj, skutečnost, důkaz, závažnost) |
| `data/verdikty.json` | výsledek nezávislého ověření čtením (potvrzeno / castecne / vyvraceno + důkaz) |
| `data/pokusy.json` | pokusy agentů spuštěním (co spustili, výstup, dopad, skript) |
| `data/moje-pokusy.json` | pokusy hlavního modelu (úplná sada testů, závit, Alt+kolečko, self-test …) |
| `data/mapy.json`, `mapy/*.txt` | mapy 11 oblastí: co který soubor dělá, na čem závisí, co je otevřené |
| `pokusy-agentu/` | skripty (`.py`) a výstupy (`.out`) pokusů agentů; obrázky a velké soubory vynechány |
| `pokusy-moje/` | skripty a výstupy pokusů hlavního modelu |
| `behy/` | výpis úplné sady testů, dva běhy self-testu, snímek okna |
| `nastroje/` | skripty studie (sběr map a verdiktů, dávky, zadání čtenářů, ověřovatelů a experimentátorů) |

Skripty v `nastroje/` a `pokusy-*` mají zapsané cesty do dočasné složky původního sezení
(`/tmp/claude-0/s/881969570313/scratchpad`) a k deníkům jeho běhů. V novém sezení ty cesty
neexistují – skripty slouží jako doklad a vzor, před spuštěním je třeba cesty upravit.

## Co bylo ověřeno spuštěním (čísla)

| Kontrola | Výsledek |
|---|---|
| `ruff check src tests` | bez nálezů |
| úplná sada `pytest -q` v cloudu | 3302 sebráno, **3300 prošlo, 2 přeskočeny** (jen macOS), 0 chyb, 32:30 min |
| `skodacad build examples/priruba.json --set D=200` | 6 prvků v pořádku, 491 475 mm³ (ruční výpočet 491 474,9), 3,858 kg |
| `skodacad build examples/krabicka_pro_tisk.json` | 5 prvků, 2 tělesa, 32 281 mm³ |
| snímek okna pod Xvfb | v pořádku (`behy/okno.png`) |
| self-test okna a 3D, běh 1 | **CHYBA** – jediný bod „Náhled parametrů sestavy“ (viz níže) |
| self-test okna a 3D, běh 2 | OK, 130 bodů, 162 s |
| GitHub pro `06de9f5` | Windows aplikace, macOS aplikace i P8.5 rozpočty úspěšné; obě vydání míří na `06de9f5` |

## Stav studie

| Část | Stav |
|---|---|
| Mapy oblastí | 11 z 12 hotových; **chybí `ndt-ut`** (geometrie, sonda, UT paprsek, pokrytí, návrh poloh, plán dráhy) |
| Nálezy | 154 |
| Ověření čtením | 99 potvrzeno, 21 částečně (platí s upřesněním), **0 vyvráceno**, 34 čeká |
| Čeká na ověření | `prohlizec-selftest` (12), `panely` (11), druhá půlka `dokumentace` (11: R12–R16 a K1–K6 podle `nalezy.md`) |
| Pokusy agentů | 31 reprodukováno, žádný nereprodukován; bez pokusů zůstaly `sestavy`, `panely`, `dokumentace`, `prohlizec-selftest`, část `testy-ci` |
| Kontrola úplnosti | neprovedena; čtenáři přečetli celé asi 68 % řádků `src`, největší mezera jsou těla scénářů self-testu v `gui/app.py` (asi 2 400 řádků) a malé moduly |
| Závěrečná zpráva autorovi | nenapsána |

Poslední ověřovatelé a experimentátoři skončili na limitu modelu, ne chybou zadání.

## Nejdůležitější potvrzené nálezy

Řazeno podle dopadu na autora. U každého je id – podrobnosti a důkazy jsou v `nalezy.md` a `data/`.

### Chyby chování (reprodukované spuštěním)

1. **Zpráva auditu obsahuje slovo „vyhovuje“** (`ndt-metody-K1`, `skica-vykres-K1`). Mapa tloušťky
   se splněnou mezí vloží do HTML auditu větu „Celý díl má stěnu aspoň 5.00 mm – vyhovuje.“
   Závazné pravidlo to zakazuje. Horší varianta: věta vyjde, i když 14 % povrchu nešlo změřit
   a právě tam je stěna pod mezí (1,14 / 2,37 / 3,75 mm při mezi 5 mm).
2. **Ověření návrhu UT polovičním krokem nikdy neproběhne** (`ndt-metody-R6-doplnek`).
   `PlanOptions.for_plan(plan, row_step_mm=…)` skončí chybou (stejný parametr dvakrát, `ndt/plan.py:417–421`
   a `ndt/design.py:1046`). Výsledek je vždy „Pořadí se nepodařilo ověřit polovičním krokem“. Testy to
   nezachytí, u UT mají ověření vypnuté.
3. **Alt + kolečko nefunguje** (`prohlizec-alt-kolecko`). README a návrh etapy 05 slibují natáčení
   sondy Alt + kolečkem. Qt při drženém Alt hlásí kolečko jako vodorovné, `viewer._wheel` čte jen svislé –
   nestane se nic, ani přiblížení. Ověřeno skutečnými událostmi na Linuxu; na Windows nezkoušeno
   (uživatelé Qt hlásí totéž i tam).
4. **Výrazy s chybným počtem argumentů shodí přepočet syrovou chybou** (`jadro-K2`, `sestavy-K2`).
   `round(3.14, 2)`, `sqrt()`, `min()`, `max(1)` → anglický `TypeError`, v okně „Neočekávaná chyba“.
5. **Jeden poškozený prvek v souboru shodí celý přepočet** (`jadro-K1`), např. `"positions": 5`.
6. **Řez zůstane zapnutý po otevření jiného dílu** (`skica-vykres-K6`). Nový díl je hned rozříznutý;
   ve 29 z 30 otevření dostal dokonce řez předchozího dílu (jiný objem).
7. **Průměr díry přes okraj dílu** (`skica-vykres-K2`): měření mlčí, uložení měření skončí
   „Neočekávanou chybou“, kóta na výkrese ukáže anglický text výjimky.
8. **Náhled a export výkresu zmrazí okno** (`skica-vykres-K3`): 6 až 28 s bez možnosti zastavit
   u dílu s průniky válců. Počítá se v hlavním vlákně.
9. **Drobná úprava výkresu nebo měření přepočítá celý díl** (`skica-vykres-K4`), ač se geometrie nezměnila.
10. **Vymodelovaný závit zpomaluje dlouhé sezení** (`prvky-zavit-drazka`). Uložený tvar drážky roste
    s každým přepočtem (1,77 → 10,24 MB za 25 přepočtů) a přepočet se zpomalí asi o 20 % (25. kolo o 39 %).
    Objem dílu zůstává správný.
11. **Zrušené zavírání hlavního okna zavře okna sestav** (`okno-K5`), uložené bez dotazu.
12. **Tmavý vzhled: neplatná hodnota není čitelná** (`okno-K1`), kontrast 1,02 : 1.
13. **Připnuté oblíbené příkazy rozbijí paletu v malém okně** (`okno-K2`): vodorovný posuvník,
    nabídka „»“ mimo dohled. Skript responzivity oblíbené nepřipíná, takže to nevidí.
14. **Skicář v malém okně s levou kartou** (`okno-K3`): tlačítka Zrušit a Hotovo stlačená do nečitelna.
    Skript responzivity levou kartu pod 1180 px vždy skryje.
15. **Self-test má pevné čekání 150 ms** (`selftest-nahled-parametru`, `gui/app.py:4583`). Na zatíženém
    stroji selže (3 ze 3), s trpělivým čekáním projde (3 ze 3). Stejný vzor je na `app.py:3216`.
16. **`python -m skodacad.cli ai …` spadne** (`jadro-K6`); příkaz `skodacad ai` funguje.
17. **Díra s průměrem 0 tiše použije tabulkovou hodnotu** (`prvky-K3`).
18. **Výpočet pokrytí UT na pozadí nebere sondu z „Ukázat variantu“** (`session-K1`) a **Zastavit po Zpět
    zamíchá historii** (`session-K2`); obojí reprodukováno, podrobnosti v `data/pokusy.json`.

### Chyby potvrzené jen čtením kódu (pokus nedoběhl)

- `sestavy-K1` – Zpět po „Uložit jako“ jinam vrátí staré relativní cesty k dílům.
- `sestavy-K3` – nevyhodnotitelný výraz polohy se přijme (u parametrů a vazeb se odmítá).
- `sestavy-K5` – kontrola sestavy může převzít výsledek spočítaný nad jiným souborem dílu.
- AI asistent: `replace_model` tiše zahodí měření, mapu, materiál a popis; `set_parameters` se
  provede napůl a nástroj hlásí „nic se nezměnilo“ (oblast `jadro`).

### Zastaralá dokumentace (potvrzeno)

- `CLAUDE.md` tabulka Plán: nadpis „Stav k 5. 11.“, P7.78–P7.82 a P6.19 jako „v PR“, ač jsou PR #139,
  #142 a #144 sloučené. Roadmapa končí u P7.47.
- `CLAUDE.md`: instalace `.[dev]` má být `.[dev,gui]`; `Wizard.update` (správně `set_states`);
  klíč `sidebar_tab` (správně `left_tab`); v tabulce architektury chybí 29 modulů a příkaz `navrh`.
- `README.md`: popis okna z doby před P7.48 (žádné plovoucí karty, paleta ani pilulka); věta
  „zapisuje verzi 21“ (skutečně 24–38) – **ta věta jde do pokynu AI asistenta**; díly „24–28“
  (skutečně i 32–38); seznam funkcí výrazů neúplný; formát `drawing` není popsaný.
- `macos.yml:179` píše „Zatím neověřeno na skutečném Macu“, ač protokoly ověření existují.

### Rizika vydávání (potvrzeno čtením a přes GitHub)

- Větev `main` není chráněná – sloučit jde i bez úspěšných kontrol, hlídá to jen postup.
- Vydání se nejdřív smaže a pak vytvoří; mezi tím odkaz ke stažení nefunguje.
- Změna jen v dokumentaci nespustí kontroly ani vydání.
- `pytest` a `ruff` nemají zamčenou verzi.
- Self-test běží v CI jen nad zabalenou aplikací; `pytest` volá 9 z 64 funkcí self-testu.

## Co zůstává otevřené v projektu (nejsou to chyby)

Přijetí autorem P2, P3, P4.5 a P7.4; přeskočené zkoušky (P5 Windows a Excel, P6.4, výkon na
hostovaném Macu, přejímka na úloze NDT); odborná validace NDT-17 nezahájena; ruční výpočty
referenčních dílů NDT jsou označené „NEOVĚŘENO“ (čekají na kolegu technika).

## Jak navázat

1. Přečíst `nalezy.md` (přehled) a tento soubor. Mapy oblastí v `mapy/` ušetří nové čtení kódu.
2. Dokončit studii: mapa a nálezy `ndt-ut`; ověření 34 čekajících nálezů; pokusy u oblastí bez pokusu.
   Vzor zadání je v `nastroje/ctenari.js`, `overeni.js`, `pokusy.js`; dávky v `nastroje/davky/`.
3. Nebo rovnou opravovat: každý nález výše je samostatná malá oprava s testem. Opravy jádra
   (`features.py`, `session.py`, `ndt/…`) vyžadují podle pravidla 6 úplnou sadu testů.
4. Nespuštěné: `pokusy-moje/zavit_starnuti.py` (150 přepočtů závitu se sledováním paměti procesu).

Pozor na dvě věci: nálezy „čeká“ nejsou ověřené – před opravou je nejdřív potvrď; a u nálezů
potvrzených jen čtením si chování nejdřív vyvolej malým pokusem.
