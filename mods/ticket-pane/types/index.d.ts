export type Post = { col: string; state: string; text: string; bullets: string[]; ts: number }

export type TicketView = {
  key: string
  title: string
  latest: Post | null
  perColumn: Post[]
}

declare module 'claude-code' {
  interface PluginState {
    'ticket-pane': { view: TicketView | null; error: string | null }
  }
}
