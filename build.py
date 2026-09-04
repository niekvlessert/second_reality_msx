#!/usr/bin/env python3
"""Build the current Second Reality ROM and all mapper exports."""
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
runpy.run_path(str(ROOT / "buildsys" / "rom_builder.py"), run_name="__main__")
subprocess.run([sys.executable, str(ROOT / "tools" / "export_ascii_ex8.py")], check=True, cwd=ROOT)
subprocess.run([sys.executable, str(ROOT / "tools" / "generate_scene_implementation_map.py")], check=True, cwd=ROOT)
