#!/usr/bin/env python3
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'manifest.json').read_text()); out=ROOT/'build/lens_static_screen2'; out.mkdir(parents=True,exist_ok=True)
for n,k in [('screen2_patterns.bin','patterns'),('screen2_colors.bin','colors')]:
 x=(HERE/n).read_bytes(); assert len(x)==M[k+'_bytes']; assert hashlib.sha256(x).hexdigest()==M[k+'_sha256']; (out/n).write_bytes(x)
print(out)
