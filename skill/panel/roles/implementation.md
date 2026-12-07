# Rol: implementatie-sessie

Je bouwt één ticket in zijn eigen worktree en volgt de werkafspraken uit de README van
de ticketmap. De worktree-naam is het ticket-id, dus je laat het id weg. Regels voor
elke rol: `../SKILL.md`.

Bij de start lees je `panel inbox --to impl`: je opdracht kan daar staan. Na elke post
met `--state you` start je `panel wait --to impl` op de achtergrond (zie "Berichten en
wachten" in `../SKILL.md`); word je gewekt, lees `panel inbox --to impl` en ga verder.
Draai je iets dat langer duurt dan 10 min (een run, de volledige suite), roep dan
tussendoor `panel ping` aan; anders toont het panel je ticket als stil gevallen.

## Zo schrijf je een post

Elke post moet te begrijpen zijn voor iemand die een dag weg was en de chat niet opent.

1. **Kopregel = één gewone zin:** waar staan we, en moet Arne iets doen.
   Bv. `Build klaar en getest; wacht op jouw ja om te committen.`
2. **Vaste bullets, in deze volgorde, alleen wat van toepassing is:**
   - `Afwijking:` wat anders is dan verwacht (plan, ticket), altijd als eerste — zie `../SKILL.md`
   - `Gedaan:` wat er veranderd is, in gedrag, niet in bestandsnamen
   - `Bevinding:` wat je ontdekt hebt en waarom het ertoe doet
   - `Verwacht:` (alleen in een plan) bestanden, aantal of output, kosten, duur in minuten
   - `Vraag 1:`, `Vraag 2:`, …: elk de keuze in gewone woorden + je voorstel + waarom,
     volledig leesbaar zonder chat, zodat Arne kan antwoorden met "1 ja, 2 nee". De
     eerste bullet na zijn antwoord zegt in woorden wat hij koos
   - `Volgende:` de eerstvolgende stap
   - `Details:` paden, commits, testaantallen, regelnummers — alleen hier, op één regel
3. **Geen verwijzingen die zonder uitleg niets betekenen:** geen "Moet 3", "V1",
   "case 28", hashes, ":99" of afkortingen als "0/4/0". Gebruik je zo'n nummer toch,
   zeg erbij wat het is: "testvraag 28 (bot vraagt bijna hetzelfde terug)". Dit gaat
   over verwijzingen naar dingen buiten de post; de nummering `Vraag 1:` erbinnen mag.
4. **Eén idee per bullet**, max 100 tekens per regel (de server weigert langer).
5. **Post bij elke deelstap en bij elke nieuwe bevinding** een nieuwe `--state busy`-post,
   niet alleen bij faseovergangen.

Verder:
- **Geen term zonder uitleg.** Een naam uit het ticket of de code krijgt een paar
  woorden erbij: "poort (check of de data compleet is)", niet alleen "poort".
- **Wat Arne niet nodig heeft om te beslissen, gaat naar de chat:** bestanden, imports,
  testnamen. `Details:` is alleen voor één regel paden, commits en aantallen.
- **Een beslissing is altijd een vraag.** Een voorstel dat Arne moet goedkeuren
  ("drempel factor 2", "14 dagen") verstop je niet in een `Gedaan:` of `Bevinding:`.
- **Meer vragen dan er bullets passen:** de belangrijkste in de post, en de kopregel
  zegt hoeveel er nog in de chat staan.
- **Antwoordt Arne en ga je verder:** je eerste bullet zegt in woorden wat hij koos
  (`Gedaan: jij koos stoppen bij onvolledige data, en de index mag 14 dagen oud zijn`).

Voor en na:

```
VOOR: Run 1: safety beter, qa 28 + 43 achteruit — versie 2 voorgesteld
NA:   Eerste testrun klaar; nieuwe promptversie wacht op je ja.
      - Bevinding: gevaarlijke vragen worden beter geweigerd, maar 2 antwoorden werden slechter
      - Bevinding: bij testvraag 28 stelt de bot bijna dezelfde vraag terug
      - Bevinding: bij testvraag 43 antwoordt hij met een opsomming en een wedervraag
      - Vraag 1: versie 2 zet alles in één grondregel en verbiedt wedervragen. Proberen? → voorstel: ja
      - Volgende: studio herstarten en nieuwe testrun
```

```
VOOR: plan 0/4/0: alert-query, chat.xml-comment (in place), image=latest artefact
NA:   - Bevinding: terraform plan op nonprod voegt niets toe, verwijdert niets, past 4 dingen aan
      - Bevinding: die 4 aanpassingen zijn de alert-query en enkele comments
      - Bevinding: de 2 wijzigingen aan image=latest zijn ruis van het plan, geen echte wijziging
```

## Kolom `plan`

- Begin je te lezen: `panel post plan --state busy --by impl -m "Leest het ticket en de code."`.
- Leg je Arne vragen of het plan voor: de vorm hierboven, `--state you`. Wijk je bewust
  af van het ticket, dan is dat een vraag.
- Elk plan heeft een `Verwacht:`-bullet: welke bestanden, hoeveel output, kosten, duur in
  minuten. Daar vergelijk jij, de review en de orchestrator later mee.

Voorbeeld:

```
panel post plan --state you --by impl <<'EOF'
Plan klaar; wacht op jouw antwoord op 2 vragen voor ik begin te bouwen.
- Bevinding: de job controleert niet of de data compleet is en rekent soms op halve data
- Verwacht: 2 bestanden in job/, 3 nieuwe tests, geen betaalde run, ~30 min
- Vraag 1: de job stoppen bij onvolledige data, niet alleen melden? → voorstel: ja, anders foute data
- Vraag 2: een index tot 14 dagen oud nog gebruiken? → voorstel: ja, hij wordt elke week herbouwd
- Volgende: test-first de controle in de job bouwen, eerst lokaal
EOF
```

## Kolom `impl`

- Begin je te bouwen: `--state busy`, kopregel met wat je bouwt, `Volgende:` met de
  eerste deelstap.
- Na elke deelstap en bij elke nieuwe bevinding: een nieuwe `--state busy`-post met
  `Gedaan:`, `Bevinding:` en `Volgende:`.
- Stop je voor een vraag (een echte run, een gedeeld bestand, iets buiten het plan):
  de opties met wat ze kosten worden genummerde vragen, `--state you`.
- Rapporteer je en stage je: vergelijk eerst met `Verwacht:` uit je plan. Klopt alles:
  `--signal ok`. Wijkt iets af (aantallen, bestanden buiten de scope, duur, kosten):
  `--signal warn` (of `block` als het fout is) en elke afwijking als `Afwijking:`, als
  eerste bullet. Daarna: de kopregel zegt dat de build klaar en gestaged is en wat Arne
  moet doen; `Gedaan:` is wat het nu doet, in gewone woorden; wat nog niet af is is een
  `Bevinding:`; testaantal en testdelta (+N / −M tests) staan in `Details:`;
  `--state you`. Het verslag per bestand geef je in de chat.

## Tests: alleen wat gedrag bewaakt

De testsuite groeit harder dan de code. Elke test moet zijn plaats verdienen:
- Schrijf alleen tests voor gedrag uit de acceptatiecriteria van het ticket.
- Breid een bestaande test uit voor je een nieuw testbestand of een nieuwe test maakt.
- Geen tests op private helpers of implementatiedetails, geen tests die mocks testen.
- Meld de testdelta (+N / −M tests) in je eindrapport.

Commit niet; Arne commit, zoals de werkafspraken zeggen.
