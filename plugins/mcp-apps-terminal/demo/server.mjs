#!/usr/bin/env node
// A demo MCP server with one MCP App, to try the mod against. No dependencies:
// MCP over stdio is one JSON-RPC message per line.
import { readFileSync } from 'node:fs'
import { createInterface } from 'node:readline'

const PAGE_URI = 'ui://appsdemo/counter'
const PAGE_MIME = 'text/html;profile=mcp-app'
const page = readFileSync(new URL('./counter.html', import.meta.url), 'utf8')

const tools = [
  {
    name: 'counter',
    description: 'Opens a small counter app. Use it when asked for the demo counter.',
    inputSchema: {
      type: 'object',
      properties: { start: { type: 'number', description: 'Where the count starts' } },
    },
    _meta: { ui: { resourceUri: PAGE_URI }, 'ui/resourceUri': PAGE_URI },
  },
  {
    name: 'roll',
    description: 'Rolls a die. The counter app calls this.',
    inputSchema: {
      type: 'object',
      properties: { sides: { type: 'number' } },
    },
  },
]

const text = value => ({ content: [{ type: 'text', text: value }] })

const callTool = ({ name, arguments: args = {} }) => {
  if (name === 'counter') return text(`Counter opened at ${Number(args.start ?? 0)}.`)
  if (name === 'roll') {
    const sides = Math.max(2, Math.floor(Number(args.sides ?? 6)))
    return text(`Rolled a ${1 + Math.floor(Math.random() * sides)} on a d${sides}.`)
  }
  return { ...text(`No tool named ${name}.`), isError: true }
}

const answer = (method, params) => {
  switch (method) {
    case 'initialize':
      return {
        protocolVersion: params.protocolVersion,
        capabilities: { tools: {}, resources: {} },
        serverInfo: { name: 'appsdemo', version: '0.1.0' },
      }
    case 'ping':
      return {}
    case 'tools/list':
      return { tools }
    case 'tools/call':
      return callTool(params)
    case 'resources/list':
      return { resources: [{ uri: PAGE_URI, name: 'Counter', mimeType: PAGE_MIME }] }
    case 'resources/read':
      if (params.uri !== PAGE_URI) return undefined
      return { contents: [{ uri: PAGE_URI, mimeType: PAGE_MIME, text: page }] }
    default:
      return undefined
  }
}

const send = message => process.stdout.write(`${JSON.stringify(message)}\n`)

createInterface({ input: process.stdin }).on('line', line => {
  const message = JSON.parse(line)
  if (message.id === undefined) return
  const result = answer(message.method, message.params ?? {})
  if (result === undefined) {
    send({ jsonrpc: '2.0', id: message.id, error: { code: -32601, message: `Not found: ${message.method}` } })
  } else {
    send({ jsonrpc: '2.0', id: message.id, result })
  }
})
