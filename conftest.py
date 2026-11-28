"""Pytest configuration and environment initialization for RetainIQ."""

import os
from pathlib import Path
import sys

# Ensure sklearn and C-runtime DLLs are discoverable on Windows
if os.name == "nt":
    site_packages = Path(sys.executable).parent / "Lib" / "site-packages"
    sklearn_libs = site_packages / "sklearn" / ".libs"
    if sklearn_libs.exists():
        try:
            os.add_dll_directory(str(sklearn_libs.resolve()))
        except Exception:
            pass

    # Also check user site-packages or core site-packages
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass
