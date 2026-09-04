#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE))
from assemble_exact import assemble
M=json.loads((HERE/'manifest.json').read_text())
data,origin,_,_=assemble(HERE/'resident_runtime.asm')
if origin!=M['ram_origin'] or len(data)!=M['bytes']: raise SystemExit('bank245 resident runtime size/origin mismatch')
if hashlib.sha256(data).hexdigest()!=M['template_sha256']: raise SystemExit('bank245 resident runtime template SHA mismatch')
for r in M['composed_ranges']:
 o=r['ram_start']-origin
 if data[o:o+r['length']] != b'\xff'*r['length']: raise SystemExit(f"bank245 composed hole not FF: {r['owner']}")
OUT=ROOT/'build/bank245_resident_runtime'; OUT.mkdir(parents=True,exist_ok=True); (OUT/'resident_runtime_template.bin').write_bytes(data)
print('bank245_resident_runtime: PASS')
