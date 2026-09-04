#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2];sys.path.insert(0,str(HERE))
from assemble_exact import assemble
M=json.loads((HERE/'manifest.json').read_text())
def ass(name):
    d,o,_,_=assemble(HERE/name); return d,o
loader,lo=ass('loader.asm'); resident,ro=ass('resident_runtime.asm'); helper,ho=ass('vdp_helper_7100.asm')
assert lo==0x6000 and len(loader)==32
assert ro==0xC100 and len(resident)==0x1EB
assert ho==0x7100 and len(helper)==0x100
start=loader+resident
s0=M['segments'][0];s1=M['segments'][1]
if hashlib.sha256(start).hexdigest()!=s0['sha256']: raise SystemExit('bank220 loader/resident mismatch')
if hashlib.sha256(helper).hexdigest()!=s1['sha256']: raise SystemExit('bank220 helper mismatch')
out=ROOT/'build/bank220_resident_runtime';out.mkdir(parents=True,exist_ok=True)
(out/'bank220_6000_020B.bin').write_bytes(start)
(out/'bank220_7100_0100.bin').write_bytes(helper)
print('bank220_resident_runtime: PASS')
