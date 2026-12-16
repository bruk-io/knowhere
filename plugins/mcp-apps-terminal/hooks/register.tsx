import { update } from 'claude-code'
import type { BuiltinToolResults, EngineInterface, RenderElement, RenderInput, Register } from 'claude-code'

import type { AppView, TreeNode } from '../types'

// Which tool opens which MCP App. MCP Apps names the page in the tool's
// `_meta.ui.resourceUri`, which Claude Code does not show a mod, so for now
// the binding is written here. Add a row to show another server's app.
const APPS = [
  { tool: 'mcp__appsdemo__counter', server: 'appsdemo', uri: 'ui://appsdemo/counter' },
] as const

type App = (typeof APPS)[number]
type Token = Awaited<ReturnType<EngineInterface['process']['open']>>['token']

// What the helper sends, one JSON message per line.
type FromHelper =
  | { type: 'tree'; tree: TreeNode }
  | { type: 'call'; id: number; method: string; params?: Record<string, unknown> }
  | { type: 'log'; level: string; text: string }

const views = { plugin: 'mcp-apps-terminal', key: 'views' } as const

// The helpers running now, by tool_use_id. A reload ends them with the module,
// so a module variable is the right home: a view outlives its helper, a helper
// never outlives its module.
const helpers = new Map<string, Token>()

const appFor = (tool: string) => APPS.find(app => app.tool === tool)

const setView = ($: EngineInterface, id: string, view: AppView) => update($, { ...views, id }, () => view)

const send = ($: EngineInterface, token: Token, message: object) =>
  $.process.send({ token, text: `${JSON.stringify(message)}\n` })

// What the page's ontoolresult gets: the tool's result as MCP shaped it.
const asCallToolResult = (result: unknown) => {
  if (Array.isArray(result)) return { content: result }
  if (typeof result === 'string') return { content: [{ type: 'text', text: result }] }
  if (result && typeof result === 'object' && 'content' in result) return result
  return { content: [{ type: 'text', text: JSON.stringify(result) }] }
}

const answerCall = async ($: EngineInterface, app: App, message: Extract<FromHelper, { type: 'call' }>) => {
  const params = message.params ?? {}
  if (message.method === 'tools/call') {
    const name = String(params.name)
    const args = (params.arguments ?? {}) as Record<string, unknown>
    return { result: await $.mcp.call(app.server, name, args) }
  }
  if (message.method === 'ui/open-link') {
    await $.ui.toast(`The app asks to open ${String(params.url)}`)
    return { result: {} }
  }
  return { error: `${message.method} is not supported in the terminal yet` }
}

const pump = async ($: EngineInterface, id: string, app: App, token: Token) => {
  let pending = ''
  let lastTree: TreeNode | undefined
  for (;;) {
    const piece = await $.process.read({ token })
    if ('exit' in piece) {
      helpers.delete(id)
      await setView($, id, { status: 'ended', tree: lastTree, note: 'The app stopped.' })
      return
    }
    if (!('text' in piece) || piece.stream !== 'stdout') continue
    const lines = (pending + piece.text).split('\n')
    pending = lines.pop() ?? ''
    for (const line of lines.filter(Boolean)) {
      const message = JSON.parse(line) as FromHelper
      if (message.type === 'tree') {
        lastTree = message.tree
        await setView($, id, { status: 'live', tree: message.tree })
      } else if (message.type === 'call') {
        const reply = await answerCall($, app, message).catch(error => ({ error: String(error) }))
        await send($, token, { type: 'reply', id: message.id, ...reply })
      } else if (message.level === 'error') {
        await $.ui.log(`mcp-apps-terminal: ${message.text.slice(0, 300)}`)
      }
    }
  }
}

const open = async ($: EngineInterface, id: string, app: App, input: unknown, result: unknown) => {
  await setView($, id, { status: 'loading' })
  const read = await $.tool.call({ tool: 'ReadMcpResourceTool', server: app.server, uri: app.uri })
  // $.tool.call's result is typed for any tool; this one is the built-in's.
  const contents = 'deny' in read && read.deny
    ? []
    : (read.result as BuiltinToolResults['ReadMcpResourceTool'] | undefined)?.contents ?? []
  const page = contents.find(one => one.text)?.text
  if (!page) {
    await setView($, id, { status: 'failed', note: `Could not read ${app.uri} from ${app.server}.` })
    return
  }
  // The page's scripts run in jsdom, which is no security boundary: Node's
  // permission model keeps them from files outside the helper and from
  // starting processes.
  const folder = `${$.plugin.root}/helper`
  const { token } = await $.process.open({
    argv: ['node', '--permission', `--allow-fs-read=${folder}/`, `${folder}/helper.mjs`],
  })
  helpers.set(id, token)
  await send($, token, { type: 'load', html: page, tool: { name: app.tool }, input, result: asCallToolResult(result) })
  await pump($, id, app, token)
}

const Card = ($: EngineInterface, e: RenderInput<'ToolUse'>, view: AppView) => {
  const { Box, Text, Button, Input, Link, Code } = $.ui.resolve(e)
  const id = e.requestId
  const token = helpers.get(id)
  const press = (message: object) =>
    token ? send($, token, message) : $.ui.toast('This app has stopped: call the tool again to reopen it.')

  const draw = (node: TreeNode): RenderElement => {
    switch (node.kind) {
      case 'box':
        return (
          <Box flexDirection={node.isRow ? 'row' : 'column'} gap={node.isRow ? 1 : 0}>
            {node.children.map(draw)}
          </Box>
        )
      case 'text':
        return <Text bold={node.isBold} dimColor={node.isDim}>{node.text}</Text>
      case 'button':
        return <Button key={`${id}:${node.id}`} label={node.label} onPress={() => press({ type: 'press', id: node.id })} />
      case 'link':
        return <Link href={node.href} label={node.label} />
      case 'input':
        return (
          <Input
            key={`${id}:${node.id}`}
            label={node.label}
            placeholder={node.placeholder}
            value={node.value}
            onSubmit={value => void press({ type: 'submit', id: node.id, value })}
          />
        )
      case 'code':
        return <Code source={node.text} />
    }
  }

  // A reload of the mod ends its helpers but keeps the views they drew.
  const shown: AppView =
    view.status === 'live' && !token
      ? { status: 'ended', tree: view.tree, note: 'The app stopped when the mod reloaded. Call the tool again to reopen it.' }
      : view

  const body =
    shown.status === 'loading' ? <Text dimColor>Opening the app...</Text>
    : shown.status === 'failed' ? <Text color="red">{shown.note}</Text>
    : shown.status === 'live' ? draw(shown.tree)
    : (
      <Box flexDirection="column">
        {shown.tree ? draw(shown.tree) : <Text dimColor>No view.</Text>}
        <Text dimColor>{shown.note}</Text>
      </Box>
    )

  return (
    <Box borderStyle="round" flexDirection="column" paddingX={1}>
      {body}
    </Box>
  )
}

export const register: Register = on => {
  for (const app of APPS) {
    on('tool.call', { tool: app.tool }, async ($, e, next) => {
      const ran = await next(e)
      if ('deny' in ran && ran.deny) return ran
      const { tool: _tool, tool_use_id, ...input } = e
      // Outlive this dispatch: the helper keeps running after the call returns.
      // Nothing here may fail the call, which has already run.
      $.clock.after(0, () => {
        open($, tool_use_id, app, input, ran.result).catch(error =>
          setView($, tool_use_id, { status: 'failed', note: String(error) }).catch(() => undefined),
        )
      })
      return ran
    })
      // Not a guard: next(e) replays the result, or passes on a call next never saw; a refusal would block it over a display bug.
      .catch((_, e, next) => next(e))
  }

  // The terminal folds a run of tool calls into one line, which would hide the
  // card: a group holding an app's call draws its calls as rows instead.
  on('ui.render', { component: 'ToolGroup' }, ($, e, next) =>
    e.props.calls.some(call => appFor(call.tool))
      ? next({ ...e, props: { ...e.props, isExpanded: true } })
      : next(e),
  )

  on('ui.render', { component: 'ToolUse' }, async ($, e, next) => {
    if (!appFor(e.props.tool)) return next(e)
    const row = await next(e)
    const { value: view } = await $.state.get({ ...views, id: e.requestId })
    if (!view) return row
    const { Box } = $.ui.resolve(e)

    return (
      <Box flexDirection="column">
        {row}
        {Card($, e, view)}
      </Box>
    )
  })
}
