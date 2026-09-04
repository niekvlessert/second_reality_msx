#!/usr/bin/env python3
"""Run one current component generator without composing the whole ROM."""
from pathlib import Path
import argparse, subprocess, sys

ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser(description='Run one component generator for fast development')
ap.add_argument('component', help='directory name under src/components')
a=ap.parse_args()
d=ROOT/'src/components'/a.component
if not d.is_dir():
    raise SystemExit(f'unknown component: {a.component}')

# Prefer the component's canonical current entry point. Some recovered modules
# retain descriptive filenames rather than generate.py.
special={
    'dots':'generate_assets.py',
    'panic251c':'generate_panic251c.py',
    'troll250f':'generate_troll250f.py',
    'runtime_late_sequence':'generate_runtime_late_sequence.py',
}
name=special.get(a.component,'generate.py')
p=d/name
if not p.exists():
    raise SystemExit(f'{a.component} has no standalone current generator; build it through build.py')
raise SystemExit(subprocess.run([sys.executable,str(p)],cwd=ROOT).returncode)
