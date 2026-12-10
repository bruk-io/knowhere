import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Touch } from '../types'

const PANE = 'touched'
const LOCKFILE = /(^|\/)(package-lock\.json|uv\.lock|Cargo\.lock|yarn\.lock)$/
// Bump the tag when Touch changes: what an earlier version stored outlives a reload.
const files = atom({ plugin: 'touched', key: 'files' } as const, [], { shape: 'files-1' })

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'touched', description: 'Show the files this session edited' })
    return next(e)
  })

  on('command.run', { command: 'touched' }, async $ => {
    const { isPlaced } = await $.ui.open({ id: PANE, title: 'Touched files' })
    return { text: isPlaced ? 'Opened the touched-files pane.' : 'This surface draws no panes.' }
  })

  on('tool.call', { tool: ['Edit', 'Write'] }, async ($, e, next) => {
    if (LOCKFILE.test(e.file_path)) {
      return { deny: `${$.plugin.name}: ${e.file_path} is a lockfile; change the manifest and let the package manager write it.` }
    }
    const ran = await next(e)
    if (ran.deny === undefined && ran.isError !== true) {
      const list = await update($, files, all => {
        const seen = all.find(one => one.path === e.file_path)
        return seen
          ? all.map(one => (one === seen ? { ...one, times: one.times + 1 } : one))
          : [...all, { path: e.file_path, times: 1 }]
      })
      $.ui.status(`${list.length} files touched`)
    }
    return ran
  }).catch(($, e, next) => (next.called ? next(e) : { deny: `${$.plugin.name}: its guard failed.` }))

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)
    const list = await read($, files)
    return (
      <Box flexDirection="column">
        {list.length === 0 && <Text dimColor>No files edited yet.</Text>}
        {list.map(one => (
          <Text>
            {one.times}x {one.path}
          </Text>
        ))}
      </Box>
    )
  })
}
