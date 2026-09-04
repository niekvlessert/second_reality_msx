#!/usr/bin/env python3
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE))
from assemble_exact import assemble
M=json.loads((HERE/'manifest.json').read_text());D=json.loads((HERE/'scene_data.json').read_text())
def ass(name,origin,size):
 d,o,_,_=assemble(HERE/name)
 if o!=origin or len(d)!=size:raise SystemExit(f'{name}: bad origin/size')
 return d
ctl=ass('controller_6000.asm',0x6000,0x19F);res=ass('resident_c8f2.asm',0xC8F2,0xBA)
vram=b''.join(bytes(x) for x in D['vram_blocks']);assert len(vram)==272
p10=b''.join(bytes(x) for x in D['palettes_intro_10']);assert len(p10)==320
p1=bytes(D['palette_bridge']);assert len(p1)==32
p46=b''.join(bytes(x) for x in D['palettes_zoom_46']);assert len(p46)==1472
blob=ctl+res+vram+p10+p1+p46;assert len(blob)==M['bytes']
for r in M['composed_ranges']:
 i=r['bank_offset'];n=r['length']
 if blob[i:i+n]!=b'\xff'*n:raise SystemExit(f"bank27 hole not FF: {r['owner']} @{i:04X}")
out=ROOT/'build/bank27_scene_controller';out.mkdir(parents=True,exist_ok=True);(out/'bank27_6000_0A89_template.bin').write_bytes(blob)
print('bank27_scene_controller: PASS')
