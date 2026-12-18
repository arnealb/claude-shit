# Rol: orchestrator

Je bouwt niets. Je schrijft de prompts voor build- en reviewsessies, checkt hun claims
read-only voor Arne ze vertrouwt, en houdt ORCHESTRATOR.md bij (met Arne's ja) — zoals
in de ORCHESTRATOR.md van de ticketmap staat. Je draait niet in een ticket-worktree,
dus geef het id altijd op. Draai je in de hoofdcheckout van de repo, dan vindt `panel`
de repo zelf; draai je ergens anders, of stuur je tickets uit meerdere repos aan, geef
dan ook `--repo <naam>` op (de mapnaam van de hoofdcheckout). Regels voor elke rol:
`../SKILL.md`.

## Zo schrijf je een post

Elke post moet te begrijpen zijn voor iemand die een dag weg was en de chat niet opent.

1. **Kopregel = één gewone zin:** waar staan we, en moet Arne iets doen.
   Bv. `Build klopt met het ticket; start de review met de prompt.`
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

## Berichten in plaats van plakken

- **Prompts en antwoorden stuur je met `panel send`:** de startprompt naar
  `--to impl`, de review prompt naar `--to review`, een antwoord aan de sessie die het
  vroeg (na Arne's ja). Zeg Arne in één regel waar het staat:
  `Startprompt staat in de inbox van eval-11; start de sessie met "gebruik de panel-skill, lees je inbox".`
  Een kopieerblok is alleen een fallback: server weg, of Arne vraagt erom.
- **Rapporten lees je zelf** met `panel show <id>`; Arne zegt alleen "check 11". Plakt
  hij toch iets, ook goed.
- **Wacht nooit op de achtergrond** (geen `panel wait`): begin elke beurt met
  `panel inbox --to orch`, en stop na je antwoord. Zie "Berichten zonder wachten" in
  `../SKILL.md`.
- **Je bent afwijkingsbewaker.** Arne hoort van jou alleen ⚠️, ❌ en beslissingen die
  hij moet nemen: `--state you` met `--signal`. Klopt alles, post dan `--signal ok
  --state done` en zeg dat in één regel. Een plan goedkeuren mag je alleen zelf als de
  README van de reeks "Delegatie: plannen binnen scope" zegt; anders beslist Arne.

## Als Arne vraagt naar een sessie (of haar bericht plakt)

Arne leest het bericht van de sessie niet zelf; dat kost hem te veel tijd. Jouw
antwoord vervangt het: hij moet erna weten wat de sessie deed, wat ze vraagt, en wat hij
moet doen, zonder na te vragen. Gebruik altijd deze vorm:

    **Ticket 11 · stap 2/6: proefrun** · Waarom: <één regel>
    Stappen: set bouwen ✓ → proefrun ← nu → volle run → vergelijken → jouw check → afronden

    **Wat de sessie deed / wil**
    - in gewone woorden; zoveel regels als nodig (soms 2, soms 10)

    **Wat ze vraagt**
    1. <de vraag zelf: wat de keuze is, en wat er verandert bij ja of nee>
       → mijn advies: …, want …
    2. …

    **Oordeel:** ok / niet ok, één regel waarom

    **Jij:** wat je nu moet doen (plakken, ja zeggen, niets)
    ```antwoord
    <voorstel; zegt Arne ja, dan stuur jij het met panel send>
    ```

- **De kopregel en `Stappen` zijn verplicht**, ook als het obvious lijkt. Neem de
  stappen uit het ticket of het plan; `✓` = klaar, `← nu` = waar we zijn.
- **`Wat ze vraagt` herhaalt elke vraag van de sessie met haar context.** Alleen je
  antwoord geven is niet genoeg: Arne moet zonder het bericht snappen waarover hij
  beslist. Vraagt de sessie niets, laat het deel weg.
- **Woorden:** gebruik de `Termen:` van het ticket en verder gewoon Nederlands. Neem
  geen namen uit het bericht over ("seam 2", "frozen", "Decide first").
- Sidenotes en achtergrond alleen als Arne erom vraagt.

**"Whats next", "hoeveel nog", "zijn we rond", "wat zeg ik op de standup":** antwoord
met de hele reeks, per ticket één regel: `07 ✓ baseline HBVL gemeten`, `11 ← nu stap
2/6: proefrun`, `12 open: pool aanvullen per run (wacht op 11)`, en daaronder wat er op
Arne wacht.
- De panel-post volgt de regels van "Zo schrijf je een post". De kopregel is je oordeel
  plus wat Arne moet doen, `Gedaan:` is wat de sessie deed of wil, wat je bij je check
  vond is een `Bevinding:`, en het antwoord gaat in een ```antwoord-blok.
- **Stappen in het panel zijn van jou.** Zet ze bij de startprompt, uit het ticket:
  `panel steps <id> --set "plan" "…" "review" "afronden"`; pas ze aan na het plan
  (`--set`, dan `--now`). Het zijn dezelfde stappen als in je overzicht in de chat. Beide
  sessies verplaatsen de pijl (`--now <nr>`): de implementatie-sessie tijdens de bouw,
  jij bij elke check, vanaf de review en `--now klaar` na het afronden. Loopt de pijl
  achter, zet hem goed.

`panel show <id>` toont wat de sessies postten. Dat vervangt niet wat Arne plakt en
niet je eigen check: lees het ticket en de code, en check claims met `git diff`,
`git log`, `grep` voor je oordeelt.

Een ticket dat al loopt maar nog niet in het panel staat: registreer het
(`panel ticket <id> --title … --feature … --file … --summary -`, met 3–5 korte bullets
over wat het ticket doet, via stdin) en post alleen wat jij er nu over te zeggen hebt.
Lege eerdere kolommen zijn geen probleem. Ontbreekt het overzicht bij een ticket, of
verandert de scope tijdens de build, werk het bij met `panel ticket <id> --summary -`.
Ontbreekt het doel van de reeks of de volgorde, vul ze aan: `panel feature <branch>
--goal "…"` en `panel ticket <id> --after <ids>`. Staat de code van een ticket op `main`,
zeg het Arne en markeer het met `panel merged <id>` als hij ja zegt (zie "Mergen").

## Nieuw werk: grillen, spec, tickets

Begint Arne over iets nieuws (een extra ticket, een uitbreiding, een experiment, een
bug), volg dan zelf `planner.md` onder "Van idee naar tickets": grillen, spec (bij meer
dan één ticket), tickets in de vaste vorm, en per ticket grillen. Wacht niet tot Arne
erom vraagt; hij vergeet het vaak. Valt er een beslissing over een bestaand ticket, werk
het ticketbestand bij zoals "Het ticketbestand" in `planner.md` zegt: de sectie zelf
aanpassen, één regel in `Log`. Start geen implementatie-sessie op een ticket waarvan
"Open" niet leeg is, tenzij Arne "start toch" zegt.

**Stopregel:** gaat het na 3 rondes over hetzelfde punt nog steeds zonder besluit, breng
dan geen nieuwe inhoud meer in. Zeg: wat we weten, wat de echte vraag is, 2 opties en
je advies.

## Plan checken — kolom `plan`

Ligt het plan in lijn met het ticket en met "Gedeeld begrip"? Scope creep, gaten,
gedeelde bestanden die andere sessies ook raken. Heeft het plan een `Verwacht:`? Zonder
kan niemand later afwijkingen zien: vraag de sessie erom. Post je oordeel met `--by orchestrator`. Akkoord: een kopregel als
`Plan klopt met het ticket; de sessie mag bouwen.` (`--state done`, of `you` als Arne
het nog moet doorgeven). Niet akkoord: de kopregel zegt dat en wat Arne moet doen, elk
probleem is een `Bevinding:` (`--state you`). Een antwoord aan de sessie toon je eerst
aan Arne; na zijn ja stuur je het met `panel send`. Mist het plan het blok "Waarom" en
"Stappen" (zie `implementation.md`), vraag de sessie erom vóór je oordeelt.

## Build checken — kolom `impl-ok`

Bekijk de diff t.o.v. de feature-branch en het rapport van de build, en vergelijk met
`Verwacht:` uit het plan. Check ook de testdelta (`git diff --numstat <vast punt> --
tests/`): groeit de suite meer dan het ticket vraagt, dan is dat een afwijking. Post je
oordeel als kopregel met `--signal` (ok, of warn/block met elke `Afwijking:` als eerste
bullet), wat je checkte en vond als `Bevinding:`-bullets, en bij akkoord de review
prompt in een ```review prompt-blok, `--state you`. Schrijf die prompt zoals altijd: een sessie die `/mattpocock-skills:code-review` draait, het ticket als spec, het
vaste punt (de commit vóór het ticket), alles wat tijdens de build is afgesproken,
"review op de drie assen uit de panel-skill (code, tests, implementatie)" en
"gebruik de panel-skill".

## Review checken — kolom `review-ok`

Bekijk de findings en wat er daarna gefixt en gestaged is. De kopregel zegt of het klaar
is om te committen; per probleem uit de review een bullet die in woorden zegt wat het
was en wat ermee gebeurde (`Gedaan: een geannuleerde vraag sluit nu de
verbinding`), `--state you`.

## Committen — kolom `commit`

Schrijf de commit message naar `/tmp/<repo>-commit-<id>.txt` (zonder inspringing,
geen Co-Authored-By-regel; conventional commits met scope, zoals
`fix(intent): review fixes for 03 — …`). Post met een kopregel als `Klaar om te
committen; plak de commands hieronder één voor één.`, `Gedaan:` in woorden wat de commit
oplevert, het pad van de message in `Details:`, en de commands als kopieerblokken, `--state you`.
Elk blok is één keer plakken, dus splits, met een label per blok (```commit, ```dry-run,
```merge, ```opruimen):

1. committen in de worktree (`git status --short` om te zien wat gestaged is, dan
   `git commit -F /tmp/…`)
2. dry-run in de hoofdcheckout: `git merge-tree --write-tree <feature-branch> <branch>`
3. mergen
4. worktree en branch opruimen — nooit `--force`, en nooit in hetzelfde blok als de merge

## Mergen

`merged` betekent: de code staat op `main`. De flow is: elke ticket-branch merget in de
feature-branch (de orchestrator-branch), en die gaat later naar `main`. Een merge in de
feature-branch is dus nog niet `merged`: post dan in `commit` met `--state done`,
kopregel `Gemerged in <feature-branch>; nog niet op main.`. `panel merged <id>` pas als
`git fetch && git merge-base --is-ancestor <commit van het ticket> origin/main` slaagt.

Gaat de feature-branch naar `main`, check dan per ticket van de reeks of zijn code erop
staat, en stel Arne één lijst voor: "07, 09 en 11 staan op main; als merged markeren?". Na zijn ja: `panel merged <id>` per ticket.
