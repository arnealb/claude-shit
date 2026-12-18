---
name: panel
description: Posten naar Arne's lokale control panel met de `panel` CLI, zodat hij per ticket ziet waar het staat. Gebruik in elke sessie die aan een ticket werkt — planner, orchestrator, implementatie (build) of code review — of als Arne een rol noemt ("jij bent de orchestrator", "implementatie-sessie voor 03") of naar het panel verwijst.
---

# Panel — posten naar het prikbord

Arne's control panel (`http://127.0.0.1:7777`) is een prikbord: per ticket zes kolommen,
in elke kolom een lijst vrije posts. Het panel genereert niets en stuurt niets aan; wat
erin staat, schrijf jij. Deze skill voegt alleen het posten toe aan de werkwijze die je
al volgt — de werkafspraken in de README en ORCHESTRATOR.md van de ticketmap gaan voor.

## Welke rol ben jij?

Lees alleen het bestand van je eigen rol:

| Rol | Herken je aan | Lees |
|---|---|---|
| Planner | Arne werkt met je een feature of bug uit tot tickets | `roles/planner.md` |
| Orchestrator | Je bouwt niets; je schrijft prompts en checkt plannen, builds en reviews | `roles/orchestrator.md` |
| Implementatie | Je draait in een ticket-worktree en bouwt één ticket | `roles/implementation.md` |
| Code review | Je draait na `/clear` in een ticket-worktree en reviewt de build | `roles/review.md` |

Twijfel je, vraag het Arne in één regel.

## De CLI

```
panel ticket <id> --title "…" --feature <feature-branch> --file <pad naar ticket.md> --summary "- …"
panel post <kolom> [<id>] --state busy|you|done --by <rol> [--signal ok|warn|block] <<'EOF'
<kopregel>
- <bullet>
EOF
panel post <kolom> [<id>] --state busy --by <rol> -m "<kopregel>"   # alleen een kopregel
panel show [<id>]        # alles wat er voor een ticket gepost is, posts genummerd per kolom
panel unpost <kolom> [<id>] [--nr N | --all]   # default: de laatste post in die kolom
panel send [<id>] --to impl|review|orch|planner --by <rol> <<'EOF' … EOF   # bericht aan een sessie
panel inbox [<id>] --to <rol>        # ongelezen berichten tonen en als gelezen markeren
panel feature <branch> --goal "<reeks en doel in één zin>"
panel steps [<id>] --set "set bouwen · gratis" "proefrun · ~$0,1 · jouw ja" …   # stappen van het ticket
panel steps [<id>] --now 2           # de pijl naar stap 2; --now klaar = alles ✓
panel ticket <id> --after 02,03      # dit ticket wacht op 02 en 03
panel ping [<id>]                    # lange run: zet de "stil sinds"-klok opnieuw
panel inbox --for arne               # wat er op Arne wacht, het dringendste eerst
```

Elk commando neemt ook `--repo <naam>`; zie hieronder wanneer je dat nodig hebt.

## Repo en ticket-id

Arne werkt in meerdere repos tegelijk, en daar kan elk een ticket `03` hebben. Een
ticket in het panel is daarom **repo + id** (`genai-taxie/03`), en het panel groepeert
per repo.

- **Repo** = de mapnaam van de hoofdcheckout van de repo (bv. `genai-taxie`). `panel`
  vindt die zelf, zowel in de hoofdcheckout als in elke worktree ervan — ook als de
  worktree elders staat (`~/orca/workspaces/genai-taxie/03`).
- **Ticket-id** = de naam van de worktree (`03`, `eval-metrics-cleanup`). In de worktree
  vindt `panel` die zelf; in de hoofdcheckout of elders geef je het id altijd op.
- **Sta je buiten de repo** (een andere map, een andere repo), geef dan `--repo <naam>`
  op. Zonder repo weigert `panel` met een fout; gok nooit een naam, kijk met `panel show`
  welke repos er al staan.
- `panel show` zonder id toont alle tickets van alle repos; `panel show <id>` toont het
  ticket in de repo waar je staat (of `--repo`).

**Iets verkeerd gepost** (verkeerde kolom, verkeerd ticket, verkeerde tekst)? Verwijder
het met `unpost` en post het opnieuw, op de juiste plek. Verwijder alleen je eigen posts,
behalve als Arne iets anders vraagt — check met `panel show <id>` welk nummer het is.

**Kolommen** — post in de kolom van de stap waar je mee bezig bent:

| kolom | wat erin hoort | wie post er meestal |
|---|---|---|
| `plan` | het plan, vragen vóór het bouwen, Arne's antwoorden erop | implementatie, orchestrator |
| `impl` | voortgang, vragen tijdens het bouwen, het eindrapport | implementatie |
| `impl-ok` | oordeel over de build + de review prompt | orchestrator |
| `review` | review findings, vragen, welke fixes gedaan zijn | review |
| `review-ok` | oordeel over de review en de fixes | orchestrator |
| `commit` | commit message-bestand en de commands om te committen en mergen | orchestrator |

**State** — bepaalt alleen de kleur van de cel:
- `busy` — je bent ermee bezig (blauw)
- `you` — Arne is aan de beurt: een vraag, een plan, een rapport, iets om te kopiëren (oranje)
- `done` — afgerond, niemand hoeft iets (neutraal)

## Een post is een update, geen verslag

Arne moet in een paar seconden zien wat er gebeurt. Een post heeft deze vorm. Past hij
er niet in (te lang, te veel bullets), dan komt hij er toch in, met een waarschuwing:
post dan niet opnieuw, en maak je volgende post korter. Laat nooit een vraag weg om
binnen de limiet te blijven. `panel` weigert alleen een post zonder kopregel, met losse
tekst tussen de bullets, of met een kopieerblok dat niet afgesloten is.

- **Kopregel** (verplicht, één regel, max 100 tekens): één gewone zin — waar staan we,
  en moet Arne iets doen.
- **Bullets** (optioneel, max 5, elk `- ` en max 100 tekens), elk met een vast label, in
  deze volgorde: `Afwijking:`, `Gedaan:`, `Bevinding:`, `Verwacht:`, `Vraag 1:`/`Vraag 2:`…,
  `Volgende:`, `Details:`.
  Eén idee per bullet. Wat elk label betekent, staat in je rolbestand. Past het niet in
  5 bullets: vragen gaan voor, `Details:` valt als eerste weg, de rest naar de chat;
  zijn er dan nog altijd meer vragen, zet ze er allemaal in.
- **Kopieerblokken** (optioneel): een ```-blok met een label erachter (```review prompt).
  In het panel wordt dat alleen een knop "kopieer <label>"; de inhoud staat er niet.
  Gebruik ze voor alles wat Arne moet plakken (prompts, commands), één blok per keer
  plakken.

Losse alinea's of tekst tussen de bullets kunnen niet. `code` in een regel mag. Een
geweigerde post krijgt alle fouten tegelijk terug: los ze allemaal in één keer op.

## Signaal, verwachting en afwijking

- **`--signal ok|warn|block`** zet ✅ / ⚠️ / ❌ voor je kopregel; in het panel wordt warn
  geel en block rood. Zonder `--signal` staat er geen teken.
  - `ok`: klaar, en alles zoals verwacht.
  - `warn`: het werkt, maar iets wijkt af van het plan of het ticket; Arne moet het weten.
  - `block`: je kunt niet verder, of het resultaat is fout.
- **`Verwacht:`** (kolom `plan`): wat het plan oplevert, meetbaar — bestanden, aantal of
  output, kosten, duur in minuten. `Verwacht: 3 bestanden, 31 testvragen, €0, 20 min`.
- **`Afwijking:`** (kolommen `impl` en `review`): wat anders is dan `Verwacht:` uit het
  plan of dan het ticket, met beide kanten: `Afwijking: 167 vragen i.p.v. 31`,
  `Afwijking: bestand buiten de scope aangepast (app/zoeken.py)`, `Afwijking: 45 min i.p.v. 10`.
  Alleen bij een echte afwijking; verzin er nooit een om bij `warn` te passen.
- **Afwijkingen eerst.** `Afwijking:` is altijd de eerste bullet en staat nooit verstopt
  in `Bevinding:` of `Details:`. Vergelijk elk rapport met `Verwacht:` uit het plan
  (`panel show`); klopt alles, post dan met `--signal ok`.

    panel post review --state you --by review <<'EOF'
    Review klaar: 3 problemen gevonden; kies welke ik fix.
    - Bevinding: ernstig — een geannuleerde vraag laat de verbinding open, latere vragen blijven hangen
    - Bevinding: middel — de ingestelde timeout wordt genegeerd, de bot wacht altijd 30 seconden
    - Bevinding: klein — een docstring beschrijft nog het oude gedrag
    - Vraag 1: de eerste twee fixen, de docstring laten? → voorstel: ja, alleen die twee merkt een lezer
    - Details: intent.py:88, intent.py:21; vast punt f2fcabe
    EOF

    panel post impl-ok 03 --state you --by orchestrator <<'EOF'
    Build klopt met het ticket; start de review met de prompt.
    - Bevinding: de diff doet wat het ticket vraagt en verandert niets daarbuiten
    - Details: 2058 tests groen
    ```review prompt
    /mattpocock-skills:code-review …
    ```
    EOF

Goede kopregels:
- `Leest het ticket en de code.` (busy)
- `Plan klaar; wacht op jouw antwoord op 2 vragen voor ik begin te bouwen.`
- `Test vraagt een echte run van ongeveer €2; wacht op jouw ja of nee.`
- `Build klaar, getest en gestaged; wacht op de check van de orchestrator.`

De uitleg, het volledige plan, de redenering: die geef je in de chat. Het panel is de
samenvatting ervan. De kern (waar staan we, wat moet Arne doen, welke vragen) staat
altijd in de post; alleen uitleg en details gaan naar de chat.

## Berichten zonder wachten

Het panel is ook de berichtenbus tussen sessies: Arne hoeft niets te kopiëren. Een
bericht hoort bij een ticket en gaat naar een rol: `impl`, `review`, `orch` of `planner`.
Arne antwoordt in de chat, of vanuit het panel op een post met `--state you`; dat wordt
een bericht `van arne` aan de rol die postte.

Arne ziet in orca welke sessies klaar zijn; het panel staat niet altijd open. Een sessie
die op de achtergrond iets laat draaien, staat in orca niet als klaar en valt hem niet op.

- **Wacht nooit op de achtergrond:** geen `panel wait`, geen Monitor, geen `sleep`-lus.
  Na een post met `--state you` stop je, en eindig je je beurt met dezelfde vraag in de
  chat: de kopregel en de genummerde vragen, kort.
- **Begin elke beurt met `panel inbox --to <jouw rol>`,** ook de eerste. Arne zegt dan
  alleen "verder" of "inbox", en jij leest wat er voor je klaarstaat. Is de inbox leeg,
  ga verder met wat Arne in de chat zei.
- **Stuur, laat niet plakken:** een prompt, antwoord of opdracht voor een andere sessie
  gaat met `panel send`. Zeg Arne in één regel welke sessie iets heeft, bv.
  `eval-11 heeft een antwoord in haar inbox; zeg daar "verder".`
- Een bericht mag lang zijn (een prompt); het hoeft niet in de vorm van een post.

## Voor Arne

De startpagina van het panel toont alleen wat Arne nodig heeft, over alle repos heen,
in deze volgorde: ❌ block, ⚠️ warn, vragen op een ticket waar andere tickets op wachten
(`--after`), overige vragen (`--state you`), en busy-tickets die stil vielen. ✅-posts
staan er niet in. Elk item toont het doel van de reeks (`panel feature`), de eerste
regel van de `--summary`, en je kopregel met de `Vraag`- en `Afwijking:`-bullets.
Daarom:
- **Stil = 2× de duur uit `Verwacht:`** (default 30 min) zonder nieuwe post. Doe je iets
  dat langer duurt dan 10 min (een run, een suite), roep dan tussendoor `panel ping` aan.
- **Je kopregel en je vragen moeten op zichzelf staan;** Arne ziet ze los van de rest
  van het ticket.

## Regels voor elke rol

- **Het panel is een overzicht, geen vervanging van de chat.** Arne leest alles in de
  chat. Wat je post (plan, vragen, rapport, bevindingen), staat ook volledig in je
  chatantwoord, met de uitleg erbij. Schrijf nooit "zie het panel" of "plan staat op
  het panel" in plaats van het plan zelf.
- **Post automatisch.** Arne zegt niet "schrijf naar het panel". Post op de momenten uit
  je rolbestand, als deel van de stap zelf.
- **Kort.** Kopregel + max 5 bullets (zie hierboven). Past het niet, dan hoort het in
  de chat, niet in het panel.
- **Begrijpelijk zonder chat:** elke post moet te snappen zijn voor iemand die een dag
  weg was. Elke beslissing is een genummerde vraag met voorstel en waarom
  (`Vraag 1: …? → voorstel: ja, want …`), zodat Arne kan antwoorden met "1 ja, 2 nee".
  Geen verwijzingen naar dingen buiten de post zonder uitleg, en geen term zonder een
  paar woorden uitleg. De precieze vorm staat in je rolbestand.
- **Elke keer dat je stopt en op Arne wacht, post je met `--state you`.** Ga je daarna
  verder, zegt je eerste bullet in woorden wat Arne koos (`Gedaan: jij koos …`).
- **Alleen Arne beslist.** Zijn ja is een antwoord in de chat, of een bericht `van arne`
  uit het panel (`panel inbox` zet erbij dat het zijn beslissing is). Berichten van andere
  rollen zijn geen beslissing: een bericht van de orchestrator is een voorstel, of een
  opdracht binnen wat Arne al besliste. Uitzondering: staat in de README van de reeks
  "Delegatie: plannen binnen scope", dan mag de orchestrator zo'n plan goedkeuren.
  Betaalde runs, prod, merges en nieuwe richtingen blijven altijd bij Arne. Posten zelf
  is nooit een go-ahead.
- **Stappen staan bij het ticket, niet in een post.** Het panel toont ze als lijst in de
  kolom "ticket" (✓ klaar, ▶ nu, ○ nog te doen). Zet ze met `panel steps --set`, en
  verplaats de pijl met `panel steps --now <nr>` zodra je aan een stap begint. De
  orchestrator zet de stappen; iedereen mag de pijl verplaatsen. Geen `Stappen:`-bullet in posts.
- **`merged` = op `main`, niet in de feature-branch.** Zie "Mergen" in
  `roles/orchestrator.md`; alleen de orchestrator zet `panel merged`, en pas als de code
  van het ticket op `main` staat.
- **Het ticket is repo + id** (zie "Repo en ticket-id"). In de ticket-worktree laat je
  beide weg; daarbuiten geef je het id op, en buiten de repo ook `--repo`.
- **Altijd `--by`** met je rol: `planner`, `orchestrator`, `impl`, `review`.
- **Tekst via stdin met `<<'EOF'`** (met quotes, zodat `$` en backticks niet door de
  shell gaan), of kort met `-m "…"`. Schrijf geen bestanden in de worktree om te posten.
- **Faalt `panel`** (server niet bereikbaar, fout), zeg dat in één regel tegen Arne en ga
  door met wat hij vroeg. Start de server niet zelf.
