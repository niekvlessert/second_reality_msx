#!/usr/bin/env python3
from pathlib import Path
import struct,json,hashlib
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent; OUT=ROOT/'build/phase_a_records'; OUT.mkdir(parents=True,exist_ok=True); B=8192
m=json.loads((HERE/'manifest.json').read_text()); d=(HERE/m['asset']).read_bytes()
assert d[:4]==b'PHA1' and struct.unpack_from('<H',d,4)[0]==2
count=struct.unpack_from('<H',d,6)[0]; assert count==m['logical_frame_count']==10
p=8; frames=[]
for _ in range(count):
 n=struct.unpack_from('<I',d,p)[0];p+=4; frames.append(d[p:p+n]);p+=n
assert p==len(d)
# Parse logical records first; there are no bank markers or terminators in PHA1.
def records(raw):
 q=0; out=[]
 while q<len(raw):
  assert q+3<=len(raw); addr=raw[q]|(raw[q+1]<<8); ln=raw[q+2];q+=3
  assert 1<=ln<=m['literal_max'] and q+ln<=len(raw)
  out.append(raw[q-3:q+ln]);q+=ln
 assert q==len(raw);return out
bank=466; starts=[]; written={}
for fi,raw in enumerate(frames):
 starts.append(bank); rr=records(raw); ri=0
 while True:
  image=bytearray(b'\xff'*B); off=0
  while ri<len(rr):
   rec=rr[ri]
   # If this is not the final logical record, the current bank must retain 5 bytes
   # for the stream continuation footer when the following complete record does not fit.
   if off+len(rec)>B-3: break
   if ri+1<len(rr) and off+len(rec)+len(rr[ri+1])>B-5:
    # Current record still fits before a continuation footer; commit it, then continue next bank.
    assert off+len(rec)<=B-5
    image[off:off+len(rec)]=rec;off+=len(rec);ri+=1
    break
   image[off:off+len(rec)]=rec;off+=len(rec);ri+=1
  if ri<len(rr):
   next_bank=bank+1; assert (next_bank>>8)==1
   image[off:off+5]=bytes([0,0,0,0xFE,next_bank&255]);off+=5
  else:
   image[off:off+3]=b'\x00\x00\x00';off+=3
  written[bank]=bytes(image); (OUT/f'bank_{bank:04d}.bin').write_bytes(image)
  bank+=1
  if ri==len(rr): break
assert bank==478 and starts==m['frame_start_banks'],(bank,starts)
for b in range(466,478):
 got=hashlib.sha256(written[b]).hexdigest(); exp=m['expected_reference_bank_sha256'][str(b)]; assert got==exp,(b,got,exp)
(OUT/'frame_start_bank_lows.bin').write_bytes(bytes(x&255 for x in starts))
tick=(HERE/'tick_map.bin').read_bytes(); pals=(HERE/'collapse_palettes.bin').read_bytes(); board=(HERE/'board_palette.bin').read_bytes(); beg=(HERE/'beg_palette.bin').read_bytes()
assert len(tick)==256 and len(pals)==320 and len(board)==32 and len(beg)==32
ctrl=tick+bytes(x&255 for x in starts)+pals+board+beg
assert len(ctrl)==650
(OUT/'controller_tables.bin').write_bytes(ctrl)
(OUT/'report.json').write_text(json.dumps({'logical_frames':count,'physical_banks':12,'frame_start_banks':starts,'frame_start_bank_lows':[x&255 for x in starts],'all_reference_bank_hashes_match':True},indent=2)+'\n')
print('generated Phase A: 10 logical frames -> 12 physical banks; all reference hashes match')
