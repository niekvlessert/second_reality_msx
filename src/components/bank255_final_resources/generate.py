#!/usr/bin/env python3
from pathlib import Path
import csv,hashlib,json
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent; B=8192
M=json.loads((HERE/'manifest.json').read_text()); bank=bytearray([M['blank_fill']])*B

def palettes(path,count):
 rows=list(csv.DictReader(path.open()));
 if len(rows)!=count: raise SystemExit(f'{path.name}: palette count mismatch')
 out=bytearray()
 for i,r in enumerate(rows):
  if int(r['palette'])!=i: raise SystemExit(f'{path.name}: palette index mismatch')
  for c in range(16):
   x=bytes.fromhex(r[f'c{c}']);
   if len(x)!=2: raise SystemExit(f'{path.name}: color size mismatch')
   out+=x
 return bytes(out)
pa=palettes(HERE/'palettes_0000_32x32.csv',M['palettes_a']['count'])
if hashlib.sha256(pa).hexdigest()!=M['palettes_a']['sha256']: raise SystemExit('bank255 palettes A mismatch')
bank[0:0x400]=pa
for meta in M['sparse_vdp_streams']:
 obj=json.loads((HERE/f"sparse_stream_{meta['index']}.json").read_text()); s=bytearray()
 for r in obj['records']:
  skip=int(r['skip']); data=bytes.fromhex(r['data_hex'])
  if len(data)>255: raise SystemExit('bank255 sparse literal too long')
  s += skip.to_bytes(2,'little')+bytes([len(data)])+data
 s += b'\xFF\xFF\x00'
 if len(s)!=meta['encoded_bytes'] or hashlib.sha256(s).hexdigest()!=meta['sha256']: raise SystemExit(f"bank255 stream {meta['index']} mismatch")
 bank[meta['offset']:meta['end_exclusive']]=s
pb=palettes(HERE/'palettes_1569_24x32.csv',M['palettes_b']['count'])
if hashlib.sha256(pb).hexdigest()!=M['palettes_b']['sha256']: raise SystemExit('bank255 palettes B mismatch')
bank[0x1569:0x1869]=pb
rows=list(csv.DictReader((HERE/'lookup_1869_154.csv').open())); lu=bytearray()
for i,r in enumerate(rows):
 if int(r['index'])!=i: raise SystemExit('bank255 lookup index mismatch')
 lu.append(int(r['value'],16))
if len(lu)!=M['lookup']['count'] or hashlib.sha256(lu).hexdigest()!=M['lookup']['sha256']: raise SystemExit('bank255 lookup mismatch')
bank[0x1869:0x1903]=lu
OUT=ROOT/'build/bank255_final_resources'; OUT.mkdir(parents=True,exist_ok=True); (OUT/'bank_0255.bin').write_bytes(bank)
print('bank255_final_resources: PASS')
