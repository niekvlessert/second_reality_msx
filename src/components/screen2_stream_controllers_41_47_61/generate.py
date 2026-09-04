#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE))
from assemble_exact import assemble
P=json.loads((HERE/'palettes.json').read_text())
def ass(name,origin,size):
 d,o,_,_=assemble(HERE/name)
 if o!=origin or len(d)!=size: raise SystemExit(f'{name}: expected {size} bytes at {origin:04X}, got {len(d)} at {o:04X}')
 return d
out=ROOT/'build/screen2_stream_controllers_41_47_61';out.mkdir(parents=True,exist_ok=True)
config={
 41:(153,210,bytes(P['bank41_transition_palette'])),
 47:(221,330,bytes(P['bank47_primary_black_palette'])),
 61:(221,330,bytes(P['bank61_primary_black_palette'])+bytes(P['bank61_secondary_palette'])),
}
for b,(ctl_n,res_n,pal) in config.items():
 ctl=ass(f'bank{b}_controller.asm',0x7800,ctl_n)
 res=ass(f'bank{b}_resident_c8f2.asm',0xC8F2,res_n)
 blob=ctl+res+pal
 expected={41:0x18B,47:0x247,61:0x267}[b]
 if len(blob)!=expected: raise SystemExit(f'bank{b}: wrong blob size')
 (out/f'bank_{b:04d}_tail.bin').write_bytes(blob)
print('screen2_stream_controllers_41_47_61: PASS')
