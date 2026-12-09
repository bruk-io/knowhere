// The demo MCP App: built with the real MCP Apps SDK, as a server author would.
import { App } from '@modelcontextprotocol/ext-apps'

const $ = (id: string) => document.getElementById(id)!

let count = 0
const app = new App({ name: 'counter-demo', version: '0.1.0' })

app.ontoolinput = params => {
  const start = Number(params.arguments?.start ?? 0)
  count = Number.isFinite(start) ? start : 0
  $('count').textContent = `Count: ${count}`
}

app.ontoolresult = result => {
  const first = result.content?.find(block => block.type === 'text')
  $('result').textContent = `Server said: ${first && 'text' in first ? first.text : '(nothing)'}`
}

$('add').addEventListener('click', () => {
  count += 1
  $('count').textContent = `Count: ${count}`
})

$('roll').addEventListener('click', async () => {
  $('rolled').textContent = 'Rolling...'
  const result = await app.callServerTool({ name: 'roll', arguments: { sides: 6 } })
  const first = result.content?.find(block => block.type === 'text')
  $('rolled').textContent = first && 'text' in first ? first.text : '(no answer)'
})

$('name').addEventListener('change', event => {
  const value = (event.target as HTMLInputElement).value
  $('hello').textContent = value ? `Hello, ${value}.` : ''
})

await app.connect()
