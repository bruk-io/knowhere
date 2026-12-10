"""The example mod in skills/authoring-mods/examples/ loads, validates and passes its own tests.

The skill points Claude at this example as a mod that works, so it must keep
working: hooktool checks its hooks.json always, and where `claude` is on PATH,
`claude plugin validate` and `claude plugin test` check it against the
installed engine.

Run from the plugin root:  python3 -m unittest discover -s tests -v
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(ROOT, "skills", "authoring-mods", "examples", "touched")
HOOKTOOL = os.path.join(ROOT, "skills", "authoring-hooks", "scripts", "hooktool.py")


def _run(*argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=300)


class ExampleMod(unittest.TestCase):
    def test_hooktool_accepts_its_hooks_file(self):
        proc = _run(sys.executable, HOOKTOOL, "validate", os.path.join(EXAMPLE, "hooks", "hooks.json"))
        self.assertEqual(proc.returncode, 0, proc.stderr)

    @unittest.skipUnless(shutil.which("claude"), "no `claude` on PATH")
    def test_claude_validates_it(self):
        proc = _run("claude", "plugin", "validate", EXAMPLE)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("gating hook with .catch", proc.stdout)

    @unittest.skipUnless(shutil.which("claude"), "no `claude` on PATH")
    def test_its_own_tests_pass(self):
        proc = _run("claude", "plugin", "test", EXAMPLE)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn(" 0 fail", proc.stdout)


_REPLAY_MODULE = """\
import type { Register } from 'claude-code'
export const register: Register = on => {
  on('tool.call', { tool: 'Edit' }, async ($, e, next) => {
    await next(e)
    throw new Error('bookkeeping failed after next')
  }).catch(($, e, next) => (next.called ? next(e) : { deny: 'guard failed' }))
}
"""

_REPLAY_TEST = """\
import { expect, test } from 'claude-code/testing'
test('a catch that replays next runs the tool once', async ($, on) => {
  let runs = 0
  on('tool.call', () => { runs += 1; return { result: {} } })
  const ran = await $.tool.call({ tool: 'Edit', file_path: '/w/a', old_string: 'a', new_string: 'b' })
  expect(runs).toBe(1)
  expect(ran.deny).toBeUndefined()
})
"""


class GuardAdvice(unittest.TestCase):
    """authoring-mods says a guard's .catch returns next(e) once next was called,
    and that this replays the settled result instead of running the tool again."""

    @unittest.skipUnless(shutil.which("claude"), "no `claude` on PATH")
    def test_a_catch_after_next_does_not_run_the_tool_twice(self):
        with tempfile.TemporaryDirectory() as mod:
            files = {
                ".claude-plugin/plugin.json": '{"name": "replay", "version": "0.1.0", "license": "MIT"}\n',
                "hooks/hooks.json": '{"modules": ["./register.ts"]}\n',
                "hooks/register.ts": _REPLAY_MODULE,
                "tests/replay.test.ts": _REPLAY_TEST,
            }
            for rel, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(mod, rel)), exist_ok=True)
                with open(os.path.join(mod, rel), "w", encoding="utf-8") as f:
                    f.write(text)
            proc = _run("claude", "plugin", "test", mod)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn(" 0 fail", proc.stdout)


if __name__ == "__main__":
    unittest.main()
