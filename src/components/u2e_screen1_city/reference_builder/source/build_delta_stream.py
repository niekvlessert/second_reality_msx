from pathlib import Path
import json, struct, statistics
ROOT=Path(__file__).resolve().parent.parent
B=ROOT/'build'
src=(B/'dynamic20_payload_stable.bin') if (B/'dynamic20_payload_stable.bin').exists() else (B/'dynamic20_payload.bin')
raw=src.read_bytes()
FS=2848; N=601; MERGE_GAP=4
assert len(raw)==FS*N
frames=[raw[i*FS:(i+1)*FS] for i in range(N)]
# SCREEN1 logical record sections are discontiguous in VRAM, so never merge across these boundaries.
BOUNDS=(0,2048,2816,2848)

def runs_for(prev,cur):
    out=[]
    for lo,hi in zip(BOUNDS[:-1],BOUNDS[1:]):
        diffs=[i for i in range(lo,hi) if prev[i]!=cur[i]]
        if not diffs: continue
        s=p=diffs[0]
        for j in diffs[1:]:
            # span <=256 because length byte 0 encodes 256
            if j-p-1 <= MERGE_GAP and j-s < 256:
                p=j
            else:
                out.append((s,p+1)); s=p=j
        out.append((s,p+1))
    return out

stream=bytearray(); ptrs=[]; reps=[]
for i,cur in enumerate(frames):
    ptrs.append(len(stream))
    if i<2:
        stream.append(0) # FULL seed
        stream += cur
        reps.append({'frame':i,'type':'full','stored_bytes':1+FS,'write_bytes':FS,'runs':1})
        continue
    rs=runs_for(frames[i-2],cur)
    if len(rs)>255: raise RuntimeError((i,len(rs)))
    rec=bytearray([1,len(rs)])
    write_bytes=0
    for s,e in rs:
        ln=e-s
        assert 1<=ln<=256
        rec += struct.pack('<H',s)
        rec.append(0 if ln==256 else ln)
        rec += cur[s:e]
        write_bytes += ln
    # Safety fallback to full if a pathological delta grows larger.
    if len(rec) >= 1+FS:
        rec=bytearray([0])+bytearray(cur)
        typ='full'; rcount=1; write_bytes=FS
    else:
        typ='delta'; rcount=len(rs)
    stream += rec
    reps.append({'frame':i,'type':typ,'stored_bytes':len(rec),'write_bytes':write_bytes,'runs':rcount})

# Byte-exact offline reconstruction through the same n-2 model.
recon=[None]*N
for i,off in enumerate(ptrs):
    pos=off; typ=stream[pos]; pos+=1
    if typ==0:
        recon[i]=bytes(stream[pos:pos+FS]); pos+=FS
    else:
        base=bytearray(recon[i-2]); nr=stream[pos];pos+=1
        for _ in range(nr):
            s=stream[pos]|(stream[pos+1]<<8); ln=stream[pos+2] or 256; pos+=3
            base[s:s+ln]=stream[pos:pos+ln];pos+=ln
        recon[i]=bytes(base)
    if recon[i]!=frames[i]: raise RuntimeError(f'reconstruction mismatch frame {i}')

(B/'delta2_stream.bin').write_bytes(stream)
(B/'delta2_ptrs.bin').write_bytes(b''.join(struct.pack('<I',p) for p in ptrs))
(B/'delta2_frame_report.json').write_text(json.dumps(reps,indent=2)+'\n')
vals=[r['stored_bytes'] for r in reps[2:]]; writes=[r['write_bytes'] for r in reps[2:]]; runs=[r['runs'] for r in reps[2:] if r['type']=='delta']
summary={
 'frames':N,'frame_size':FS,'merge_gap':MERGE_GAP,
 'raw_bytes':len(raw),'delta_stream_bytes':len(stream),
 'ratio_pct':100*len(stream)/len(raw),
 'saved_bytes':len(raw)-len(stream),
 'full_records':sum(r['type']=='full' for r in reps),
 'delta_records':sum(r['type']=='delta' for r in reps),
 'avg_delta_record_bytes':sum(vals)/len(vals),'median_delta_record_bytes':statistics.median(vals),'max_delta_record_bytes':max(vals),
 'avg_vram_write_bytes':sum(writes)/len(writes),'median_vram_write_bytes':statistics.median(writes),'max_vram_write_bytes':max(writes),
 'avg_runs':sum(runs)/len(runs),'max_runs':max(runs),
 'offline_reconstruction':'601/601 byte-exact'
}
(B/'delta2_report.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
