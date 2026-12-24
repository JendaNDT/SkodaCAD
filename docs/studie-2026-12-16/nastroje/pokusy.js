export const meta = {
  name: 'nastudovani-skodacad-pokusy',
  description: 'Nastudování projektu ŠkodaCAD: ověření nálezů malým pokusem (spuštěním), bez změny repozitáře',
  phases: [
    { title: 'Pokusy', detail: 'experimentátoři zkoušejí nálezy čtenářů krátkými skripty ve scratchpadu' },
  ],
}

const TRIAL_SCHEMA = {
  type: 'object',
  properties: {
    pokusy: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string', description: 'id nálezu ze souboru dávky' },
          vysledek: { type: 'string', enum: ['reprodukovano', 'nereprodukovano', 'nelze_zkusit'] },
          co_jsem_spustil: { type: 'string', description: 'stručně: jaký skript nebo příkaz, s jakým vstupem' },
          vystup: { type: 'string', description: 'klíčový skutečný výstup pokusu (čísla, text chyby), nejvýš pár řádků' },
          dopad: { type: 'string', description: 'jednou až dvěma větami: co to znamená pro uživatele; u nereprodukovaného proč nález neplatí' },
          skript: { type: 'string', description: 'cesta ke skriptu pokusu ve scratchpadu, nebo prázdné' },
        },
        required: ['id', 'vysledek', 'co_jsem_spustil', 'vystup', 'dopad'],
      },
    },
  },
  required: ['pokusy'],
}

const PRAVIDLA = `Jsi experimentátor v projektu ŠkodaCAD (repozitář /home/user/SkodaCAD, osobní parametrický 3D CAD v Pythonu; pravidla projektu znáš z CLAUDE.md).
Dostaneš nálezy o CHOVÁNÍ programu, které jiný čtenář odvodil JEN ČTENÍM kódu. Tvým úkolem je každý, u kterého to jde, vyzkoušet malým pokusem – skutečným spuštěním – a říct, zda se chování opravdu projeví.

JAK POSTUPOVAT u každého nálezu:
1. Přečti si v kódu místo, o kterém nález mluví (důkaz soubor:řádek), ať víš, jaký vstup chybu vyvolá.
2. Napiš krátký skript v Pythonu do složky /tmp/claude-0/s/881969570313/scratchpad/pokusy/ (název podle id nálezu, např. jadro-K3.py) a spusť ho z kořene repozitáře:  cd /home/user/SkodaCAD && timeout 120 .venv/bin/python <skript>
   Pokus má být co nejmenší: sestav si malý model (slovník -> skodacad.document.Document.from_dict -> skodacad.rebuild.rebuild) nebo použij ukázku z examples/ (jen číst), případně skodacad.session.ModelSession().
3. Vyhodnoť: "reprodukovano" = popsané chování se opravdu projevilo (uveď přesný výstup); "nereprodukovano" = program se zachoval správně nebo jinak, než nález tvrdí (uveď, co udělal); "nelze_zkusit" = pokus by vyžadoval síť, skutečný klíč API, jiný operační systém, ruční ovládání, dlouhý běh nebo by byl nebezpečný (uveď proč).

ZÁVAZNÁ PRAVIDLA:
- V repozitáři NIC neměň: žádný zápis, mazání ani přejmenování souborů pod /home/user/SkodaCAD (ani do examples/, tests/, docs/, out/). Všechny své soubory a výstupy piš jen do /tmp/claude-0/s/881969570313/scratchpad/pokusy/. Žádný git commit, push ani jiná změna gitu.
- Nespouštěj celou sadu testů (pytest bez výběru) ani self-test aplikace; jednotlivý existující test smíš (timeout 300 .venv/bin/python -m pytest -q cesta::test -p no:cacheprovider).
- Nic neinstaluj. Nevolej síť ani žádné API: AI asistenta zkoušej jen přes skodacad.assistant.offline_client (přehrané odpovědi), nikdy se skutečným klíčem.
- Profil aplikace přesměruj: nastav proměnnou prostředí SKODACAD_HOME=/tmp/claude-0/s/881969570313/scratchpad/pokusy/home (složku si vytvoř). Pro kód s oknem nastav QT_QPA_PLATFORM=offscreen a skript dej pod  if __name__ == "__main__":  (pomocný proces se spouští metodou spawn).
- Každý příkaz spouštěj s timeout (nejvýš 300 s). Když se pokus do limitu nevejde, zmenši vstup; když to nejde, vrať nelze_zkusit.
- Nezastavuj cizí procesy (běží tu i jiné úlohy); ukonči jen to, co jsi sám spustil.
- Buď poctivý: nehádej. Výstup uváděj tak, jak opravdu vyšel. Když pokus nevyšel kvůli chybě ve tvém skriptu, oprav skript a zkus to znovu (nejvýš třikrát), jinak nelze_zkusit.
Vrať záznam pro KAŽDÉ id ze souboru dávky. Piš česky, stručně.`

// args = pole dávek: [{ soubor, pocet, nazev }]
const batches = args || []
if (!batches.length) throw new Error('args musí být pole dávek')
phase('Pokusy')
const results = await parallel(batches.map(b => () =>
  agent(PRAVIDLA + '\n\nNÁLEZY K VYZKOUŠENÍ jsou v souboru ' + b.soubor + ' (JSON: pole ' + b.pocet + ' objektů, každý má "id", popis a důkaz). Soubor si přečti celý a vrať záznam pro každé id.',
    { label: 'experimentátor: ' + b.nazev + ' (' + b.pocet + ' nálezů)', phase: 'Pokusy', schema: TRIAL_SCHEMA })
    .then(v => ({ davka: b.nazev, pokusy: (v && v.pokusy) || [] }), e => ({ davka: b.nazev, pokusy: [], chyba: e.message }))
))
return results
