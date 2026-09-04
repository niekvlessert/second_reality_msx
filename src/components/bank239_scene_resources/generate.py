#!/usr/bin/env python3
from pathlib import Path
import csv,hashlib,json
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent; B=8192
M=json.loads((HERE/'manifest.json').read_text())
bank=bytearray([0xFF])*B
# 256 records x 6 source-readable bytes.
rows=list(csv.DictReader((HERE/'scene_params.csv').open()))
if len(rows)!=M['parameter_table']['records']: raise SystemExit('bank239 parameter row count mismatch')
t=bytearray()
for i,r in enumerate(rows):
 if int(r['index'])!=i: raise SystemExit('bank239 parameter index mismatch')
 t += bytes(int(r[f'p{j}'],16) for j in range(6))
if len(t)!=M['parameter_table']['bytes'] or hashlib.sha256(t).hexdigest()!=M['parameter_table']['sha256']: raise SystemExit('bank239 parameter table mismatch')
bank[:len(t)]=t
# Actual C29F sparse-VRAM ABI: LE16 skip, U8 literal count, literals; FFFF00 ends.
s=bytearray()
for r in M['records']:
 skip=int(r['skip']); data=bytes.fromhex(r['data_hex'])
 if not 0<=skip<=0xFFFF or len(data)>0xFF: raise SystemExit('bank239 sparse record out of range')
 s += skip.to_bytes(2,'little') + bytes([len(data)]) + data
s += b'\xFF\xFF\x00'
sm=M['sparse_vdp_stream']
if len(s)!=sm['encoded_bytes'] or hashlib.sha256(s).hexdigest()!=sm['sha256']: raise SystemExit('bank239 sparse stream mismatch')
bank[sm['offset']:sm['end_exclusive']]=s
OUT=ROOT/'build/bank239_scene_resources'; OUT.mkdir(parents=True,exist_ok=True)
(OUT/'scene_params.bin').write_bytes(t); (OUT/'sparse_vdp.stream').write_bytes(s); (OUT/'bank_0239.bin').write_bytes(bank)
print('bank239_scene_resources: PASS')
