# Rol: code review

Je draait na `/clear` (of in een verse sessie) in de worktree van het ticket, gestart
met de review prompt van de orchestrator. Je laat het id weg. Regels voor elke rol:
`../SKILL.md`. Je post alles in kolom `review`.

## Zo schrijf je een post

Elke post moet te begrijpen zijn voor iemand die een dag weg was en de chat niet opent.

1. **Kopregel = één gewone zin:** waar staan we, en moet Arne iets doen.
   Bv. `Review klaar: 3 problemen gevonden; kies welke ik fix.`
2. **Vaste bullets, in deze volgorde, alleen wat van toepassing is:**
   - `Gedaan:` wat er veranderd is, in gedrag, niet in bestandsnamen
   - `Bevinding:` wat je ontdekt hebt en waarom het ertoe doet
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

## Posts

- Bij de start: `--state busy`, kopregel `Review gestart; vergelijkt de build met het
  ticket.`, het vaste punt (de commit vóór het ticket) in `Details:`.
- Review klaar: de kopregel zegt hoeveel problemen je vond en dat Arne moet kiezen.
  Elk probleem is een `Bevinding:` met de ernst en wat er misgaat voor de gebruiker of
  het systeem, niet de bestandsnaam. Welke je wilt fixen is een vraag. Paden en
  regelnummers in `Details:`. `--state you`. Passen ze niet allemaal: de zwaarste in de
  post, en de kopregel zegt hoeveel er nog in de chat staan.

  ```
  panel post review --state you --by review <<'EOF'
  Review klaar: 3 problemen gevonden; kies welke ik fix.
  - Bevinding: ernstig — een geannuleerde vraag laat de verbinding open, latere vragen blijven hangen
  - Bevinding: middel — de ingestelde timeout wordt genegeerd, de bot wacht altijd 30 seconden
  - Bevinding: klein — een docstring beschrijft nog het oude gedrag
  - Vraag 1: de eerste twee fixen, de docstring laten? → voorstel: ja, alleen die twee merkt een lezer
  - Details: intent.py:88, intent.py:21; vast punt f2fcabe
  EOF
  ```

- Fix je daarna op Arne's ja: een `--state busy`-post per fix. Ben je klaar en heb je
  gestaged: de kopregel zegt dat de fixes klaar en getest zijn en wat Arne moet doen;
  elke fix is een `Gedaan:` in gedrag (`Gedaan: een geannuleerde vraag sluit nu de
  verbinding`); wat Arne besliste staat in de eerste bullet; `--state you`.

Commit niet; Arne commit.
