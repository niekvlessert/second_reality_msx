#!/usr/bin/env python3
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'manifest.json').read_text())
OUT=ROOT/'build/final_preload_251_252';OUT.mkdir(parents=True,exist_ok=True)
raw=(HERE/M['raw_asset']).read_bytes()
if len(raw)!=M['raw_bytes'] or hashlib.sha256(raw).hexdigest()!=M['raw_sha256']:
    raise SystemExit('final preload raw asset mismatch')
def encode_rle(raw: bytes) -> bytes:
    out=bytearray();i=0;n=len(raw)
    while i<n:
        run=1
        while i+run<n and raw[i+run]==raw[i] and run<127: run+=1
        if run>=3:
            out += bytes((0x80+(run-1),raw[i]));i+=run;continue
        start=i;i+=run
        while i<n and i-start<128:
            run=1
            while i+run<n and raw[i+run]==raw[i] and run<127: run+=1
            if run>=3: break
            take=min(run,128-(i-start));i+=take
            if take<run: break
        lit=raw[start:i];out.append(len(lit)-1);out+=lit
    out.append(0xff)
    return bytes(out)
enc=encode_rle(raw)
if len(enc)!=M['placement']['encoded_bytes'] or hashlib.sha256(enc).hexdigest()!=M['encoded_sha256']:
    raise SystemExit('final preload RLE round-trip mismatch')
(OUT/'final_preload.rle').write_bytes(enc)
(OUT/'report.json').write_text(json.dumps({'status':'PASS','raw_bytes':len(raw),'encoded_bytes':len(enc),'sha256':hashlib.sha256(enc).hexdigest()},indent=2)+'\n')
print('final_preload_251_252: PASS')
