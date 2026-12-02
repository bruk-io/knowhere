"""Shared test setup: where the plugin is, and where Java keeps its parts."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

JAVA = "src/main/java/com/acme/learn"
