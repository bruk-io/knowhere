import type { On } from 'claude-code'
import { expect, mock, test } from 'claude-code/testing'

import type { TreeNode } from '../types'

// Nothing sits beneath the plugin: each hook here stands for the engine, the
// MCP server and the helper process.
const TOOL = 'mcp__appsdemo__counter'

const TREE: TreeNode = {
  kind: 'box',
  isRow: false,
  children: [
    { kind: 'text', text: 'Counter', isBold: true },
    { kind: 'text', text: 'Count: 3' },
    { kind: 'button', id: 'e1', label: 'Add one' },
  ],
}

const toolUse = (id: string, tool: string) =>
  ({
    plugin: 'mcp-apps-terminal',
    component: 'ToolUse',
    requestId: id,
    surface: 'terminal',
    props: { tool_use_id: id, tool, input: {}, isRunning: false, isErrored: false, isInterrupted: false },
  }) as const

type Setup = { page?: string; tree?: TreeNode }

// Stands in for the engine: the tools, one helper process, and the row the
// engine draws. Returns what the mod sent the helper, and the call's id.
const world = (on: On, { page = '<p>page</p>', tree = TREE }: Setup) => {
  const clock = mock.clock(on)
  const sent: Array<Record<string, unknown>> = []
  const opened: string[][] = []
  const reads = [`${JSON.stringify({ type: 'tree', tree })}\n`]
  const calls: string[] = []

  on('tool.call', (_, e) => {
    calls.push(e.tool_use_id)
    if (e.tool === 'ReadMcpResourceTool') {
      return { result: { contents: page ? [{ uri: 'ui://appsdemo/counter', text: page }] : [] } }
    }
    return { result: { content: [{ type: 'text', text: 'Counter opened at 3.' }] } }
  })
  on('process.open', (_, e) => {
    opened.push([...e.argv])
    return { value: {} }
  })
  on('process.send', (_, e) => {
    sent.push(JSON.parse(e.text))
    return { value: undefined }
  })
  // After the tree the helper stays quiet, as a live page does between events.
  on('process.read', async () => {
    const text = reads.shift()
    if (text) return { value: { stream: 'stdout' as const, text } }
    await clock.sleep(60_000_000)
    return { value: { exit: { code: 0, signal: null } } }
  })
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)
    return <Text>engine row</Text>
  })

  return { clock, sent, opened, calls }
}

test('a call to a bound tool opens its app under the row, and a press reaches the page', async ($, on) => {
  const { clock, sent, opened, calls } = world(on, {})

  await $.tool.call({ tool: TOOL, start: 3 })
  await clock.advance(0)
  const id = calls[0]!

  expect(opened[0]?.slice(0, 2)).toEqual(['node', '--permission'])
  expect(sent[0]).toMatchObject({
    type: 'load',
    html: '<p>page</p>',
    input: { start: 3 },
    result: { content: [{ type: 'text', text: 'Counter opened at 3.' }] },
  })

  const ui = await $.ui.mount(toolUse(id, TOOL))
  expect((await ui.find({ type: 'Text', text: /engine row/ }))?.text).toBe('engine row')
  expect((await ui.find({ type: 'Text', text: /Count: 3/ }))?.text).toBe('Count: 3')

  await ui.press({ key: `${id}:e1` })
  expect(sent.at(-1)).toEqual({ type: 'press', id: 'e1' })
  await ui.unmount()
})

test('an MCP tool with no app is left alone', async ($, on) => {
  const { clock, opened } = world(on, {})

  await $.tool.call({ tool: 'mcp__appsdemo__roll', sides: 6 })
  await clock.advance(0)

  expect(opened).toEqual([])
  const ui = await $.ui.mount(toolUse('t-other', 'mcp__appsdemo__roll'))
  expect(await ui.find({ type: 'Text', text: /Opening|Count/ })).toBeUndefined()
  await ui.unmount()
})

test('a page the server will not give says so on the card', async ($, on) => {
  const { clock, opened, calls } = world(on, { page: '' })

  await $.tool.call({ tool: TOOL })
  await clock.advance(0)

  expect(opened).toEqual([])
  const ui = await $.ui.mount(toolUse(calls[0]!, TOOL))
  expect((await ui.find({ type: 'Text', text: /Could not read/ }))?.text).toBe(
    'Could not read ui://appsdemo/counter from appsdemo.',
  )
  await ui.unmount()
})

test('a folded group holding an app call draws its calls as rows, so the card shows', async ($, on) => {
  const seen: boolean[] = []
  on('ui.render', ($, e) => {
    if (e.component === 'ToolGroup') seen.push(e.props.isExpanded)
    const { Text } = $.ui.resolve(e)
    return <Text>group</Text>
  })
  const group = (tool: string) =>
    ({
      plugin: 'mcp-apps-terminal',
      component: 'ToolGroup',
      requestId: `g-${tool}`,
      surface: 'terminal',
      props: {
        calls: [{ tool_use_id: 't1', tool, input: {}, isRunning: false, isErrored: false, isInterrupted: false }],
        isActive: false,
        isExpanded: false,
      },
    }) as const

  for (const tool of [TOOL, 'Read']) {
    const ui = await $.ui.mount(group(tool))
    await ui.unmount()
  }
  expect(seen).toEqual([true, false])
})

test('a view whose helper is gone, after a reload, says the app stopped', async ($, on) => {
  on('state.get', () => ({ value: { value: { status: 'live', tree: TREE }, version: 1 } }))
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)
    return <Text>engine row</Text>
  })

  const ui = await $.ui.mount(toolUse('t-before-reload', TOOL))
  expect((await ui.find({ type: 'Text', text: /Count: 3/ }))?.text).toBe('Count: 3')
  expect((await ui.find({ type: 'Text', text: /stopped when the mod reloaded/ }))).toBeDefined()
  await ui.unmount()
})
