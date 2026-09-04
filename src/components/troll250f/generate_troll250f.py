#!/usr/bin/env python3
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
I=ROOT/'inputs'; O=ROOT/'generated'; O.mkdir(exist_ok=True)
B=8192; SLOT=768
static=(I/'screen2_static_blob.bin').read_bytes()
names=(I/'name_frames_raw.bin').read_bytes()
report=json.loads((I/'report.json').read_text())
if len(static)!=0x3800: raise SystemExit('unexpected GRAPHIC2 static blob size')
if report.get('frames')!=77 or len(names)!=77*SLOT: raise SystemExit('unexpected TROLL name-frame source')
# This is the exact source-level packing performed by build_v250f_troll_color_timing.py:
# 6 KiB patterns + 6 KiB colours + frame 0 in both name pages, ten 768-byte
# transport chunks per physical 8 KiB bank, FF padded.
f0=names[:SLOT]
upload=static[:0x1800]+static[0x2000:0x3800]+f0+f0
assert len(upload)==18*SLOT
banks=[]
for bi in range(2):
    chunk=upload[bi*10*SLOT:min((bi+1)*10*SLOT,len(upload))]
    bank=chunk+b'\xff'*(B-len(chunk)); assert len(bank)==B
    banks.append(bank)
# One complete 768-byte name table per visual frame; 10 frames/bank.
for first in range(0,77,10):
    chunk=names[first*SLOT:min(first+10,77)*SLOT]
    bank=chunk+b'\xff'*(B-len(chunk)); assert len(bank)==B
    banks.append(bank)
if len(banks)!=10: raise SystemExit('expected 10 physical banks')
manifest={'generator':'generate_troll250f.py','source':'TECHNO/TROLL.UP + source-derived GRAPHIC2 compiler outputs','banks':{},'frames':77,'bank_size':B}
for i,bank in enumerate(banks):
    phys=634+i; p=O/f'bank_{phys:04d}.bin'; p.write_bytes(bank)
    manifest['banks'][str(phys)]={'sha256':hashlib.sha256(bank).hexdigest(),'bytes':len(bank)}
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('generated banks 634..643')
