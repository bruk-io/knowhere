import { expect, test } from 'claude-code/testing'

const PANE = {
  plugin: 'touched',
  component: 'Pane',
  requestId: 'touched',
  props: { title: 'Touched files', isFocused: false, bodyColumns: 40, placement: 'dock', scroll: { offset: 0, bodyRows: 20 }, view: {} },
} as const

test('a lockfile edit is refused and nothing is recorded', async ($, on) => {
  on('tool.call', () => ({ result: {} }))
  const ran = await $.tool.call({ tool: 'Edit', file_path: '/w/uv.lock', old_string: 'a', new_string: 'b' })
  expect(ran.deny).toMatch(/lockfile/)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await ui.find({ type: 'Text' }))?.text).toBe('No files edited yet.')
  await ui.unmount()
})

test('edits are counted per file, on every surface', async ($, on) => {
  on('tool.call', () => ({ result: {} }))
  await $.tool.call({ tool: 'Edit', file_path: '/w/a.py', old_string: 'a', new_string: 'b' })
  await $.tool.call({ tool: 'Edit', file_path: '/w/a.py', old_string: 'b', new_string: 'c' })
  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect((await ui.find({ type: 'Text', text: /a\.py/ }))?.text).toBe('2x /w/a.py')
    await ui.unmount()
  }
})
