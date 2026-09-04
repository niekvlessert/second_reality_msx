#!/usr/bin/env python3
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'manifest.json').read_text())
h=(HERE/'wave_headers.bin').read_bytes(); b=(HERE/'sample_ram_body.bin').read_bytes()
assert len(h)==M['wave_header_bytes'] and hashlib.sha256(h).hexdigest()==M['wave_header_sha256']
assert len(b)==M['sample_body_bytes'] and hashlib.sha256(b).hexdigest()==M['sample_body_sha256']
x=h+b
assert hashlib.sha256(x).hexdigest()==M['combined_sha256']
out=ROOT/'build/music0_preload_legacy'; out.mkdir(parents=True,exist_ok=True)
(out/'moonsound_ram_preload.bin').write_bytes(x)
print(out/'moonsound_ram_preload.bin')
