#!/usr/bin/env python3
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'manifest.json').read_text()); B=M['bank_size']; S=M['frame_bytes']; P=M['frames_per_bank']
OUT=ROOT/'build/techno_frame_streams'; OUT.mkdir(parents=True,exist_ok=True)
for old in OUT.glob('bank_*.bin'): old.unlink()
written=[]
for e in M['streams']:
    if 'static_asset' in e:
        x=(HERE/'assets'/e['static_asset']).read_bytes(); assert hashlib.sha256(x).hexdigest()==e['static_sha256']
        buf=x+b'\xff'*(len(e['static_banks'])*B-len(x)); assert len(buf)==len(e['static_banks'])*B
        for i,b in enumerate(e['static_banks']): (OUT/f'bank_{b:04d}.bin').write_bytes(buf[i*B:(i+1)*B]); written.append(b)
    raw=(HERE/'assets'/e['frame_asset']).read_bytes(); assert hashlib.sha256(raw).hexdigest()==e['frame_sha256']; assert len(raw)==e['frames']*S
    if e.get('packing')=='continuous_raw_stream':
        nb=(len(raw)+B-1)//B
        assert nb==e['frame_bank_count']
        packed=raw+b'\xff'*(nb*B-len(raw))
        for i in range(nb):
            b=e['frame_first']+i
            (OUT/f'bank_{b:04d}.bin').write_bytes(packed[i*B:(i+1)*B]); written.append(b)
    else:
        nb=(e['frames']+P-1)//P
        for i in range(nb):
            take=min(P,e['frames']-i*P); chunk=raw[i*P*S:(i*P+take)*S]; bank=chunk+b'\xff'*(B-len(chunk)); assert len(bank)==B
            b=e['frame_first']+i; (OUT/f'bank_{b:04d}.bin').write_bytes(bank); written.append(b)
assert sorted(written)==M['promoted_physical_banks']
blob=b''.join((OUT/f'bank_{b:04d}.bin').read_bytes() for b in sorted(written))
(OUT/'generated_concat.sha256').write_text(hashlib.sha256(blob).hexdigest()+"\n")
print(f"regenerated {len(written)} TECHNO banks from semantic assets")
