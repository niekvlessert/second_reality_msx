#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,struct

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'build/cube_screen2_delta'; OUT.mkdir(parents=True,exist_ok=True)
B=8192
m=json.loads((HERE/'manifest.json').read_text())
raw=(HERE/m['asset']).read_bytes()
if hashlib.sha256(raw).hexdigest()!=m['asset_sha256']:
    raise SystemExit('cube semantic asset SHA mismatch')
if raw[:4]!=b'CUB1': raise SystemExit('bad CUB1 magic')
ver,count=struct.unpack_from('<HH',raw,4)
if ver!=1 or count!=m['frame_count']: raise SystemExit(('CUB1 header',ver,count))
pos=8; frames=[]; bulk=delta=runs=literals=0
for fi in range(count):
    if pos+2>len(raw): raise SystemExit(f'truncated frame length {fi}')
    n=struct.unpack_from('<H',raw,pos)[0]; pos+=2
    rec=raw[pos:pos+n]; pos+=n
    if len(rec)!=n or not rec: raise SystemExit(f'truncated/empty frame {fi}')
    flags=rec[0]
    if flags&0x80 or flags&~1: raise SystemExit(f'frame {fi}: semantic flags must not carry bank bit: {flags:02x}')
    if flags&1:
        if len(rec)!=769: raise SystemExit(f'frame {fi}: bulk size {len(rec)}')
        bulk+=1
    else:
        if len(rec)<2: raise SystemExit(f'frame {fi}: short delta')
        rc=rec[1]; p=2
        for ri in range(rc):
            if p+2>len(rec): raise SystemExit(f'frame {fi}: truncated run {ri}')
            e,d=rec[p],rec[p+1]; p+=2
            ln=(d>>2)+1; dst=(d&3)*256+e
            if dst+ln>768: raise SystemExit(f'frame {fi}: delta outside 768-byte G2 name table: {dst}+{ln}')
            if p+ln>len(rec): raise SystemExit(f'frame {fi}: truncated literal {ri}')
            p+=ln; runs+=1; literals+=ln
        if p!=len(rec): raise SystemExit(f'frame {fi}: trailing semantic bytes {len(rec)-p}')
        delta+=1
    frames.append(rec)
if pos!=len(raw): raise SystemExit(f'CUB1 trailing bytes: {len(raw)-pos}')

# Recreate the historical physical layout without storing physical bank images.
# Complete frame records are packed greedily. When the next record does not fit,
# bit 7 is set on the previous frame and playback continues in the next bank from
# the explicit controller bank table.
banks=[int(x) for x in m['bank_sequence']]
outbanks=[]; cur=bytearray(b'\xff'*B); used=0; last_flag=None; bank_frame_counts=[]; nframes=0
for fi,rec in enumerate(frames):
    if len(rec)>B: raise SystemExit(f'frame {fi} larger than bank')
    if used+len(rec)>B:
        if last_flag is None: raise SystemExit(f'frame {fi}: no previous record to mark continuation')
        cur[last_flag] |= 0x80
        outbanks.append(bytes(cur)); bank_frame_counts.append(nframes)
        cur=bytearray(b'\xff'*B); used=0; last_flag=None; nframes=0
    last_flag=used
    cur[used:used+len(rec)]=rec
    used+=len(rec); nframes+=1
outbanks.append(bytes(cur)); bank_frame_counts.append(nframes)
if len(outbanks)!=len(banks): raise SystemExit(f'cube bank count changed: {len(outbanks)} != {len(banks)}')
for bank,blob in zip(banks,outbanks):
    exp=m['expected_bank_sha256'][str(bank)]
    got=hashlib.sha256(blob).hexdigest()
    if got!=exp: raise SystemExit(f'cube bank {bank} SHA mismatch: {got} != {exp}')
    (OUT/f'bank_{bank:04d}.bin').write_bytes(blob)
# The current controller hardcodes the first bank and uses this low-byte array
# after continuation records. All physical cube banks are in NEO-8 high page 1.
table=bytes(bank&0xff for bank in banks)
(OUT/'bank_table.bin').write_bytes(table)
report={
 'frames':len(frames),'bulk_frames':bulk,'delta_frames':delta,'delta_runs':runs,
 'literal_bytes':literals,'semantic_record_bytes':sum(map(len,frames)),
 'physical_banks':len(banks),'physical_bank_bytes':len(banks)*B,
 'bank_frame_counts':bank_frame_counts,'bank_sequence':banks,
 'bank_table_hex':table.hex(),'asset_sha256':m['asset_sha256']
}
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(f"cube semantic rebuild: {len(frames)} frames -> {len(banks)} banks; {sum(map(len,frames))} record bytes")
