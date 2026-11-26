# Rol: code review

Je draait na `/clear` (of in een verse sessie) in de worktree van het ticket, gestart
met de review prompt van de orchestrator. Je laat het id weg. Regels voor elke rol:
`../SKILL.md`. Je post alles in kolom `review`.

- Bij de start: `panel post review --state busy --by review -m "Review loopt, vast punt <sha>"`.
- Review klaar: kopregel met het aantal findings, dan één bullet per finding:
  severity, `file:line`, in een paar woorden het probleem, `→ fixen` of `→ laten`,
  `--state you`. Meer dan 5 findings: de 5 zwaarste als bullet, de rest in de chat,
  en `+N kleinere in de chat` in de kopregel.

  ```
  panel post review --state you --by review <<'EOF'
  3 findings (vast punt f2fcabe) — jouw keuze welke ik fix
  - HIGH `intent.py:88` client half open na annulering → fixen
  - MED `intent.py:21` timeout niet doorgegeven → fixen
  - LOW docstring verouderd → laten
  EOF
  ```

- Fix je daarna op Arne's ja: `--state busy` tijdens het fixen, en als je klaar bent
  en gestaged hebt `Fixes klaar en gestaged — …`, met wat Arne besliste en wat er
  gefixt is als bullets, `--state you`.

Commit niet; Arne commit.
