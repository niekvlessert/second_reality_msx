#!/usr/bin/env python3
from pathlib import Path
import json, hashlib, struct
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'manifest.json').read_text())
OUT=ROOT/'build/legacy_vdp_455_465'; OUT.mkdir(parents=True,exist_ok=True)
B=M['bank_size']; FF=0xff

def encode_rle(raw: bytes) -> bytes:
    out=bytearray(); i=0; n=len(raw)
    while i<n:
        run=1
        while i+run<n and raw[i+run]==raw[i] and run<127: run+=1
        if run>=3:
            out += bytes((0x80+(run-1), raw[i])); i += run; continue
        start=i; i += run
        while i<n and i-start<128:
            run=1
            while i+run<n and raw[i+run]==raw[i] and run<127: run+=1
            if run>=3: break
            take=min(run,128-(i-start)); i += take
            if take<run: break
        lit=raw[start:i]; out.append(len(lit)-1); out += lit
    out.append(0xff)
    return bytes(out)

def read_ldr(path: Path):
    d=path.read_bytes(); p=0
    if d[:4]!=b'LDR1': raise SystemExit(f'bad LDR1 magic: {path}')
    p=4; nf=struct.unpack_from('<H',d,p)[0]; p+=2; frames=[]
    for _ in range(nf):
        nr=struct.unpack_from('<H',d,p)[0]; p+=2; recs=[]
        for _ in range(nr):
            skip,n=struct.unpack_from('<HB',d,p); p+=3
            lit=d[p:p+n]; p+=n
            if len(lit)!=n: raise SystemExit('truncated LDR1')
            recs.append((skip,lit))
        frames.append(recs)
    if p!=len(d): raise SystemExit(f'LDR1 trailing bytes: {path}')
    return frames

def emit_delta(frames):
    o=bytearray()
    for recs in frames:
        for skip,lit in recs:
            o += struct.pack('<HB',skip,len(lit)); o += lit
        o += b'\xff\xff\x00'
    return bytes(o)

banks={b:bytearray([FF])*B for b in M['physical_banks']}
for ent in M['preloads']:
    raw=(HERE/'assets'/f"{ent['name']}_vdp_27136.bin").read_bytes()
    if len(raw)!=ent['raw_bytes'] or hashlib.sha256(raw).hexdigest()!=ent['raw_sha256']: raise SystemExit(f"raw asset mismatch {ent['name']}")
    enc=encode_rle(raw)
    if len(enc)!=ent['encoded_bytes']: raise SystemExit(f"RLE length mismatch {ent['name']}: {len(enc)} != {ent['encoded_bytes']}")
    pos=0
    for b in ent['banks']:
        take=min(B,len(enc)-pos)
        if take>0: banks[b][:take]=enc[pos:pos+take]; pos+=take
    if pos!=len(enc): raise SystemExit(f"RLE does not fit declared banks: {ent['name']}")
for b,key in [(459,'delta459'),(462,'delta462')]:
    ent=M[key]; frames=read_ldr(HERE/ent['logical_asset']); enc=emit_delta(frames)
    if len(enc)!=ent['meaningful_bytes']: raise SystemExit(f'{key} length mismatch {len(enc)}')
    banks[b][:len(enc)]=enc
for b,buf in banks.items():
    data=bytes(buf); sha=hashlib.sha256(data).hexdigest(); exp=M['expected_bank_sha256'][str(b)]
    if sha!=exp: raise SystemExit(f'bank {b} SHA mismatch {sha} != {exp}')
    (OUT/f'bank_{b:04d}.bin').write_bytes(data)
(OUT/'report.json').write_text(json.dumps({'status':'PASS','banks':len(banks),'preload_raw_bytes':sum(x['raw_bytes'] for x in M['preloads']),'delta_frames':M['delta459']['frames']+M['delta462']['frames']},indent=2)+'\n')
print('legacy_vdp_455_465: PASS')
