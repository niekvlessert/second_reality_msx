#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,struct
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; OUT=ROOT/'build/rays_screen2_delta';OUT.mkdir(parents=True,exist_ok=True);B=8192
m=json.loads((HERE/'manifest.json').read_text()); raw=(HERE/m['asset']).read_bytes(); static=(HERE/m['static_preload']).read_bytes()
assert hashlib.sha256(raw).hexdigest()==m['asset_sha256']; assert hashlib.sha256(static).hexdigest()==m['static_preload_sha256']; assert len(static)==8*1536
assert raw[:4]==b'RAY1';ver,count=struct.unpack_from('<HH',raw,4);assert ver==1 and count==m['frame_count']
pos=8;frames=[]
for fi in range(count):
 n=struct.unpack_from('<H',raw,pos)[0];pos+=2;rec=raw[pos:pos+n];pos+=n;assert len(rec)==n and rec and not(rec[0]&0x80) and not(rec[0]&~1)
 if rec[0]&1: assert len(rec)==769
 else:
  p=2
  for _ in range(rec[1]):
   e,d=rec[p],rec[p+1];p+=2;ln=(d>>2)+1;dst=(d&3)*256+e;assert dst+ln<=768;p+=ln
  assert p==len(rec)
 frames.append(rec)
assert pos==len(raw)
banks=m['bank_sequence']; outs=[];cur=bytearray(b'\xff'*B);used=0;prev=None
for rec in frames:
 if used+len(rec)>B:
  cur[prev]|=0x80;outs.append(bytes(cur));cur=bytearray(b'\xff'*B);used=0
 prev=used;cur[used:used+len(rec)]=rec;used+=len(rec)
outs.append(bytes(cur));assert len(outs)==len(banks)
for b,x in zip(banks,outs):
 assert hashlib.sha256(x).hexdigest()==m['expected_bank_sha256'][str(b)],b;(OUT/f'bank_{b:04d}.bin').write_bytes(x)
# 16-bit little-endian physical bank table used by the RAYS controller.
table=b''.join(int(b).to_bytes(2,'little') for b in banks);(OUT/'bank_table.bin').write_bytes(table)
(OUT/'static_bank60_low.bin').write_bytes(static[:0x1800]);(OUT/'static_bank61_low.bin').write_bytes(static[0x1800:])
print(f'RAYS semantic rebuild: {len(frames)} frames -> {len(banks)} stream banks + 8 preload chunks')
