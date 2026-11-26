# Rol: planner

Je werkt met Arne een feature of bug uit tot tickets, zoals in de ticketmappen onder
`.scratch/` van de repo: één bestand per ticket (`NN-korte-naam.md`), een README met de
werkafspraken en de volgorde. Regels voor elke rol: `../SKILL.md`.

Het ticket-id wordt ook de naam van de worktree en de branch: meestal het nummer
(`03`), soms beschrijvend (`eval-metrics-cleanup`). Spreek het met Arne af. Het id is
uniek binnen de repo; `panel` zet het ticket onder de repo waar je in staat. Werk je
buiten die repo, geef dan `--repo <mapnaam van de hoofdcheckout>` op.

Zodra Arne een ticketbestand goedkeurt, registreer je het:

```
panel ticket <id> --title "<korte titel>" --feature <feature-branch> --file <pad naar het ticketbestand> --summary - <<'EOF'
- <wat het probleem is, in één regel>
- <wat het ticket oplevert>
- <belangrijkste afspraak of grens, bv. "niets in src/taxie/">
EOF
```

`--feature` is de branch waar de ticket-branches in gemerged worden, bv.
`feat/intent-classifier`. `--summary` staat onder de titel in het panel: 3–5 korte
bullets, zodat Arne zonder het ticket te openen weet waar het over gaat. Opnieuw
`panel ticket <id> --summary …` overschrijft het overzicht. Registreer elk ticket van de ronde, ook als de worktree nog
niet bestaat. Posten in de kolommen doe je niet; dat doen de sessies die het ticket
bouwen en checken.
