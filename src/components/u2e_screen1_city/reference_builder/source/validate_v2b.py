from pathlib import Path
import json, numpy as np
ROOT=Path(__file__).resolve().parent.parent
B=ROOT/'build'
raw=np.load(B/'raw_patterns_all.npy')
cls=np.load(B/'raw_classes_all.npy')
payload=(B/'dynamic20_payload.bin').read_bytes()
rom=(ROOT/'output'/'SECOND_REALITY_U2E_SCREEN1_CITY_V2B_DEPTHCOLOR_ASCII8_2MB.rom').read_bytes()
FS=2848; N=601
COLOR_BYTES={1:0x41,2:0x51,3:0x71,4:0xF1}
assert raw.shape==cls.shape==(N,768)
assert len(payload)==N*FS
assert len(rom)==2*1024*1024
bad=[]
for fi in range(N):
    f=payload[fi*FS:(fi+1)*FS]
    pats=f[:2048]; names=f[2048:2816]; colors=f[2816:2848]
    if len(colors)!=32: bad.append((fi,'color_length')); continue
    for ti,(srcpat,c) in enumerate(zip(raw[fi],cls[fi])):
        srcpat=int(srcpat); c=int(c); idx=names[ti]
        outpat=int.from_bytes(pats[idx*8:idx*8+8],'big')
        if srcpat and c not in COLOR_BYTES:
            bad.append((fi,ti,'bad_class',c)); break
        if srcpat and colors[idx//8] != COLOR_BYTES[c]:
            bad.append((fi,ti,'group_mismatch',c,idx,colors[idx//8])); break
        if not srcpat and outpat != 0:
            bad.append((fi,ti,'blank_not_blank',idx)); break
if bad:
    raise SystemExit(f'validation failed: {bad[:10]}')
q=json.loads((B/'dynamic20_report.json').read_text())
assert q['legal_grouping_frames']==601
assert q['lit_preserved_pct']>=95.0
print(json.dumps({'frames':N,'logical_frame_bytes':FS,'rom_bytes':len(rom),'legal_grouping_frames':601,'lit_preserved_pct':q['lit_preserved_pct'],'result':'PASS'},indent=2))
