export type Touch = { path: string; times: number }

declare module 'claude-code' {
  interface PluginState {
    touched: { files: Shaped<Touch[]> }
  }
}
