#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,struct,shutil
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent; B=8192
M=json.loads((HERE/'manifest.json').read_text()); data=(HERE/'logical_frames.fst1').read_bytes()
assert hashlib.sha256(data).hexdigest()==M['logical_file_sha256'] and data[:4]==b'FST1'
n=struct.unpack_from('<H',data,4)[0]; assert n==M['frames']; p=6; rec=[]
for _ in range(n):
 ln=struct.unpack_from('<H',data,p)[0];p+=2;x=bytearray(data[p:p+ln]);p+=ln;assert x and not (x[0]&0x80);rec.append(x)
assert p==len(data)
out=ROOT/'build/forest_screen2';shutil.rmtree(out,ignore_errors=True);out.mkdir(parents=True)
banks=[bytearray(b'\xff'*B)];pos=0
for i,x in enumerate(rec):
 if len(x)>B: raise SystemExit('forest record exceeds bank')
 if pos+len(x)>B:
  # previous physical record must announce next-bank continuation
  pbanks=banks[-1]; # locate previous record start by scanning saved marker
  if i==0: raise SystemExit('first record overflow')
  prev_start=prev_positions[-1][1]; pbanks[prev_start] |= 0x80
  banks.append(bytearray(b'\xff'*B));pos=0
 if 'prev_positions' not in globals(): prev_positions=[]
 prev_positions.append((len(banks)-1,pos))
 banks[-1][pos:pos+len(x)]=x;pos+=len(x)
# Historical final record also carries the next-bank bit; preserve it even though
# no subsequent FOREST frame is consumed.
if M.get('terminal_continuation'):
 last_bank,last_start=prev_positions[-1]; banks[last_bank][last_start] |= 0x80
assert len(banks)==len(M['physical_bank_sequence']),len(banks)
for bankno,x in zip(M['physical_bank_sequence'],banks):(out/f'bank_{bankno:04d}.bin').write_bytes(x)
for n,k in [('screen2_patterns.bin','patterns_sha256'),('screen2_colors.bin','colors_sha256')]:
 x=(HERE/n).read_bytes();assert len(x)==0x1800 and hashlib.sha256(x).hexdigest()==M[k];(out/n).write_bytes(x)
print(out)
