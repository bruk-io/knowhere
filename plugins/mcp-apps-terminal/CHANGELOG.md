# Changelog

## 0.1.0

- First version, a proof of concept. Runs an MCP App's page in jsdom behind Node's permission model, plays the MCP Apps host to it, and draws the live page as a card under the tool call in the terminal. Buttons click the real page and the page's server calls go through Claude Code's MCP connection. Which tools have an app is set by hand in `hooks/register.tsx`, since Claude Code doesn't pass a tool's `_meta` to mods.
