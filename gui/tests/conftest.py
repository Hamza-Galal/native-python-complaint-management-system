"""Makes the gui/ directory importable for the tests in this folder."""

import os
import sys

GUI_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if GUI_DIR not in sys.path:
    sys.path.insert(0, GUI_DIR)
