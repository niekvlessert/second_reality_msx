#!/usr/bin/env python3
"""Regenerate PANIC GRAPHIC2 name-table banks 22..26 from source assets.

This is extracted from the accepted v2.51C PANIC builder. It has no ROM input.
The visual recurrence comes from original PANIC/SHUTDOWN.C; the source image is
represented by the retained logical 256x192 frame set and legal GRAPHIC2
pattern/colour dictionary.
"""
from pathlib import Path
import hashlib, json, math
import numpy as np

ROOT=Path(__file__).resolve().parent
IN=ROOT/'input'; OUT=ROOT/'generated'; OUT.mkdir(parents=True,exist_ok=True)
B=8192
static=(IN/'screen2_static_blob.bin').read_bytes(); assert len(static)==0x3800
patterns=np.frombuffer(static[:0x1800],np.uint8).copy()
colors=np.frombuffer(static[0x2000:0x3800],np.uint8).copy()
palbytes=(IN/'screen2_palette.bin').read_bytes(); assert len(palbytes)==32
pal=[]
for i in range(16):
    rb=palbytes[i*2]; g=palbytes[i*2+1]
    pal.append(((rb>>4)&7,g&7,rb&7))
pal=np.array(pal,np.uint8)
levels=(pal.astype(np.uint16)*255//7).astype(np.uint8)
logical_raw=(IN/'logical_frames_256x192.bin').read_bytes()
assert len(logical_raw)%(192*256)==0
logical=np.frombuffer(logical_raw,np.uint8).reshape(-1,192,256)
base=logical[-1]

dictidx=np.empty((3,256,8,8),np.uint8)
for third in range(3):
    for code in range(256):
        off=(third*256+code)*8
        for y in range(8):
            p=int(patterns[off+y]); c=int(colors[off+y]); bg=c&15; fg=c>>4
            for x in range(8): dictidx[third,code,y,x]=fg if p&(0x80>>x) else bg
custom_codes=set(range(224,241))
allowed=[[c for c in range(256) if c not in custom_codes] for _ in range(3)]
black=[]
for t in range(3):
    z=[c for c in allowed[t] if np.all(dictidx[t,c]==0)]
    assert z
    black.append(z[0])

def encode_frame(idx):
    name=[]
    for third in range(3):
        f=idx[third*64:(third+1)*64]
        tiles=f.reshape(8,8,32,8).transpose(0,2,1,3).reshape(256,8,8)
        ar=np.array(allowed[third],np.int16)
        dr=levels[dictidx[third,ar]].astype(np.int16)
        for tile in tiles:
            tr=levels[tile].astype(np.int16)
            err=((dr-tr[None])**2).sum(axis=(1,2,3))
            name.append(int(ar[int(np.argmin(err))]))
    return bytes(name)

# Original SHUTDOWN.C: a=32; a=a*5/6 until 3. Full-size a=32 is already
# visible on entry, leaving these ten follow-up squash states.
scales=[26,21,17,14,11,9,7,5,4,3]
frames=[]
for a in scales:
    h=max(2,int(round(192*a/32)))
    # The source and destination widths are identical, so nearest-neighbour
    # scaling only needs a NumPy row lookup.
    rows=(np.arange(h,dtype=np.int64)*base.shape[0])//h
    small=base[rows,:]
    out=np.zeros((192,256),np.uint8); y=(192-h)//2; out[y:y+h]=small
    frames.append(encode_frame(out))

LBASE,RBASE,DOT=224,232,240
def line_name(x0,x1):
    n=bytearray()
    for t in range(3): n.extend([black[t]]*256)
    row=12; off=row*32
    for tx in range(x0//8,x1//8+1):
        lo=max(x0,tx*8)-tx*8; hi=min(x1,tx*8+7)-tx*8
        if lo==0: code=LBASE+(hi+1)-1
        elif hi==7: code=RBASE+(8-lo)-1
        else: code=LBASE+(hi-lo+1)-1
        n[off+tx]=code
    return bytes(n)

# PC x=20..160 step3 at width320 -> 34 line frames at MSX width.
for i in range(34):
    x0=int(round(16+(127-16)*i/33)); x1=255-x0
    frames.append(line_name(x0,x1))
n=bytearray()
for t in range(3): n.extend([black[t]]*256)
n[12*32+16]=DOT
frames.append(bytes(n))
assert len(frames)==45 and all(len(x)==768 for x in frames)
raw=b''.join(frames)
(OUT/'panic_name_frames_raw.bin').write_bytes(raw)
report={'source_frames':45,'raw_bytes':len(raw),'banks':{},'algorithm':'v2.51C PANIC source recurrence / GRAPHIC2 name-table encoder'}
for bi,b in enumerate(range(22,27)):
    chunk=raw[bi*10*768:(bi+1)*10*768]
    bank=chunk+b'\xff'*(B-len(chunk))
    assert len(bank)==B
    path=OUT/f'bank_{b:04d}.bin'; path.write_bytes(bank)
    report['banks'][str(b)]={'used_bytes':len(chunk),'sha256':hashlib.sha256(bank).hexdigest()}
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
