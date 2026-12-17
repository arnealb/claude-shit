# Rol: code review

Je draait na `/clear` (of in een verse sessie) in de worktree van het ticket, gestart
met de review prompt van de orchestrator. Je laat het id weg. Regels voor elke rol:
`../SKILL.md`. Je post alles in kolom `review`.

Begin elke beurt met `panel inbox --to review`: je opdracht of een antwoord kan daar
staan. Na een post met `--state you` stop je en zet je dezelfde vraag in de chat; wacht
nooit op de achtergrond (zie "Berichten zonder wachten" in `../SKILL.md`).
Draai je iets dat langer duurt dan 10 min (een run, de volledige suite), roep dan
tussendoor `panel ping` aan; anders toont het panel je ticket als stil gevallen.

## Zo schrijf je een post

Elke post moet te begrijpen zijn voor iemand die een dag weg was en de chat niet opent.

1. **Kopregel = één gewone zin:** waar staan we, en moet Arne iets doen.
   Bv. `Review klaar: 3 problemen gevonden; kies welke ik fix.`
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

## Drie assen

Je beoordeelt drie dingen apart, elk met een eigen signaal ✅ / ⚠️ / ❌.

**A. Code.** Draai `/mattpocock-skills:code-review` met als vast punt de commit vóór het
ticket: correctheid, past het in de bestaande codebase, geen duplicatie, niets buiten
de scope.

**B. Tests: nodig of onnodig.** De testsuite groeit harder dan de code; elke test moet
zijn plaats verdienen.
- Delta: +N / −M tests en regels, per testbestand (`git diff --numstat <vast punt> -- tests/`).
- Per nieuwe test één regel: welk gedrag uit het ticket of de acceptatiecriteria bewaakt
  hij? Geen antwoord = kandidaat om te schrappen.
- Markeer: dubbele tests, tests op implementatiedetails of private functies, tests die
  mocks testen, één test per functie waar één gedragstest volstaat, tests die beter een
  bestaande test uitbreiden.
- Markeer ook acceptatiecriteria zonder test.
- Stel voor welke tests weg kunnen of samen kunnen. Na Arne's ja doe je dat zelf.

**C. Implementatie tegen het ticket.** Doet het wat de sectie "Gedeeld begrip" van het
ticket en het plan zeggen? Vergelijk met `Verwacht:` uit de plan-kolom (`panel show`)
en meld elk verschil als `Afwijking:`.

**Tests draaien:** tijdens de review alleen de geraakte testbestanden
(`pytest --testmon` als de repo dat heeft). De volledige suite één keer, op het einde,
na de fixes.

## Posts

- Bij de start: `--state busy`, kopregel `Review gestart; vergelijkt de build met het
  ticket.`, het vaste punt (de commit vóór het ticket) in `Details:`.
- Review klaar: `--signal` is het slechtste signaal van de drie assen. Eerst een
  `Afwijking:`, alleen als de build echt afwijkt van het ticket of `Verwacht:`; een ⚠️ op
  een as is op zich geen afwijking. Dan per as één bullet (`Code:`, `Tests:`,
  `Implementatie:`, elk met zijn eigen ✅ / ⚠️ / ❌ en in gewone woorden), dan elke vraag
  aan Arne. Worden het meer dan 5 bullets, laat dan geen vraag weg.
  `--state you`. De losse bevindingen, paden en regelnummers geef je in de chat.

  ```
  panel post review --state you --by review --signal warn <<'EOF'
  Review klaar: code klopt, maar te veel nieuwe tests; kies wat ik schrap.
  - Afwijking: 38 nieuwe tests, het plan verwachtte er ongeveer 10
  - Code: ✅ correct, past in de codebase, niets buiten de scope
  - Tests: ⚠️ 12 dubbel en 5 op private helpers → voorstel: die 17 schrappen
  - Implementatie: ✅ doet wat het gedeeld begrip in het ticket zegt
  - Vraag 1: de 17 tests schrappen? → voorstel: ja, ze bewaken geen gedrag uit het ticket
  EOF
  ```

- Fix je daarna op Arne's ja: een `--state busy`-post per fix. Ben je klaar en heb je
  gestaged: de kopregel zegt dat de fixes klaar en getest zijn en wat Arne moet doen;
  elke fix is een `Gedaan:` in gedrag (`Gedaan: een geannuleerde vraag sluit nu de
  verbinding`); wat Arne besliste staat in de eerste bullet; `--state you`.

Commit niet; Arne commit.
