#!/usr/bin/env python3
from pathlib import Path
import csv,json,hashlib
H=Path(__file__).resolve().parent; ROOT=H.parents[2]; M=json.loads((H/'manifest.json').read_text()); B=8192
out=bytearray([0xff])*B
ptr=[]; cursor=4
for si,s in enumerate(M['streams']):
 expected=int(M['pointer_table'][si],16)-0x6000
 if cursor!=expected: raise SystemExit(f'stream {si} placement mismatch: {cursor:04x}!={expected:04x}')
 ptr.append(0x6000+cursor)
 rows=list(csv.DictReader((H/f'stream_{si}.csv').open()))
 if len(rows)!=s['record_count']: raise SystemExit('record count mismatch')
 for ri,r in enumerate(rows):
  if int(r['record'])!=ri: raise SystemExit('record index mismatch')
  v=int(r['vram_address'],16); d=bytes.fromhex(r['literal_hex'])
  if len(d)!=int(r['length']) or not 1<=len(d)<=255: raise SystemExit('literal length mismatch')
  out[cursor:cursor+2]=v.to_bytes(2,'little'); out[cursor+2]=len(d); cursor+=3
  out[cursor:cursor+len(d)]=d; cursor+=len(d)
 out[cursor:cursor+3]=b'\x00\x00\x00'; cursor+=3
 if cursor!=s['end_pointer']-0x6000: raise SystemExit('stream end mismatch')
out[0:2]=ptr[0].to_bytes(2,'little'); out[2:4]=ptr[1].to_bytes(2,'little')
if cursor!=M['used_bytes'] or hashlib.sha256(out[:cursor]).hexdigest()!=M['used_sha256']: raise SystemExit('bank6 semantic source mismatch')
O=ROOT/'build/bank6_vdp_literal_preload'; O.mkdir(parents=True,exist_ok=True); (O/'bank_0006.bin').write_bytes(out)
print(f'bank6_vdp_literal_preload: {cursor} used bytes')
