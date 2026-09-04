#!/usr/bin/env python3
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
SRC=ROOT/'name_frames.bin'; OUT=ROOT/'generated'; OUT.mkdir(exist_ok=True)
FRAME=768; START=432; BANK=8192; FIRST_BANK=953
names=SRC.read_bytes(); assert len(names)%FRAME==0
allf=[names[i:i+FRAME] for i in range(0,len(names),FRAME)]; frames=allf[START:]
def raw(f): return bytearray([1])+bytearray(f)
def delta(prev,cur,gap=2,maxlen=64):
 idx=[i for i,(a,b) in enumerate(zip(prev,cur)) if a!=b]
 if not idx:return bytearray([0,0])
 spans=[];a=idx[0];b=a+1
 for x in idx[1:]:
  if x-b<=gap and x-a<maxlen:b=x+1
  else:spans.append((a,b));a=x;b=x+1
 spans.append((a,b))
 if len(spans)>255:return raw(cur)
 r=bytearray([0,len(spans)&255])
 for a,b in spans:
  ln=b-a;hdr=a|((ln-1)<<10);r+=bytes([hdr&255,(hdr>>8)&255])+cur[a:b]
 return raw(cur) if len(r)>=769 else r
recs=[raw(f) if i<2 else delta(frames[i-2],f) for i,f in enumerate(frames)]
banks=[];cur=bytearray();starts=[]
for r in recs:
 if cur and len(cur)+len(r)>BANK:
  cur[starts[-1][1]]|=0x80;cur+=b'\xff'*(BANK-len(cur));banks.append(bytes(cur));cur=bytearray()
 starts.append((len(banks),len(cur)));cur+=r
if cur:cur+=b'\xff'*(BANK-len(cur));banks.append(bytes(cur))
blob=b''.join(banks); (OUT/'delta_banks.bin').write_bytes(blob)
rep={'source_start_frame':START,'frames':len(frames),'record_banks':len(banks),'first_bank':FIRST_BANK,'sha256':hashlib.sha256(blob).hexdigest()}
(OUT/'report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
