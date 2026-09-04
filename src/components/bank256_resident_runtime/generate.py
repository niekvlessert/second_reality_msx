#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2];sys.path.insert(0,str(HERE))
from assemble_exact import assemble
M=json.loads((HERE/'manifest.json').read_text());d,o,_,_=assemble(HERE/'resident_runtime.asm')
if o!=M['ram_origin'] or len(d)!=M['bytes'] or hashlib.sha256(d).hexdigest()!=M['template_sha256']:raise SystemExit('bank256 resident runtime mismatch')
for r in M.get('composed_ranges',[]):
 i=r['ram_start']-o
 if d[i:i+r['length']]!=b'\xff'*r['length']: raise SystemExit(f"bank256 composed hole not FF: {r['owner']}")
OUT=ROOT/'build/bank256_resident_runtime';OUT.mkdir(parents=True,exist_ok=True);(OUT/'resident_runtime_template.bin').write_bytes(d)
print('bank256_resident_runtime: PASS')
