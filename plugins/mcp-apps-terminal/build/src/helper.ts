// The mod's helper: hosts one MCP App page in jsdom and speaks the MCP Apps
// host protocol to it, standing in for the iframe a browser host would use.
//
// Pipes, one JSON message per line:
//   mod -> helper: load, press, submit, reply
//   helper -> mod: tree, call, log
import { createInterface } from 'node:readline'
import { JSDOM, VirtualConsole } from 'jsdom'

import { makeIds, snapshot } from './tree'

type FromMod =
  | { type: 'load'; html: string; tool: { name: string }; input: Record<string, unknown>; result?: unknown }
  | { type: 'press'; id: string }
  | { type: 'submit'; id: string; value: string }
  | { type: 'reply'; id: number; result?: unknown; error?: string }

type JsonRpc = { jsonrpc: '2.0'; id?: number | string; method?: string; params?: any; result?: unknown; error?: unknown }

const PROTOCOL_VERSION = '2026-01-26'
const FORWARDED = new Set(['tools/call', 'ui/open-link', 'ui/message'])

const toMod = (message: object) => process.stdout.write(`${JSON.stringify(message)}\n`)
const log = (level: string, text: string) => toMod({ type: 'log', level, text })

// jsdom runs no module scripts. A single-file MCP App is one inline module with
// nothing to import, so run it as an async classic script after the parse, as
// a module would run.
const classicScripts = (html: string) => {
  const parsed = new JSDOM(html)
  for (const script of Array.from(parsed.window.document.querySelectorAll('script[type="module"]'))) {
    if (script.getAttribute('src')) {
      log('warn', `module script ${script.getAttribute('src')} not loaded: only inline scripts run`)
      script.remove()
      continue
    }
    const body = script.textContent ?? ''
    script.removeAttribute('type')
    script.textContent =
      `(() => { const run = async () => {\n${body}\n}; const go = () => run().catch(e => console.error(e));` +
      ` document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', go) : go() })()`
  }
  return parsed.serialize()
}

const host = () => {
  let dom: JSDOM | undefined
  let load: Extract<FromMod, { type: 'load' }> | undefined
  const ids = makeIds()
  const waiting = new Map<number, (message: JsonRpc) => void>()
  let nextCall = 0
  let lastTree = ''
  let pending: ReturnType<typeof setTimeout> | undefined

  const report = () => {
    if (!dom) return
    const tree = JSON.stringify(snapshot(dom.window.document, ids))
    if (tree === lastTree) return
    lastTree = tree
    process.stdout.write(`{"type":"tree","tree":${tree}}\n`)
  }
  const reportSoon = () => {
    clearTimeout(pending)
    pending = setTimeout(report, 20)
  }

  // The page's window.parent: what it posts reaches the host here.
  const parent = { postMessage: (message: JsonRpc) => setTimeout(() => fromView(message), 0) }

  const toView = (message: JsonRpc) =>
    setTimeout(() => {
      if (!dom) return
      const event = new dom.window.MessageEvent('message', { data: message })
      // The SDK's transport checks event.source against window.parent.
      Object.defineProperty(event, 'source', { value: parent })
      dom.window.dispatchEvent(event)
    }, 0)

  const respond = (id: number | string, result: unknown) => toView({ jsonrpc: '2.0', id, result })
  const fail = (id: number | string, code: number, message: string) =>
    toView({ jsonrpc: '2.0', id, error: { code, message } })

  const forward = (message: JsonRpc) => {
    const id = (nextCall += 1)
    waiting.set(id, reply => {
      if (reply.error) fail(message.id!, -32000, String(reply.error))
      else respond(message.id!, reply.result)
    })
    toMod({ type: 'call', id, method: message.method, params: message.params })
  }

  const fromView = (message: JsonRpc) => {
    const { id, method, params } = message
    if (method === undefined) return
    if (id === undefined) {
      if (method === 'ui/notifications/initialized' && load) {
        toView({ jsonrpc: '2.0', method: 'ui/notifications/tool-input', params: { arguments: load.input } })
        if (load.result) toView({ jsonrpc: '2.0', method: 'ui/notifications/tool-result', params: load.result })
      } else if (method === 'notifications/message') {
        log(params?.level ?? 'info', JSON.stringify(params?.data))
      }
      return
    }
    if (method === 'ui/initialize') {
      respond(id, {
        protocolVersion: PROTOCOL_VERSION,
        hostInfo: { name: 'claude-code-terminal-mod', version: '0.1.0' },
        hostCapabilities: { serverTools: {}, openLinks: {}, logging: {} },
        hostContext: {
          toolInfo: { tool: { name: load?.tool.name ?? 'unknown', inputSchema: { type: 'object' } } },
          theme: 'dark',
          displayMode: 'inline',
          availableDisplayModes: ['inline'],
          platform: 'desktop',
        },
      })
    } else if (method === 'ping') {
      respond(id, {})
    } else if (method === 'ui/request-display-mode') {
      respond(id, { mode: 'inline' })
    } else if (FORWARDED.has(method)) {
      forward(message)
    } else {
      fail(id, -32601, `The terminal host does not support ${method}`)
    }
  }

  const virtualConsole = new VirtualConsole()
  virtualConsole.on('error', (...args: unknown[]) => log('error', args.map(String).join(' ')))
  virtualConsole.on('warn', (...args: unknown[]) => log('warn', args.map(String).join(' ')))
  virtualConsole.on('jsdomError', error => log('error', error.message))

  return (message: FromMod) => {
    if (message.type === 'load') {
      load = message
      dom = new JSDOM(classicScripts(message.html), {
        runScripts: 'dangerously',
        pretendToBeVisual: true,
        url: 'https://mcp-app.invalid/',
        virtualConsole,
        beforeParse: window => {
          Object.defineProperty(window, 'parent', { get: () => parent, configurable: true })
          // Browser APIs jsdom lacks. A terminal has no pixel size or media
          // queries to report, so each answers that nothing changed.
          const Quiet = class { observe() {} unobserve() {} disconnect() {} }
          Object.assign(window, { ResizeObserver: Quiet, IntersectionObserver: Quiet })
          window.matchMedia ??= (query: string) =>
            ({ matches: false, media: query, addEventListener() {}, removeEventListener() {} }) as never
        },
      })
      const observer = new dom.window.MutationObserver(reportSoon)
      observer.observe(dom.window.document, { subtree: true, childList: true, characterData: true, attributes: true })
      reportSoon()
    } else if (message.type === 'press') {
      const element = ids.elementOf(message.id) as HTMLElement | undefined
      element?.click()
      reportSoon()
    } else if (message.type === 'submit') {
      const element = ids.elementOf(message.id) as HTMLInputElement | undefined
      if (!element || !dom) return
      element.value = message.value
      element.dispatchEvent(new dom.window.Event('input', { bubbles: true }))
      element.dispatchEvent(new dom.window.Event('change', { bubbles: true }))
      reportSoon()
    } else if (message.type === 'reply') {
      waiting.get(message.id)?.({ jsonrpc: '2.0', result: message.result, error: message.error })
      waiting.delete(message.id)
    }
  }
}

const handle = host()
createInterface({ input: process.stdin }).on('line', line => {
  try {
    handle(JSON.parse(line))
  } catch (error) {
    log('error', `bad message from the mod: ${(error as Error).message}`)
  }
})
