#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,math,shutil
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent; B=8192; FF=b'\xff'*B
M=json.loads((HERE/'manifest.json').read_text()); blob=(HERE/'logical_frames.vls1').read_bytes()
frames=[]; allowed=[]
for e in M['entries']:
 d=blob[e['asset_offset']:e['asset_offset']+e['length']]
 assert hashlib.sha256(d).hexdigest()==e['sha256']
 p=0;lits=[]
 while True:
  sk=d[p]|(d[p+1]<<8);ln=d[p+2];p+=3
  if sk==0xffff and ln==0: break
  lits.append((p,ln));p+=ln
 assert p==len(d)
 old_cross=(len(d)-1)//B
 al=[]
 for off in range(0,B,M['alignment']):
  if (off+len(d)-1)//B != old_cross: continue
  if all(not ln or ((off+s)%B)+ln<=B for s,ln in lits): al.append(off)
 assert al; frames.append(d); allowed.append(al)
# DP earliest packing, periodic allowed offsets.
states={0:[]}
for i,d in enumerate(frames):
 new={}
 for end,path in states.items():
  b0=end//B
  for b in range(b0,b0+5):
   for off in allowed[i]:
    st=b*B+off
    if st<end: continue
    en=st+len(d)
    if en not in new:new[en]=path+[st]
 states=dict(sorted(new.items())[:256])
end,path=min(states.items()); used=math.ceil(end/B); assert used==14
out=ROOT/'build/vdp_literal_stream_412_444';shutil.rmtree(out,ignore_errors=True);out.mkdir(parents=True)
banks=[bytearray(FF) for _ in range(used)]; banktab=bytearray(); ptrhi=bytearray(); placement=[]
for i,(st,d) in enumerate(zip(path,frames)):
 bank=M['data_start_bank']+st//B; off=st%B; ptr=0x6000+off
 banktab.append(bank&255);ptrhi.append((ptr>>8)&255)
 # scatter contiguous bytes through physical banks
 rem=d; q=st
 while rem:
  bi=q//B;bo=q%B;n=min(len(rem),B-bo);banks[bi][bo:bo+n]=rem[:n];rem=rem[n:];q+=n
 placement.append({'index':i,'bank':bank,'ptr':ptr,'offset':off,'length':len(d),'crossings':(off+len(d)-1)//B})
for i,x in enumerate(banks):(out/f'bank_{M["data_start_bank"]+i:04d}.bin').write_bytes(x)
(out/'bank_table.bin').write_bytes(banktab);(out/'ptr_hi_table.bin').write_bytes(ptrhi)
# Exact-cycle selector patch. Entry invariant: HL=6000+C, B=0.
patch=bytes.fromhex('cb f5 7e cb ed 66 68 32 fe d3 32 00 68 00 cd 02 d3');assert len(patch)==17
(out/'runtime_patch.bin').write_bytes(patch);(out/'placement.json').write_text(json.dumps({'extent':end,'used_banks':used,'placement':placement},indent=2)+'\n')
print(out)
