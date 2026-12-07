---
name: stand
description: Korte stand van de huidige ticketreeks — per ticket de fase, wat er op Arne wacht en de ene volgende actie. Gebruik bij "waar zitten we", "wsup", "update", "wat moet ik nu doen", na een pauze, na compactie of bij het openen van een orchestrator.
---

# Stand — waar zitten we?

Arne werkt aan meerdere dingen tegelijk. Hij wil in tien seconden weten wat er op hem
wacht, niet hoe je daar kwam. Reconstrueer de stand uit de bronnen hieronder, nooit
uit je geheugen van eerder in het gesprek (dat kan na compactie verouderd zijn).

## 1. Verzamel (stil, zonder tussenrapportage)

Draai vanuit de hoofdcheckout of de orchestrator-workspace:

```bash
panel inbox --for arne                      # wat er op Arne wacht, al in de juiste volgorde
panel show                                  # alle tickets, posts per kolom, state busy/you/done
git fetch -q origin && git log --oneline origin/main -5
git worktree list
git branch --merged origin/main
```

Lees daarnaast de README van de ticketmap van de reeks
(`.scratch/agent-as-a-service/<reeks>/README.md`) voor de ticketlijst en volgorde.
Zijn er ticket-sessies actief, dan mag je ze met ListAgents opzoeken; stuur ze geen
berichten tenzij Arne erom vraagt.

## 2. Bepaal per ticket de fase

Volgorde: plan → impl → impl-ok → review → review-ok → commit → gemerged.
- De fase is de meest rechtse kolom met een post.
- **Wacht op Arne** als de laatste post in die kolom state `you` heeft.
- **Bezig** bij `busy`; **klaar** als de branch in `git branch --merged origin/main` staat.
- Tegenstrijdigheid (panel zegt review, git zegt al gemerged)? Vermeld het in één regel.

## 3. Antwoord — exact dit formaat, max 10 regels

```
**Kort:** <één zin: hoe ver staat de reeks>

| ticket | fase | wacht op |
|---|---|---|
| 24-01 | review-ok | Arne: commit |
| 24-02 | impl | sessie (bezig) |

**Jij moet nu:** <één concrete actie; als het een commando is, het commando erbij>
```

## Regels

- Geen uitleg, geen geschiedenis, geen jargon zonder uitleg. Details alleen als Arne erom vraagt.
- Precies één actie onder "Jij moet nu": het eerste item van `panel inbox --for arne`
  (❌ en ⚠️ eerst, dan wat andere tickets deblokkeert). Reconstrueer die volgorde niet
  zelf; de rest gaat in de tabel.
- Commando's met absolute paden, zonder variabelen uit eerdere blokken.
- Niets wijzigen: deze skill leest alleen.
