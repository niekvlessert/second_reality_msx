#!/usr/bin/env python3
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'manifest.json').read_text());OUT=ROOT/'build/jplogo_tile_dicts';OUT.mkdir(parents=True,exist_ok=True)
for e in M['entries']:
 d=(HERE/e['asset']).read_bytes()
 if len(d)!=e['entries']*e['entry_bytes'] or hashlib.sha256(d).hexdigest()!=e['sha256']: raise SystemExit('JP dictionary asset mismatch')
 (OUT/f"bank_{e['bank']:04d}.bin").write_bytes(d)
print('jplogo_tile_dicts: PASS')
