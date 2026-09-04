#!/usr/bin/env python3
from pathlib import Path
import json, hashlib
ROOT=Path(__file__).resolve().parents[3]; MOD=Path(__file__).resolve().parent; B=8192
M=json.loads((MOD/'manifest.json').read_text()); OUT=ROOT/'build/vdp_cmdstream_384_411'; OUT.mkdir(parents=True,exist_ok=True)
pal=(MOD/'palette.bin').read_bytes(); static=(MOD/'static_vdp.bin').read_bytes(); frames=(MOD/'active_frames.bin').read_bytes()
assert len(pal)==32 and len(static)==27136
# Static 24 KiB + 2560 bytes, then use bank388's formerly-FF tail for palette and index.
banks={b:bytearray(b'\xff'*B) for b in [385,386,387,388,390,391,392,393]}
banks[385][:]=static[:B]; banks[386][:]=static[B:2*B]; banks[387][:]=static[2*B:3*B]; banks[388][:0x0A00]=static[3*B:]
banks[388][0x0A00:0x0A20]=pal
# Pack active command blobs contiguously through 390..393. The runtime reader already crosses $7FFF->$6000 by incrementing the NEO-8 bank.
loc={}
cursor=0
for e in M['entries']:
    blob=frames[e['asset_offset']:e['asset_offset']+e['length']]
    assert hashlib.sha256(blob).hexdigest()==e['sha256']
    bank=390 + cursor//B; off=cursor%B
    assert bank<=393
    loc[e['index']] = (bank,0x6000+off)
    left=len(blob); p=0; c=cursor
    while left:
        b=390+c//B; o=c%B; n=min(left,B-o)
        banks[b][o:o+n]=blob[p:p+n]; p+=n; c+=n; left-=n
    cursor += len(blob)
assert cursor==M['active_frames_bytes']
# All 261 indices are valid. Retained indices are exact; retired ones alias the nearest retained frame.
act=sorted(loc)
def nearest(i): return min(act,key=lambda a:(abs(a-i),a))
table=bytearray()
for i in range(M['frame_count_historical']):
    a=i if i in loc else nearest(i); bank,ptr=loc[a]
    table += bytes([bank-256,ptr&255,(ptr>>8)&255])
assert len(table)==783
banks[388][0x0A20:0x0A20+len(table)]=table
for b,x in banks.items(): (OUT/f'bank_{b:04d}.bin').write_bytes(x)
(OUT/'table.bin').write_bytes(table)
# Four complete Z80 instructions whose operands describe the semantic relocation.
patches=[
 {'bank':256,'start':0x047F,'data_hex':'3e84','owner':'v021_cmd_palette_bank388'},
 {'bank':256,'start':0x0484,'data_hex':'21006a','owner':'v021_cmd_palette_ptr_6A00'},
 {'bank':256,'start':0x0508,'data_hex':'11206a','owner':'v021_cmd_table_ptr_6A20'},
 {'bank':256,'start':0x0511,'data_hex':'3e84','owner':'v021_cmd_table_bank388'},
]
(OUT/'patches.json').write_text(json.dumps({'patches':patches,'packed_frame_bytes':cursor},indent=2)+'\n')
print(f'vdp-cmdstream: active={len(act)}/261 records={sum(e["record_count"] for e in M["entries"])} bytes={cursor} banks=4')
