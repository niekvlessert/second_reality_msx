#!/usr/bin/env python3
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE))
from assemble_exact import assemble
M=json.loads((HERE/'manifest.json').read_text());P=json.loads((HERE/'palettes_16x32.json').read_text())
def ass(name,origin,size):
 d,o,_,_=assemble(HERE/name)
 if o!=origin or len(d)!=size: raise SystemExit(f'{name}: bad origin/size')
 return d
ctl=ass('controller_7800.asm',0x7800,0x1D1);res=ass('resident_c8f2.asm',0xC8F2,0x124)
pal=b''.join(bytes(r) for r in P['records']);assert P['record_bytes']==32 and len(P['records'])==16 and len(pal)==512
blob=ctl+res+pal;assert len(blob)==M['bytes']
for r in M['composed_ranges']:
 i=r['bank_offset']-M['bank_offset'];n=r['length']
 if blob[i:i+n] != b'\xff'*n: raise SystemExit(f"composed hole not FF: {r['owner']} @{r['bank_offset']:04X}")
out=ROOT/'build/bank28_lens_controller';out.mkdir(parents=True,exist_ok=True);(out/'bank28_7800_04F5_template.bin').write_bytes(blob)
print('bank28_lens_controller: PASS')
