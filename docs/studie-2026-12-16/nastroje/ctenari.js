export const meta = {
  name: 'nastudovani-skodacad-ctenari',
  description: 'Nastudování projektu ŠkodaCAD: čtenáři vybraných oblastí (souběžná část hlavního běhu)',
  phases: [
    { title: 'Průzkum', detail: 'čtenáři vybraných oblastí kódu, testů a dokumentace' },
  ],
}

const SPOLECNE = `Jsi čtenář, který má důkladně nastudovat jednu oblast projektu ŠkodaCAD (repozitář v aktuální složce; pracovní větev je shodná s main, commit 06de9f5). Tvoje mapa poslouží hlavní session jako podklad pro další vývoj, proto musí být přesná a podložená.

PRAVIDLA
- Jen čti. Nic v repozitáři neměň, nevytvářej v něm soubory, necommituj, nic neinstaluj.
- Testy NESPOUŠTĚJ (úplnou sadu pouští hlavní session zvlášť) a nespouštěj dlouhé výpočty. Smíš jen krátké příkazy pro čtení: Read, Grep, Glob, wc, ls, git log / git show a krátký ".venv/bin/python -c" na přečtení konstanty (do zhruba 30 s).
- Čti KÓD, ne jen dokumentaci. Tvrzení z CLAUDE.md a README o své oblasti ber jako hypotézy a ověřuj je v kódu: existuje ten soubor, funkce, konstanta? Sedí hodnota, verze formátu, výchozí nastavení, název?
- Velké soubory čti chytře: nejdřív si vypiš strukturu (grep na "^class ", "^def " a "^    def "), pak přečti důležité části celé. Když uvedený soubor pod tím jménem neexistuje, najdi správný (ls) a zapiš to.
- Do "rozpory" patří jen to, co jsi opravdu viděl: tvrzení dokumentace (CLAUDE.md, README, docs) proti skutečnosti v kódu nebo v gitu, vždy s důkazem soubor:řádek (nebo číslo PR / commit). Žádné domněnky. Patří tam i zastaralé stavové údaje (například "v PR" u věci, která je už sloučená).
- Do "rizika" patří skutečné slabiny, které jsi viděl v kódu (křehké místo, chybějící kontrola, mrtvý kód, TODO, neošetřená chyba, chybějící test důležité věci), s důkazem soubor:řádek. Ne obecné rady a ne věci, které CLAUDE.md už sám popisuje jako známou mez.
- Do "neprecteno" poctivě vypiš, co jsi nečetl nebo jen přelétl.
- Piš česky a věcně. Cesty relativně ke kořeni repozitáře, odkazy do kódu jako soubor:řádek.
- Rozsah: shrnuti do zhruba 150 slov; jak_to_funguje 8 až 12 bodů (jedna až dvě věty, s odkazem do kódu); klicove_soubory nejvýš 18; vstupni_body nejvýš 15; invarianty_a_pasti nejvýš 10 (přednost těm, které jsi sám ověřil v kódu); rizika nejvýš 6; otevrene_body nejvýš 6; doporuceni nejvýš 5.`

const AREAS = [
  {
    key: 'jadro',
    nazev: 'Jádro dílu, formát souboru, příkazová řádka a AI asistent',
    soubory: `src/skodacad/document.py, expressions.py, rebuild.py, features.py (celý), geometry_validation.py, schema.py, properties.py, materials.py, export.py, inspection.py, cli.py, assistant.py, buildinfo.py, __main__.py, __init__.py
README.md – jen oddíl o formátu modelu a tabulka prvků (najdi grepem)
Testy (přehled, co hlídají): tests/test_document.py, test_expressions.py, test_features.py, test_rebuild_errors.py, test_geometry_validation.py, test_geometry_modifications.py, test_feature_transactions.py, test_feature_transaction_interfaces.py, test_schema.py, test_examples_and_cli.py, test_assistant.py, test_pattern.py, test_sweep_loft.py, test_body_counts.py`,
    otazky: `1. Jak vypadá recept dílu (JSON) a jak se z něj staví těleso (rebuild, features, BuildContext)? Jak funguje registrace prvků, ctx.apply, záznam operací pro pole a zrcadlení, historie pro pojistku původu, transakce prvku a společná kontrola geometrie?
2. Jaká je aktuální VERSION v document.py, jak se při ukládání volí nejnižší potřebná verze (které prvky a klíče vynucují kterou verzi 24 až 38) a jak se čtou staré soubory? Sestav tabulku verze a důvod.
3. Vypiš všechny registrované typy prvků (dekorátor feature) a porovnej je se schema.FEATURE_SCHEMAS, VOLUME_FEATURES, REPEATABLE_FEATURES a s tabulkou prvků v README. Chybí někde něco?
4. Které příkazy má příkazová řádka (cli.py) a co dělají? Sedí seznam s tím, co uvádí CLAUDE.md (build, ai, paprsek, sonda, pokryti, polohy, draha, kapilarni, magneticka, radiografie, audit, navrh, sestava)?
5. AI asistent: jaké nástroje nabízí, jaké modely a parametry volá, jak se testuje bez sítě?`,
  },
  {
    key: 'prvky',
    nazev: 'Výběr ploch a hran významem, pokročilé prvky modelování a import STEP',
    soubory: `src/skodacad/selectors.py, picking.py, direct_edit.py, draft.py, rib.py, boss.py, split.py, variable_fillet.py, guided_loft.py, loft_wall.py, loft_inspection.py, holes.py, threads.py, standards.py, step_probe.py, step_task.py, step_source.py
Dokumenty (stručně): docs/p6-16-zaobleni-vice-hran-a-kruhy.md, docs/p6-17-rozriznuti.md, docs/p6-19-rozlozeni-pro-tisk.md
Testy (přehled): tests/test_selectors_outline.py, test_reference_selectors.py, test_reference_mapping.py, test_tnp.py, test_picking.py, test_direct_edit.py, test_draft.py, test_rib.py, test_boss.py, test_split.py, test_variable_fillet.py, test_guided_loft.py, test_loft_wall_mode.py, test_loft_inspection.py, test_holes.py, test_standards.py, test_p33_*.py, test_p34_step_model.py, test_p6_limits.py`,
    otazky: `1. Jak se plochy a hrany hledají významem (find_face, select_edges, edge_selector, face_plane_at, outline_name, map_edges)? Kde hrozí záměna plochy a jak se tomu brání (pojistka původu, kontrola směru normály)?
2. U každého pokročilého prvku (přímá úprava plochy, úkos, žebro, sloupek, rozříznutí s lemem a rozložením pro tisk, proměnné zaoblení, řízený přechod, režim stěny přechodu a jeho přehled): co přesně dělá, jak ověřuje výsledek fyzikou, co odmítá českou chybou a jakou verzi formátu vyžaduje.
3. Tabulky děr a normalizovaných dílů: jak jsou uložené a mají v docstringu uvedené zdroje, jak žádá pravidlo projektu?
4. Import STEP: jak je izolovaný, jaké má limity (velikost, čas, paměť) a co odmítá.
5. Které meze jsou vědomě ponechané (P6.16) a jsou pokryté testem?`,
  },
  {
    key: 'skica-vykres',
    nazev: 'Skica a řešič vazeb, měření, řez, mapa tloušťky a pracovní výkres',
    soubory: `src/skodacad/solver.py, profile_edit.py, projection.py, measure.py, thickness_map.py, section.py, drawing_data.py, drawing_geometry.py, drawing_dimensions.py, drawing_sheet.py, drawing_section_mark.py, drawing_annotations.py, drawing_collisions.py, drawing_export.py, gui/sketcher.py, gui/sketch_mode.py, gui/drawing_preview.py
Testy (přehled): tests/test_solver.py, test_profile_edit.py, test_projection.py, test_sketch_circles.py, test_sketcher_gui.py, test_sketch_mode.py, test_reference_sketcher_roundtrip.py, test_measure.py, test_thickness_map.py, test_section.py, test_face_planes.py, test_drawing_*.py, test_p42_drawing_geometry.py`,
    otazky: `1. Jak obal řešiče slvs chrání před pádem celého procesu (kontroly před voláním), které vazby a kóty existují a jak se zjišťuje určenost skici?
2. Jak skicář (dialog i režim hlavního okna) spolupracuje s profile_edit a jak se hotová skica dostane do modelu?
3. Měření a uložená měření, mapa tloušťky (pravidlo koncového echa), řez jako pohled: jak fungují a kde jsou jejich meze?
4. Výkres: co všechno umí (pohledy, řez A–A, kóty, tolerance, popisové pole, skryté pohledy, export PDF a DXF), kde jsou data uložená a které verze formátu (25 až 28) to zavedly. Co podle kódu a dokumentů zbývá pro přejímku P4.5?`,
  },
  {
    key: 'session',
    nazev: 'ModelSession (otevřený model) a přepočet na pozadí',
    soubory: `src/skodacad/session.py (přes 5 000 řádků – nejdřív struktura, pak klíčové části celé), src/skodacad/worker.py
Testy (přehled): tests/test_session.py, test_session_editing.py, test_session_selection.py, test_background.py, test_feature_preview.py (jen co se týká session), test_ndt_session.py (přehled), test_p85_worker_trace.py`,
    otazky: `1. Udělej mapu session.py: skupiny metod s rozsahy řádků (úpravy prvků a parametrů, Zpět a Znovu a skupiny, otevření a uložení, export, výběr ze 3D, měření, řez, mapa tloušťky, náhled prvku, přímé úpravy, výkres, NDT studie, sonda, pokrytí, návrh poloh, plán dráhy, PT, MT, RT, audit, konstrukční návrh).
2. Jak přesně funguje _change (validace, computed_result, historie), begin_group a end_group, Zpět a Znovu, a co se stane při neplatné úpravě?
3. Jak funguje přepočet na pozadí: runner, poll, wait, cancel; které úlohy umí worker (vypiš všechny submit_ metody a druhy průběžných zpráv), jak se přenáší tvary (encode_result, decode_result) a co platí pro session.result během přepočtu?
4. Jaké mezipaměti a pohledy session drží, jaké mají klíče platnosti a kdy se zahazují?
5. Je v session.py něco zjevně zdvojeného nebo nebezpečně provázaného (kandidáti na rozdělení)? Jen s důkazem.`,
  },
  {
    key: 'sestavy',
    nazev: 'Sestavy: formát, sestavení, vazby, kontroly a okno sestavy',
    soubory: `src/skodacad/assembly.py, assembly_build.py, assembly_solve.py, assembly_check.py, assembly_session.py, assembly_parameter_usage.py, assembly_parameter_rename.py, gui/assembly_window.py (2 700 řádků – struktura a klíčové části), gui/assembly_parameters.py, gui/assembly_parameter_preview.py, gui/assembly_access.py, gui/assembly_panel.py, gui/guide_drag.py, gui/rotation_drag.py
Testy (přehled): tests/test_assembly.py, test_assembly_constraints.py, test_assembly_checks.py, test_assembly_gui.py (jen struktura), test_assembly_batch_*.py, test_assembly_parameter*.py, test_assembly_access.py, test_*rotation*.py, test_selection_drag.py, test_single_part_*.py`,
    otazky: `1. Formát sestavy (verze 29, 30, 31): co která přidává, jak se liší od dílu a jak se hlídá záměna dílu a sestavy?
2. Sestavení: stavy komponent, mezipaměť dílů, otočení kolem pevných os, podsestavy, cykly, meze počtu.
3. Řešič vazeb: jak funguje, kdy vznikne spor a jak se zapisují polohy.
4. Kontroly: kolize, vůle, přijaté kolize, kusovník, export STEP.
5. Okno sestavy: mapa souboru (skupiny metod s rozsahy řádků), pohledové stavy (výběr, izolace, viditelnost, průhlednost), pohyb (posun, otáčení, rukojeti, osy otáčení), parametry sestavy (editor, použití, přejmenování, náhled).`,
  },
  {
    key: 'ndt-ut',
    nazev: 'NDT: studie, geometrické jádro, sonda a UT (pokrytí, cílové objemy, knihovna, návrh poloh, plán dráhy)',
    soubory: `src/skodacad/ndt/__init__.py, study.py, geometry.py, devices.py, ut.py, coverage.py, volume_coverage.py, welds.py, library.py, access.py, plan.py, volume_drawing.py
Dokumenty: docs/ndt/04-zavazne-vymezeni-ut.md, docs/ndt/03-implementacni-plan.md (přehled etap)
Testy (přehled): tests/test_ndt_scope.py, test_ndt_study.py, test_ndt_geometry.py, test_ndt_devices.py, test_ndt_ut.py, test_ndt_coverage.py, test_ndt_volume_*.py, test_ndt_welds.py, test_ndt_library.py, test_ndt_access.py, test_ndt_plan.py, test_ndt_examples.py`,
    otazky: `1. Jak je postavená NDT studie (zápis v souboru, otisk dílu, stavy), geometrické jádro (paprsek, jistota, kolize), přiložení sondy a model paprsku?
2. Pokrytí ploch a objemů: algoritmy, označení verzí pravidel (ALGORITHM, CONVERGENCE_RULE a podobné), tolerance, citlivost na krok.
3. Návrh poloh a plán dráhy: kroky výpočtu, co je jen pohled a co se ukládá do souboru.
4. Kde a jak se vynucuje závazné vymezení UT (UT_DISCLAIMER, zakázané pojmy)? Ověř, co přesně hlídá tests/test_ndt_scope.py.
5. Verze formátu 13 až 18: co která zavedla.`,
  },
  {
    key: 'ndt-metody',
    nazev: 'NDT: PT, MT, RT, předběžný audit a konstrukční návrh',
    soubory: `src/skodacad/ndt/pt.py, mt.py, rt.py, audit.py, design.py
Dokumenty (přehled): docs/ndt/20-vymezeni-pt.md, 22-vymezeni-mt.md, 24-vymezeni-rt.md, docs/ndt/25-navrh-etapa-14.md, 26-navrh-etapa-15.md (jen rozhodnutí)
Testy (přehled): tests/test_ndt_pt.py, test_ndt_mt.py, test_ndt_mt_session.py, test_ndt_rt.py, test_ndt_rt_session.py, test_ndt_audit.py, test_ndt_audit_session.py, test_ndt_design.py, test_ndt_design_session.py, test_output_ndt.py`,
    otazky: `1. U každé metody (PT, MT, RT): co přesně se počítá, jaké jsou stavy výsledku, výchozí hodnoty a které jsou označené jako zvolené pro výpočet, kde je povinné upozornění a jak se dostává do výstupů.
2. Verze formátu 19 až 22: co která zavedla.
3. Audit: co sdružuje, jak spojuje problémová místa, jaká slova nesmí zpráva obsahovat a jak se to hlídá.
4. Konstrukční návrh: varianty na kopiích modelu, zámky a podmínky, pořadí, ověření polovičním krokem.
5. Co z kódu a dokumentů plyne pro budoucí odbornou validaci NDT-17 (co je připravené, co chybí)?`,
  },
  {
    key: 'okno',
    nazev: 'Hlavní okno: rám, plovoucí karty, lišta, paleta, strom, pilulka, hledání příkazů a stav okna',
    soubory: `src/skodacad/gui/main_window.py (3 900 řádků – struktura a klíčové části), gui/workspace.py, floating.py, ribbon.py, main_bar.py, model_card.py, status_pill.py, tool_cards.py, ui_theme.py, ui_colors.py, duo_icons.py (jen přehled), cad_icons.py, window_state.py, command_search.py, favorite_commands.py, tree_filter.py, shortcut_overview.py, viewer_views.py, file_dialogs.py, guide_style.py
Dokumenty: docs/p7-48-plan-noveho-okna.md, docs/p7-58-ulozeni-a-srovnani.md (zbývající rozdíly), docs/p7-64-responzivita.md, docs/p7-81-obvod-plochy.md
Testy (přehled): tests/test_gui.py (3 900 řádků – jen struktura a fixtures), test_floating.py, test_model_card.py, test_status_pill.py, test_tool_cards.py, test_ui_theme.py, test_window_state.py, test_command_search.py, test_favorite_commands.py, test_tree_filter.py, test_shortcut_overview.py, test_inspector_card.py`,
    otazky: `1. Mapa main_window.py: skupiny metod s rozsahy řádků (akce a nabídky, obnova _refresh_*, výběr, náhled prvku, měření, řez, mapa tloušťky, NDT, skicář, zámek AI, zavírání).
2. Jak funguje rozmístění plovoucích karet (CardLayer), paleta a její přizpůsobení šířce, hlavní lišta, levá karta, pravá karta a pilulka?
3. Jak se zakládají akce (_action), jak funguje hledání příkazů, oblíbené a naposledy použité příkazy, přehled zkratek a kontrola jejich konfliktů?
4. okno.json verze 2: co přesně se ukládá a jak se čte verze 1?
5. Responzivita od 960 × 600 po 1920 × 1080: jak se hlídá (skript, self-test)?
6. Které rozdíly proti návrhu okna 1a zůstávají podle dokumentů otevřené?`,
  },
  {
    key: 'prohlizec-selftest',
    nazev: '3D prohlížeč OCCT, spuštění aplikace a self-test',
    soubory: `src/skodacad/gui/viewer.py (2 200 řádků), gui/app.py (5 200 řádků – struktura a scénáře self-testu), gui/macos_accessibility.py, gui/feature_preview.py, gui/direct_edit_dialog.py, gui/loft_wall_panel.py, packaging/skodacad-gui.py
Testy (přehled): tests/test_viewer_surface.py, test_p85_viewer_startup.py, test_p85_retained_presentation.py, test_native_lifecycle_wait.py, test_output_gui.py, test_output_guard.py, test_feature_preview.py`,
    otazky: `1. Mapa viewer.py: založení okna OCCT ve Windows, na macOS a v Linuxu, kreslení dílu, výběr, zvýraznění, druhy kreslení (sonda, mapa, body, plán, cíl, rukojeti posunu a otáčení), pohledy, okraje pro karty, pozadí.
2. app.py: jak se aplikace spouští (všechny argumenty příkazové řádky), kam se loguje, jak se ošetřují neočekávané chyby.
3. Vypiš scénáře self-testu (jejich názvy ve zprávě) a co každý ověřuje. Jak se self-test používá v GitHub Actions?
4. Co musí nový druh kreslení nebo nová funkce okna přidat do self-testu?
5. Náhled nového a upravovaného prvku (feature_preview): jak pracuje s pracovní kopií modelu?`,
  },
  {
    key: 'panely',
    nazev: 'Pravá karta: editor prvku, panely NDT, průvodce, audit, konstrukční návrh, dialogy a panel AI',
    soubory: `src/skodacad/gui/feature_editor.py (1 100 řádků), gui/ndt_panel.py (2 800 řádků – struktura a klíčové části), gui/ndt_wizard.py, gui/audit_panel.py, gui/design_panel.py, gui/rt_box.py, gui/probe_dialog.py, gui/target_dialog.py, gui/pt_dialog.py, gui/mt_dialog.py, gui/rt_dialog.py, gui/zone_dialog.py, gui/assistant_panel.py
Testy (přehled): tests/test_ndt_wizard.py, test_ndt_target_editor.py, test_ndt_design_gui.py, test_p34_step_gui.py, test_guide_drag.py, části tests/test_gui.py týkající se NDT a editoru (grep)`,
    otazky: `1. FeatureEditor a FieldsForm: jak se formulář staví ze schema.py, jak funguje režim prohlížení (set_compact), sekce a potvrzení úprav přes náhled?
2. NdtPanel: mapa souboru (skupiny metod s rozsahy řádků), průvodce (Wizard) pro UT, PT, MT a RT, co je kde.
3. Ověř pravidlo projektu, že okno nemodeluje přes build123d ani OCCT (jen přes ModelSession): vyhledej grepem importy build123d a OCP ve složce src/skodacad/gui mimo viewer.py a posuď každý výskyt.
4. Panel AI asistenta: vlákno, kroky v hlavním vlákně, zámek okna, ukončení.
5. Dialogy s čísly jako text: jak zaručují, že nezměněné OK vrátí totožný záznam?`,
  },
  {
    key: 'testy-ci',
    nazev: 'Testy, GitHub Actions, sestavení balíčků a výkonnostní měření',
    soubory: `tests/conftest.py, tests/qt_cleanup.py, tests/native_ownership.py, tests/reference_cases.py, reference_documents.py, transaction_cases.py, body_count_cases.py, tests/fixtures/ (přehled), tests/benchmark_*.py, budget_p8.py, soak_p8.py, soak_p8_gui.py, profile_p8.py, diagnose_p85.py, compare_p83.py, p35_cross_os.py (účel)
.github/workflows/*.yml (všechny), packaging/ (včetně podsložky macos), tools/diagnose_pytest_exit.py, .claude/settings.json, .claude/hooks/session-start.sh, pyproject.toml, .gitignore, .gitattributes
Dokumenty: docs/windows-test-shutdown.md, docs/baselines/ (přehled), docs/p8-5-overeni-vydani.md, docs/p8-5-rozpocty.md`,
    otazky: `1. Jak se testy pouštějí (nastavení pytest, fixtures, Qt bez obrazovky, náhrada dialogů, úklid Qt)? Kolik je testových souborů a přibližně případů (spočítej výskyty "def test_" grepem; sadu nespouštěj)?
2. Co přesně dělají workflow windows.yml a macos.yml krok za krokem (spouštěče, testy, časové limity, sestavení, kontrola staženého balíčku, vydání)? Kdy se spouštějí pomocné workflow (p35, p6-*, p81 až p85, windows-exit-diagnostic)?
3. Jak se staví balíček (spec, skryté importy, přibalená data, kontrola DLL, přístupnost macOS)?
4. Jak se připravuje cloudové prostředí (session-start hook) a co je v .claude/settings.json?
5. Výkonnostní měření P8: co měří, kde jsou baseline a rozpočty.
6. Ověř proti CLAUDE.md: časové limity kroků, názvy workflow, pravidla spouštění (push jen main, pull request mimo draft).`,
  },
  {
    key: 'dokumentace',
    nazev: 'Dokumentace, roadmapa a skutečný stav projektu',
    soubory: `docs/roadmapa-vyvoje.md, README.md (struktura, odkazy ke stažení, tabulka prvků, popis formátu – přehled), seznam docs/ (ls) a docs/ndt/ (ls, plus přehled 03-implementacni-plan.md), docs/p0-audit-a-overeni.md (rizika R03, R04, R12, P16 – co znamenají a zda jsou opravená), docs/p6-16-zaobleni-vice-hran-a-kruhy.md, docs/p6-19-rozlozeni-pro-tisk.md, docs/p7-58-ulozeni-a-srovnani.md, docs/p8-5-overeni-vydani.md, tři výzkumy v docs/ (jen o čem jsou)
Git a GitHub: git log --oneline (prvních zhruba 160), a jen REST přes gh api (příkazy typu gh pr nefungují), například: gh api "repos/JendaNDT/SkodaCAD/pulls?state=all&per_page=100", gh api "repos/JendaNDT/SkodaCAD/releases", gh api "repos/JendaNDT/SkodaCAD/commits/06de9f5/check-runs", gh api "repos/JendaNDT/SkodaCAD/actions/runs?branch=main&per_page=10"
Fakta už ověřená hlavní session: HEAD = main = origin/main = 06de9f5 (PR #144 „P6.19“, sloučeno 16. 11. 2026); žádný otevřený PR; vydání „nejnovejsi“ (Windows) i „nejnovejsi-mac“ jsou z 06de9f5; dnes je 16. 12. 2026.`,
    otazky: `1. Sestav pravdivý stav etap P0 až P8 a NDT (co je sloučené a vydané, co autor výslovně přeskočil, co zůstává otevřené) a porovnej ho s tabulkou „Plán“ a s odstavci v CLAUDE.md. Vypiš každé místo CLAUDE.md, které je zastaralé (například „v PR“ u věcí už sloučených), s číslem PR a commitem jako důkazem.
2. Ověř posledních zhruba 15 PR: jsou sloučené? Prošly kontroly posledního commitu main (check-runs, běhy workflow)? Jsou obě vydání opravdu z posledního commitu?
3. Vypiš otevřené body celého projektu (neprovedené přejímky, známé meze, neopravená rizika), každý s odkazem na dokument.
4. Do pole "doporuceni" navrhni 3 až 5 kandidátů na další krok vývoje v pořadí, každý s důvodem a odkazem na roadmapu nebo dokument. Rozhoduje autor, jde o podklad.
5. Posuď samotný CLAUDE.md: velikost (wc), opakování, zastaralé části – věcně a s čísly.`,
  },
]

const MAP_SCHEMA = {
  type: 'object',
  properties: {
    oblast: { type: 'string' },
    shrnuti: { type: 'string' },
    jak_to_funguje: { type: 'array', items: { type: 'string' } },
    klicove_soubory: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          soubor: { type: 'string' },
          uloha: { type: 'string' },
          precteno: { type: 'string', enum: ['cele', 'castecne', 'jen_prehled'] },
        },
        required: ['soubor', 'uloha', 'precteno'],
      },
    },
    vstupni_body: { type: 'array', items: { type: 'string' } },
    invarianty_a_pasti: { type: 'array', items: { type: 'string' } },
    rozpory: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          tvrzeni: { type: 'string' },
          zdroj_tvrzeni: { type: 'string' },
          skutecnost: { type: 'string' },
          dukaz: { type: 'string' },
          zavaznost: { type: 'string', enum: ['vysoka', 'stredni', 'nizka'] },
        },
        required: ['tvrzeni', 'zdroj_tvrzeni', 'skutecnost', 'dukaz', 'zavaznost'],
      },
    },
    rizika: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          popis: { type: 'string' },
          dukaz: { type: 'string' },
          zavaznost: { type: 'string', enum: ['vysoka', 'stredni', 'nizka'] },
        },
        required: ['popis', 'dukaz', 'zavaznost'],
      },
    },
    testy: { type: 'string' },
    otevrene_body: { type: 'array', items: { type: 'string' } },
    doporuceni: { type: 'array', items: { type: 'string' } },
    neprecteno: { type: 'array', items: { type: 'string' } },
  },
  required: ['oblast', 'shrnuti', 'jak_to_funguje', 'klicove_soubory', 'vstupni_body', 'invarianty_a_pasti', 'rozpory', 'rizika', 'testy', 'otevrene_body', 'neprecteno'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    verdikty: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          vysledek: { type: 'string', enum: ['potvrzeno', 'castecne', 'vyvraceno', 'nelze_overit'] },
          zduvodneni: { type: 'string' },
          dukaz: { type: 'string' },
          opravene_zneni: { type: 'string' },
        },
        required: ['id', 'vysledek', 'zduvodneni', 'dukaz'],
      },
    },
  },
  required: ['verdikty'],
}

const CRITIC_SCHEMA = {
  type: 'object',
  properties: {
    mezery: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          nazev: { type: 'string' },
          soubory: { type: 'array', items: { type: 'string' } },
          proc_dulezite: { type: 'string' },
          otazky: { type: 'array', items: { type: 'string' } },
        },
        required: ['nazev', 'soubory', 'proc_dulezite', 'otazky'],
      },
    },
    nepokryte_soubory: { type: 'array', items: { type: 'string' } },
    neoverena_tvrzeni: { type: 'array', items: { type: 'string' } },
    hodnoceni: { type: 'string' },
  },
  required: ['mezery', 'nepokryte_soubory', 'neoverena_tvrzeni', 'hodnoceni'],
}

function readerPrompt(a) {
  return SPOLECNE + '\n\nTVOJE OBLAST: ' + a.nazev + '\n\nCO NASTUDOVAT:\n' + a.soubory + '\n\nOTÁZKY, NA KTERÉ MÁ MAPA ODPOVĚDĚT (odpovědi rozděl do polí shrnuti, jak_to_funguje, vstupni_body a invarianty_a_pasti):\n' + a.otazky + '\n\nDo pole "oblast" napiš přesně: ' + a.nazev
}

function collect(m, key, nazev) {
  const out = []
  const rozpory = (m && m.rozpory) || []
  rozpory.forEach((r, j) => out.push({ id: key + '-R' + (j + 1), druh: 'rozpor', oblast: nazev, tvrzeni: r.tvrzeni, zdroj_tvrzeni: r.zdroj_tvrzeni, skutecnost: r.skutecnost, dukaz: r.dukaz, zavaznost: r.zavaznost }))
  const rizika = (m && m.rizika) || []
  rizika.forEach((r, j) => out.push({ id: key + '-K' + (j + 1), druh: 'riziko', oblast: nazev, popis: r.popis, dukaz: r.dukaz, zavaznost: r.zavaznost }))
  return out
}

function chunk(arr, n) {
  const size = Math.ceil(arr.length / n)
  const out = []
  for (let i = 0; i < arr.length; i += size) out.push(arr.slice(i, i + size))
  return out
}

const VERIFY_INTRO = `Jsi nezávislý ověřovatel. Jiní čtenáři nahlásili níže uvedené nálezy o projektu ŠkodaCAD (repozitář v aktuální složce, commit 06de9f5 = main): "rozpor" je neshoda mezi dokumentací (CLAUDE.md, README, docs) a skutečností v kódu nebo v gitu, "riziko" je slabina v kódu. Tvým úkolem je každý nález zkusit VYVRÁTIT. U každého otevři uvedené soubory a řádky, najdi dotčené tvrzení v dokumentaci, podle potřeby zkontroluj git (git log, git show) nebo GitHub (jen REST přes gh api, příkazy typu gh pr nefungují) a rozhodni:
- "potvrzeno": sám jsi viděl obě strany (tvrzení dokumentace i odlišnou skutečnost, respektive slabinu přímo v kódu) a nález platí tak, jak je napsaný.
- "castecne": jádro platí, ale znění je nepřesné nebo přehnané; do opravene_zneni napiš přesné znění.
- "vyvraceno": nález neplatí (dokumentace to tak neříká, kód to řeší jinde, čtenář se spletl, nebo jde o věc, kterou CLAUDE.md sám uvádí jako známou a přijatou mez).
- "nelze_overit": čtením to rozhodnout nejde. Při pochybnosti nikdy nedávej "potvrzeno".
Ke každému verdiktu uveď důkaz soubor:řádek (nebo číslo PR či commit) a jednu až tři věty zdůvodnění. Pokud dva nálezy říkají totéž, posuď oba a ve zdůvodnění na shodu upozorni.
PRAVIDLA: jen čti, nic neměň, testy nespouštěj, nic neinstaluj. Vrať verdikt pro KAŽDÉ id ze seznamu. Piš česky.`

// ---------- Průzkum jen vybraných oblastí (klíče v args) ----------
const SELECTED = AREAS.filter(a => (args || []).includes(a.key))
if (!SELECTED.length) throw new Error('args musí být seznam klíčů oblastí')
phase('Průzkum')
const maps = await parallel(SELECTED.map(a => () => agent(readerPrompt(a), { label: 'čtenář: ' + a.key, phase: 'Průzkum', schema: MAP_SCHEMA })))
const failed = []
maps.forEach((m, i) => { if (!m) failed.push(i) })
if (failed.length) {
  log('Opakuji čtenáře, kteří nedoběhli: ' + failed.map(i => SELECTED[i].key).join(', '))
  const again = await parallel(failed.map(i => () => agent(readerPrompt(SELECTED[i]), { label: 'čtenář (2. pokus): ' + SELECTED[i].key, phase: 'Průzkum', schema: MAP_SCHEMA })))
  failed.forEach((i, k) => { if (again[k]) maps[i] = again[k] })
}
return maps.map((m, i) => m ? Object.assign({ klic: SELECTED[i].key }, m) : { klic: SELECTED[i].key, oblast: SELECTED[i].nazev, selhalo: true })
