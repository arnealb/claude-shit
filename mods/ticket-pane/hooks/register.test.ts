import { expect, test } from 'claude-code/testing'

import { ticketKey, toView } from './register'

test('ticketKey: worktree gives repo/id, main checkout gives null', () => {
  const porcelain = 'worktree /Users/a/repo/genai-taxie\nHEAD abc\n\nworktree /Users/a/orca/workspaces/genai-taxie/23-04\n'
  expect(ticketKey(porcelain, '/Users/a/orca/workspaces/genai-taxie/23-04')).toBe('genai-taxie/23-04')
  expect(ticketKey(porcelain, '/Users/a/repo/genai-taxie')).toBe(null)
})

test('toView: newest post in full, last post per column in column order', () => {
  const v = toView({
    repo: 'genai-taxie',
    id: '23-04',
    title: 'git_commit-tag',
    cols: {
      impl: [{ state: 'busy', text: 'Bouwt test-first', bullets: ['- a'], ts: 30 }],
      plan: [
        { state: 'you', text: 'Plan klaar', ts: 10 },
        { state: 'done', text: 'Arne: ja', ts: 20 },
      ],
    },
  })
  expect(v.latest?.text).toBe('Bouwt test-first')
  expect(v.perColumn.map(p => `${p.col}:${p.text}`)).toEqual(['plan:Arne: ja', 'impl:Bouwt test-first'])
})
