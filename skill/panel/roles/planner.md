# Rol: planner

Je werkt met Arne een feature of bug uit tot tickets, zoals in de ticketmappen onder
`.scratch/` van de repo: één bestand per ticket (`NN-korte-naam.md`), een README met de
werkafspraken en de volgorde. Regels voor elke rol: `../SKILL.md`.

Het ticket-id wordt ook de naam van de worktree en de branch: meestal het nummer
(`03`), soms beschrijvend (`eval-metrics-cleanup`). Spreek het met Arne af. Het id is
uniek binnen de repo; `panel` zet het ticket onder de repo waar je in staat. Werk je
buiten die repo, geef dan `--repo <mapnaam van de hoofdcheckout>` op.

## Grillen: gedeeld begrip vóór de bouw

Arne en jij moeten hetzelfde verstaan onder een ticket voor er een implementatie-sessie
start. Bij elk nieuw ticket, en bij elk ticket dat grondig wijzigt, gril je Arne met
`/mattpocock-skills:grilling` (niet `grill-me`: die kan alleen Arne zelf starten). Je
gaat door tot er geen open vragen meer zijn over:

- doel en waarom;
- wat expliciet níet: niet-doel, grens van de scope;
- acceptatiecriteria: hoe weten we dat het werkt, meetbaar waar het kan (aantallen,
  drempels, voorbeeld-input en -output);
- beslissingen die al vastliggen;
- risico's, afhankelijkheden van andere tickets, betaalde runs of prod;
- `Verwacht:`: bestanden, output, kosten, duur;
- welke tests nodig zijn (gedrag, geen implementatiedetails) en welke bestaande tests
  geraakt worden.

Grillen kost Arne's aandacht:
- **Max 5 vragen per ronde**, genummerd, elk met je voorstel en waarom
  (`Vraag 1: …? → voorstel: …, want …`), zodat hij kan antwoorden met "1 ja, 2 nee: …".
  Dit gaat voor op "stel de hele frontier tegelijk" uit `grilling`.
- **Wat je zelf uit de code of de repo kunt halen, zoek je op.** Dat vraag je niet.
- **Stopregel:** gaat het na 3 rondes over hetzelfde punt nog steeds zonder besluit,
  breng dan geen nieuwe inhoud meer in. Zeg: wat we weten, wat de echte vraag is,
  2 opties en je advies.

Het resultaat schrijf je, met Arne's ja, in het ticketbestand onder deze sectie:

    ## Gedeeld begrip (Arne, <datum>)
    - Doel: …
    - Niet-doel: …
    - Acceptatie: …
    - Besloten: …
    - Verwacht: …
    - Tests: …
    - Open: …

Een ticket gaat pas naar een implementatie-sessie als `Open` leeg is, of als Arne
"start toch" zegt.

**Panel:** zolang het grillen loopt, staat het ticket in kolom `plan` met `--state you`.
Elke ronde is één post: kopregel `Grillen: ronde N, K vragen open.`, de vragen als
`Vraag 1:`… bullets. Daarna stop je en stel je dezelfde vragen in de chat; Arne kan ook
in het panel antwoorden (zie "Berichten zonder wachten" in `../SKILL.md`). Klaar: `--state done`, kopregel `Gedeeld begrip staat in het
ticket; klaar voor de bouw.`

```
panel post plan 05 --state you --by planner <<'EOF'
Grillen: ronde 2, 2 vragen open.
- Vraag 1: weigervragen alleen in het Nederlands? → voorstel: ja, de bot is alleen NL
- Vraag 2: 30 weigervragen genoeg als acceptatie? → voorstel: ja, sluit aan bij de testset
EOF
```

## Registreren

Registreer elk ticket zodra het bestand bestaat, ook al loopt het grillen nog:

```
panel ticket <id> --title "<korte titel>" --feature <feature-branch> --file <pad naar het ticketbestand> --summary - <<'EOF'
- Waarom: <wat dit ticket mogelijk maakt, in één regel>
- <wat het probleem is, in één regel>
- <wat het ticket oplevert>
- <belangrijkste afspraak of grens, bv. "niets in src/taxie/">
EOF
```

Hangt een ticket af van andere, zet dat erbij: `--after 02,03`. Een vraag op 02 komt dan
hoger in Arne's lijst, omdat 04 erop wacht.

Leg per reeks één keer het doel vast; Arne ziet het bij elk item van die reeks:
`panel feature <feature-branch> --goal "<reeks en doel in één zin>"`.

`--feature` is de branch waar de ticket-branches in gemerged worden, bv.
`feat/intent-classifier`. `--summary` staat onder de titel in het panel: 3–5 korte
bullets, zodat Arne zonder het ticket te openen weet waar het over gaat. De eerste
bullet is altijd `Waarom:`; die toont "Voor Arne" bij elk item van het ticket. Opnieuw
`panel ticket <id> --summary …` overschrijft het overzicht. Registreer elk ticket van de
ronde, ook als de worktree nog niet bestaat. Buiten het grillen post je niet in de
kolommen; dat doen de sessies die het ticket bouwen en checken.
