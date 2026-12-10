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


if __name__ == "__main__":
    unittest.main()
