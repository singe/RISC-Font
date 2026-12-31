"""Shared paths for standalone Python entry points in the source tree."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
CARBON = ROOT / 'carbon'
COPY = ROOT / 'copy'
TESTS = ROOT / 'tests'

# Entry point directories link here so qualified imports work from any cwd.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Legacy Carbon modules still live beside the historical font.
sys.path.append(str(CARBON))
