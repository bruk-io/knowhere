// What the helper reports and the mod draws: a plain tree of an MCP App's live
// page, cut down to what a terminal can show. build/src/tree.ts makes it.
export type TreeNode =
  | { kind: 'box'; isRow: boolean; children: TreeNode[] }
  | { kind: 'text'; text: string; isBold?: true; isDim?: true }
  | { kind: 'button'; id: string; label: string }
  | { kind: 'link'; href: string; label: string }
  | { kind: 'input'; id: string; label?: string; placeholder?: string; value: string }
  | { kind: 'code'; text: string }

// One MCP App shown under one tool call, keyed by the call's tool_use_id.
export type AppView =
  | { status: 'loading' }
  | { status: 'live'; tree: TreeNode }
  | { status: 'ended'; tree?: TreeNode; note: string }
  | { status: 'failed'; note: string }

declare module 'claude-code' {
  interface PluginState {
    'mcp-apps-terminal': { views: StateFamily<AppView> }
  }
}
