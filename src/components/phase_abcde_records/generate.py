#!/usr/bin/env python3
from pathlib import Path
import json,struct
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent; B=8192
OUT=ROOT/'build/phase_abcde_records'; OUT.mkdir(parents=True,exist_ok=True)
M=json.loads((HERE/'manifest.json').read_text())

def read_drec(path):
    d=path.read_bytes(); assert d[:5]==b'DREC1'; n=struct.unpack_from('<I',d,5)[0]; p=9; out=[]
    for _ in range(n):
        ln=struct.unpack_from('<H',d,p)[0]; p+=2; r=bytearray(d[p:p+ln]); p+=ln
        assert len(r)==ln and not (r[0]&0x80); out.append(r)
    assert p==len(d); return out

def pack_records(name,info):
    recs=read_drec(HERE/f'{name}_records.drec'); assert len(recs)==info['record_count']
    nb=info['last_bank']-info['first_bank']+1; banks=[bytearray(b'\xff'*B) for _ in range(nb)]; bi=off=0
    for i,r0 in enumerate(recs):
        r=bytearray(r0); r[0]&=0x7f
        assert off+len(r)<=B
        banks[bi][off:off+len(r)]=r; off+=len(r)
        # v2.49/v2.50 packer ABI: if the *next* complete record does not fit,
        # mark current record bit7 and start next mapper bank at $6000.
        if i+1<len(recs) and off+len(recs[i+1])>B:
            banks[bi][off-len(r)] |= 0x80; bi+=1; off=0
    trailer=bytes.fromhex(info.get('trailer_hex',''))
    if trailer:
        assert off+len(trailer)<=B; banks[bi][off:off+len(trailer)]=trailer; off+=len(trailer)
    assert bi==nb-1,(name,bi,nb)
    for j,x in enumerate(banks): (OUT/f'bank_{info["first_bank"]+j:04d}.bin').write_bytes(x)

def pack_chunks(name,info):
    x=(HERE/f'{name}_chunks.bin').read_bytes(); assert len(x)==18*768
    banks=[bytearray(b'\xff'*B) for _ in range(2)]
    for i in range(18): banks[i//10][(i%10)*768:(i%10+1)*768]=x[i*768:(i+1)*768]
    for j,b in enumerate(banks): (OUT/f'bank_{info["first_bank"]+j:04d}.bin').write_bytes(b)

pack_chunks('phase_ab_static',M['sources']['phase_ab_static'])
pack_records('phase_ab',M['sources']['phase_ab_delta'])
pack_chunks('phase_c_static',M['sources']['phase_c_static'])
pack_records('phase_c',M['sources']['phase_c_delta'])
pack_records('phase_d',M['sources']['phase_d_delta'])
b=bytearray(b'\xff'*B); x=(HERE/'phase_d_patterns.bin').read_bytes(); assert len(x)==2048; b[:2048]=x; (OUT/'bank_0776.bin').write_bytes(b)
img=(HERE/'phase_e_screen5_page.bin').read_bytes(); assert len(img)==3*B
for i,n in enumerate((777,778,779)): (OUT/f'bank_{n:04d}.bin').write_bytes(img[i*B:(i+1)*B])
p=(HERE/'phase_e_palette_frames.bin').read_bytes(); assert len(p)==191*32
b=bytearray(b'\xff'*B); b[:len(p)]=p; (OUT/'bank_0780.bin').write_bytes(b)
print(f'generated {M["promoted_bank_count"]} banks')
