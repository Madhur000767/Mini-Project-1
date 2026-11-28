"""RetainIQ - Predictive Customer Retention Engine."""

import os
from pathlib import Path
import sys

# Ensure sklearn OpenMP C-runtime DLLs are discoverable on Windows in Python 3.14+
if os.name == "nt":
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass

__version__ = "0.1.0"
