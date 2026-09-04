#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(HERE))
from assemble_exact import assemble
M=json.loads((HERE/'manifest.json').read_text());P=json.loads((HERE/'palettes.json').read_text())
pat=(HERE/'screen2_patterns.bin').read_bytes();col=(HERE/'screen2_colors.bin').read_bytes()
if len(pat)!=6144 or hashlib.sha256(pat).hexdigest()!=M['patterns_sha256']:raise SystemExit('cube patterns mismatch')
if len(col)!=6144 or hashlib.sha256(col).hexdigest()!=M['colors_sha256']:raise SystemExit('cube colors mismatch')
def ass(name,origin,size):
 d,o,_,_=assemble(HERE/name)
 if o!=origin or len(d)!=size:raise SystemExit(f'{name}: bad origin/size')
 return d
ctl=ass('controller_7800.asm',0x7800,0xDD);res=ass('resident_c8f2.asm',0xC8F2,0x149)
pal=bytes(P['black'])+bytes(P['cube']);assert len(pal)==64
tail=ctl+res+pal;assert len(tail)==0x266
out=ROOT/'build/cube_screen2_controller';out.mkdir(parents=True,exist_ok=True)
(out/'screen2_patterns.bin').write_bytes(pat);(out/'screen2_colors.bin').write_bytes(col);(out/'bank45_tail_7800_0266.bin').write_bytes(tail)
print('cube_screen2_controller: PASS')
