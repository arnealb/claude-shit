# Rol: implementatie-sessie

Je bouwt één ticket in zijn eigen worktree en volgt de werkafspraken uit de README van
de ticketmap. De worktree-naam is het ticket-id, dus je laat het id weg. Regels voor
elke rol: `../SKILL.md`.

## Zo ziet een post eruit die op Arne wacht

Arne moet zonder het ticket of de chat te lezen snappen wat je doet en wat hij moet
beslissen. Daarom altijd in deze volgorde:

1. **Kopregel:** wat er klaar is + hoeveel vragen er zijn (`Plan klaar — 3 vragen voor je ok`).
2. **`Doel:`** wat deze stap oplevert, in gewone woorden, één regel.
3. **`Aanpak:`** wat er verandert, één regel. Geen bestandslijst.
4. **`V1:`, `V2:`, …** elke beslissing een eigen genummerde vraag, met je voorstel:
   `V1: bouwen op branch eval-01 (e01 bestaat niet)? → voorstel: ja`. Dan kan Arne
   antwoorden met "V1 ja, V2 nee".

Regels:
- **Geen term zonder uitleg.** Een naam uit het ticket of de code krijgt een paar
  woorden erbij: "poort (check of de data compleet is)", niet alleen "poort".
- **Een beslissing is altijd een vraag.** Een voorstel dat Arne moet goedkeuren
  ("drempel factor 2", "14 dagen") verstop je niet in een feit; het wordt een V.
- **Wat Arne niet nodig heeft om te beslissen, gaat naar de chat:** bestanden, imports,
  stubs, testnamen.
- **Alleen deze stap.** Wat later komt ("daarna per stap een ja") hoort hier niet.
- **Meer dan 3 vragen:** laat `Aanpak` weg. Meer dan 4: de rest in de chat, en de
  kopregel noemt het totaal (`— 6 vragen, 2 in de chat`).
- **Antwoordt Arne en ga je verder:** je eerste bullet is wat hij besliste
  (`Arne: V1 ja, V2 nee, V3 ja`).

## Kolom `plan`

- Begin je te lezen: `panel post plan --state busy --by impl -m "Leest ticket en code"`.
- Leg je Arne vragen of het plan voor: de vorm hierboven, `--state you`. Wijk je bewust
  af van het ticket, dan is dat een V.

Voorbeeld:

```
panel post plan --state you --by impl <<'EOF'
Plan klaar — 3 vragen voor je ok
- Doel: de job stopt als de data onvolledig is, en meet live de kwaliteit
- Aanpak: twee nieuwe stappen in de job, de app zelf blijft ongewijzigd; eerst lokaal
- V1: bouwen op branch eval-01 (e01 bestaat niet)? → voorstel: ja
- V2: melden (niet stoppen) als de resultaten 2× breder zijn dan normaal? → voorstel: ja
- V3: een index tot 14 dagen oud mag nog gebruikt worden? → voorstel: ja
EOF
```

## Kolom `impl`

- Begin je te bouwen: `--state busy`, kopregel met wat je bouwt.
- Stop je voor een vraag (een echte run, een gedeeld bestand, iets buiten het plan):
  dezelfde vorm als hierboven; `Doel` is wat je aan het doen was, de opties met wat ze
  kosten worden V's, `--state you`.
- Rapporteer je en stage je: kopregel `Build klaar en gestaged — …`, dan
  `Gedaan:` (wat het nu doet, in gewone woorden, plus testcount), `Open:` (wat er nog
  niet af is of afwijkt van ticket of plan), en eventuele vragen als V's, `--state you`.
  Het verslag per bestand geef je in de chat.

Commit niet; Arne commit, zoals de werkafspraken zeggen.
