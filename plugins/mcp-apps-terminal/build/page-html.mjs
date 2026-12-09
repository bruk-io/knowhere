// Wraps the bundled page script in the demo page's HTML.
import { readFileSync } from 'node:fs'
const script = readFileSync(process.argv[2], 'utf8')
process.stdout.write(`<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Counter</title>
    <style>
      .row { display: flex; flex-direction: row; gap: 8px; }
    </style>
  </head>
  <body>
    <h1>Counter</h1>
    <p id="count">Count: 0</p>
    <p id="result"></p>
    <div class="row">
      <button id="add">Add one</button>
      <button id="roll">Roll on the server</button>
    </div>
    <p id="rolled"></p>
    <label for="name">Your name</label>
    <input id="name" placeholder="Type a name" />
    <p id="hello"></p>
    <a href="https://modelcontextprotocol.io/extensions/apps">About MCP Apps</a>
    <script type="module">
${script}
    </script>
  </body>
</html>
`)
