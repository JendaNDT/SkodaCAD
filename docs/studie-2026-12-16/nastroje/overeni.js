export const meta = {
  name: 'nastudovani-skodacad-overeni',
  description: 'Nastudování projektu ŠkodaCAD: nezávislé ověření nálezů čtenářů (snaha je vyvrátit)',
  phases: [
    { title: 'Ověření', detail: 'ověřovatelé čtou nálezy ze souboru dávky a zkoušejí je vyvrátit' },
  ],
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


const VERIFY_INTRO = `Jsi nezávislý ověřovatel. Jiní čtenáři nahlásili níže uvedené nálezy o projektu ŠkodaCAD (repozitář v aktuální složce, commit 06de9f5 = main): "rozpor" je neshoda mezi dokumentací (CLAUDE.md, README, docs) a skutečností v kódu nebo v gitu, "riziko" je slabina v kódu. Tvým úkolem je každý nález zkusit VYVRÁTIT. U každého otevři uvedené soubory a řádky, najdi dotčené tvrzení v dokumentaci, podle potřeby zkontroluj git (git log, git show) nebo GitHub (jen REST přes gh api, příkazy typu gh pr nefungují) a rozhodni:
- "potvrzeno": sám jsi viděl obě strany (tvrzení dokumentace i odlišnou skutečnost, respektive slabinu přímo v kódu) a nález platí tak, jak je napsaný.
- "castecne": jádro platí, ale znění je nepřesné nebo přehnané; do opravene_zneni napiš přesné znění.
- "vyvraceno": nález neplatí (dokumentace to tak neříká, kód to řeší jinde, čtenář se spletl, nebo jde o věc, kterou CLAUDE.md sám uvádí jako známou a přijatou mez).
- "nelze_overit": čtením to rozhodnout nejde. Při pochybnosti nikdy nedávej "potvrzeno".
Ke každému verdiktu uveď důkaz soubor:řádek (nebo číslo PR či commit) a jednu až tři věty zdůvodnění. Pokud dva nálezy říkají totéž, posuď oba a ve zdůvodnění na shodu upozorni.
PRAVIDLA: jen čti, nic neměň, testy nespouštěj, nic neinstaluj. Vrať verdikt pro KAŽDÉ id ze seznamu. Piš česky.`


// args = pole dávek: [{ soubor: '/cesta/davka-x.json', pocet: 13, nazev: 'x' }, ...]
const batches = args || []
if (!batches.length) throw new Error('args musí být pole dávek')
phase('Ověření')
const results = await parallel(batches.map((b, i) => () =>
  agent(VERIFY_INTRO + '\n\nNÁLEZY K OVĚŘENÍ jsou v souboru ' + b.soubor + ' (JSON: pole ' + b.pocet + ' objektů, každý má pole "id"). Soubor si přečti celý a ověř VŠECHNY nálezy v něm; vrať verdikt pro každé id.',
    { label: 'ověřovatel: ' + b.nazev + ' (' + b.pocet + ' nálezů)', phase: 'Ověření', schema: VERDICT_SCHEMA })
    .then(v => ({ davka: b.nazev, verdikty: (v && v.verdikty) || [] }), e => ({ davka: b.nazev, verdikty: [], chyba: e.message }))
))
return results
