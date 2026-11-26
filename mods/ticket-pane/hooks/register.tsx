import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Post, TicketView } from '../types'

const PANE = 'ticket'
const PANEL_URL = 'http://127.0.0.1:7777/api/state'
const COLUMNS = ['plan', 'impl', 'impl-ok', 'review', 'review-ok', 'commit']
const STATE_COLOR: Record<string, string> = { busy: 'blue', you: 'yellow', done: 'gray' }

const view = atom({ plugin: 'ticket-pane', key: 'view' } as const, null)
const error = atom({ plugin: 'ticket-pane', key: 'error' } as const, null)

type RawPost = { state: string; text: string; bullets?: string[]; ts: number }
type RawTicket = { repo: string; id: string; title?: string; cols: Record<string, RawPost[]> }

/** The panel's ticket as the pane shows it: the newest post in full, the last one per column. */
export function toView(ticket: RawTicket): TicketView {
  const perColumn: Post[] = []
  for (const col of COLUMNS) {
    const posts = ticket.cols[col] ?? []
    const last = posts[posts.length - 1]
    if (last) {
      perColumn.push({ col, state: last.state, text: last.text, bullets: last.bullets ?? [], ts: last.ts })
    }
  }
  const latest = perColumn.reduce<Post | null>((a, p) => (a === null || p.ts > a.ts ? p : a), null)

  return { key: `${ticket.repo}/${ticket.id}`, title: ticket.title ?? '', latest, perColumn }
}

/** repo + id the way `panel` finds them: main checkout's folder name, worktree's folder name. */
export function ticketKey(porcelain: string, top: string): string | null {
  const main = porcelain.split('\n')[0]?.replace(/^worktree /, '').trim()
  if (!main || !top || main === top) {
    return null
  }
  const name = (path: string) => path.split('/').filter(Boolean).pop()

  return `${name(main)}/${name(top)}`
}

let key: string | null = null
let opened = false

async function poll($: EngineInterface) {
  if (key === null) {
    return
  }
  try {
    const res = await $.http.fetch(PANEL_URL)
    const raw = JSON.parse(res.text) as { tickets: Record<string, RawTicket> }
    const ticket = raw.tickets[key]
    const next = ticket ? toView(ticket) : null
    const now = await read($, view)
    if (JSON.stringify(now) !== JSON.stringify(next)) {
      await update($, view, () => next)
    }
    if ((await read($, error)) !== null) {
      await update($, error, () => null)
    }
    $.ui.status(next?.latest ? `${key.split('/')[1]} · ${next.latest.col} · ${next.latest.state}` : undefined)
    if (next && !opened) {
      opened = true
      void $.ui.open({ id: PANE, title: key })
    }
  } catch {
    if ((await read($, error)) === null) {
      await update($, error, () => 'panel niet bereikbaar op :7777')
    }
  }
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'ticket', description: 'Toon het panel van dit ticket rechts' })
    const [top, list] = await Promise.all([
      $.process.run(['git', 'rev-parse', '--show-toplevel']),
      $.process.run(['git', 'worktree', 'list', '--porcelain']),
    ])
    key = top.exitCode === 0 && list.exitCode === 0 ? ticketKey(list.stdout, top.stdout.trim()) : null
    await poll($)
    $.clock.every(3000, () => void poll($))

    return next(e)
  })

  on('command.run', { command: 'ticket' }, async $ => {
    if (key === null) {
      return { text: 'Geen ticket-worktree: deze sessie staat in de hoofdcheckout of buiten git.' }
    }
    opened = true
    await $.ui.open({ id: PANE, title: key })

    return { text: `Paneel voor ${key} geopend.` }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)
    const v = await read($, view)
    const err = await read($, error)

    if (v === null) {
      return (
        <Box flexDirection="column">
          <Text dimColor>{err ?? `${key ?? 'Dit ticket'} staat (nog) niet in het panel.`}</Text>
        </Box>
      )
    }

    return (
      <Box flexDirection="column">
        <Text bold>{v.key}{v.title ? ` — ${v.title}` : ''}</Text>
        {err && <Text color="red">{err}</Text>}
        {v.latest === null && <Text dimColor>Nog geen posts.</Text>}
        {v.latest && (
          <Box flexDirection="column" marginTop={1}>
            <Text color={STATE_COLOR[v.latest.state] ?? 'white'}>
              {v.latest.col} · {v.latest.state}
            </Text>
            <Text bold>{v.latest.text}</Text>
            {v.latest.bullets.map(b => (
              <Text>- {b}</Text>
            ))}
          </Box>
        )}
        {v.perColumn.length > 1 && (
          <Box flexDirection="column" marginTop={1}>
            <Text dimColor>Per kolom</Text>
            {v.perColumn.map(p => (
              <Text wrap="truncate-end">
                <Text color={STATE_COLOR[p.state] ?? 'white'}>{p.col.padEnd(9)}</Text> {p.text}
              </Text>
            ))}
          </Box>
        )}
      </Box>
    )
  })
}
