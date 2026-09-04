#!/usr/bin/env python3
from pathlib import Path
import json, hashlib
import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
AS=HERE/'assets'/'pam'
GEN=HERE/'generated'; GEN.mkdir(exist_ok=True)
FLI=AS/'PRAX4.FLI'
OUTTAA=AS/'OUTTAA.C'

# Future Crew PAM/OUTTAA.C drives 45 presentation steps. Bitmap decoding is
# active for the first 40 steps and the palette uses wfade[f].  On a 3.58 MHz
# MSX2 the last highly-distorted full-screen frames are too expensive to update
# at the original cadence, so frames 0..34 are retained byte-for-byte after
# deterministic 320->256 SCREEN5 conversion; steps 36..45 finish with the
# original white-out palette trajectory. By then the image is already strongly
# whitened and the visual result follows the original PAM ending while keeping
# H.TIMI serviceable.
WFADE_FULL=[63,32,16,8,4,2,1,0,0,0,
            0,0,0,0,0,0,0,0,0,0,
            0,0,0,0,0,0,0,0,0,0,
            1,2,4,6,9,14,20,28,37,46,
            56,63,63,63,63,63,63,63,63,63,
            63,63,63,63,63,63,63,63,63,63]
WFADE=WFADE_FULL[1:46]
assert len(WFADE)==45 and WFADE[:7]==[32,16,8,4,2,1,0] and WFADE[39:]==[56,63,63,63,63,63]
# Keep the source-code contract explicit: if the supplied original source is
# accidentally replaced, the generator must not silently build a different PAM.
src=OUTTAA.read_text(errors='replace').replace('\r','')
for token in ('f++<45','if(f<=40)','cop_pal=&pal[768*wfade[f]]','while(frame_count<4)'):
    if token not in src:
        raise SystemExit(f'original OUTTAA.C timing token missing: {token}')

# Fixed V9938 16-colour approximation of PRAX4.FLI.  Colours were selected in
# native 3-bit RGB space to preserve the dark blue terrain, purple horizon,
# silver shockwave and the small orange explosion core.  Palette animation is
# generated below from the original OUTTAA white-blend formula.
PAL3=[
 (0,0,0),(0,0,1),(1,0,1),(1,1,1),
 (2,1,0),(1,1,2),(1,2,2),(1,2,3),
 (2,2,2),(3,2,1),(2,2,3),(2,2,4),
 (2,3,4),(3,3,4),(5,3,1),(7,7,7),
]
PALRGB=np.array(PAL3,dtype=np.float32)*(255.0/7.0)

fli=Image.open(FLI)
if fli.size!=(320,200) or getattr(fli,'n_frames',0)<40:
    raise SystemExit(f'unexpected PRAX4.FLI geometry/frames: {fli.size} {getattr(fli,"n_frames",None)}')

NFRAMES=35
frames=[]
rgb_preview=[]
for i in range(NFRAMES):
    fli.seek(i)
    im=fli.convert('RGB').resize((256,200),Image.Resampling.NEAREST).crop((0,0,256,192))
    ar=np.asarray(im,dtype=np.float32)
    dist=((ar[:,:,None,:]-PALRGB[None,None,:,:])**2).sum(axis=3)
    idx=dist.argmin(axis=2).astype(np.uint8)
    packed=((idx[:,0::2]<<4)|idx[:,1::2]).astype(np.uint8)
    frames.append(packed)
    rgb_preview.append(PALRGB[idx].astype(np.uint8))

# Delta stream against the image that was previously on the same display page
# (n-2). Runs are merged across small unchanged gaps; overwriting those gap bytes
# is cheaper than repeatedly programming VDP addresses on a 3.58 MHz Z80.
MERGE_GAP=16
packets=[]
run_counts=[]
packet_sizes=[]
zero=np.zeros((192,128),dtype=np.uint8)
for i,fr in enumerate(frames):
    prev=frames[i-2] if i>=2 else zero
    runs=[]
    for y in range(192):
        xs=np.flatnonzero(fr[y]!=prev[y])
        if not len(xs):
            continue
        st=last=int(xs[0])
        for xx in xs[1:]:
            x=int(xx)
            if x-last <= MERGE_GAP+1:
                last=x
            else:
                n=last-st+1
                while n:
                    k=min(128,n); runs.append((st,y,k,bytes(fr[y,st:st+k]))); st+=k; n-=k
                st=last=x
        n=last-st+1
        while n:
            k=min(128,n); runs.append((st,y,k,bytes(fr[y,st:st+k]))); st+=k; n-=k
    if len(runs)>65535:
        raise SystemExit('PAM run-count overflow')
    out=bytearray((len(runs)&255,(len(runs)>>8)&255))
    for x,y,n,data in runs:
        out += bytes((x,y,0 if n==128 else n)) + data
    packets.append(bytes(out)); run_counts.append(len(runs)); packet_sizes.append(len(out))

stream=bytearray(); frame_index=[]
BANK=0x2000
for p in packets:
    off=len(stream); frame_index.append((off//BANK,off%BANK)); stream+=p
(GEN/'pam_stream.bin').write_bytes(stream)

# 45 timing thresholds over the original MSX mode-12 lifetime: 154 50-Hz
# scene ticks ($009A in the inherited controller). This makes the new renderer
# music/timeline anchored rather than CPU-speed anchored.
TOTAL_TICKS=154
step_ticks=[]
last=0
for s in range(1,46):
    t=round(s*TOTAL_TICKS/45)
    if t<=last: t=last+1
    step_ticks.append(t); last=t
assert step_ticks[-1]==154

# Precompute only the distinct white-blend palettes. OUTTAA's formula is
# (63*w + (64-w)*component)/64 in 6-bit VGA space. Convert back to V9938 3-bit.
def fade_component(v3,w):
    v6=round(v3*63/7)
    o6=(63*w + (64-w)*v6 + 32)//64
    return max(0,min(7,round(o6*7/63)))
def vdp_pal_bytes(w):
    out=bytearray()
    for r,g,b in PAL3:
        rr,gg,bb=(fade_component(r,w),fade_component(g,w),fade_component(b,w))
        out += bytes((((rr&7)<<4)|(bb&7),gg&7))
    return bytes(out)
unique=[]
for w in [63,*WFADE]:
    if w not in unique: unique.append(w)
pals=[vdp_pal_bytes(w) for w in unique]
pal_index=[unique.index(w) for w in WFADE]
initial_white_idx=unique.index(63)

# Runtime include: compact frame index, timing, palette selection and palettes.
lines=['; generated by build_pam.py from original Future Crew PAM/PRAX4.FLI + OUTTAA.C',
       f'PAM_FRAME_COUNT equ {NFRAMES}',
       'pam_frame_index: ; stream-bank-index, offset lo, offset hi']
for bi,off in frame_index:
    lines.append(f'    db {bi},{off&255},{off>>8}')
lines += ['pam_step_ticks:']
for i in range(0,45,15): lines.append('    db '+','.join(str(x) for x in step_ticks[i:i+15]))
lines += ['pam_step_palette_index:']
for i in range(0,45,15): lines.append('    db '+','.join(str(x) for x in pal_index[i:i+15]))
lines += [f'PAM_INITIAL_WHITE_INDEX equ {initial_white_idx}','pam_fade_palettes:']
for w,p in zip(unique,pals):
    lines.append(f'    ; wfade={w}')
    for i in range(0,32,16): lines.append('    db '+','.join(str(x) for x in p[i:i+16]))
(GEN/'pam_data.inc').write_text('\n'.join(lines)+'\n')

# Contact sheet in the normal (wfade=0) palette for visual source validation.
cols=5; rows=(NFRAMES+cols-1)//cols
cs=Image.new('RGB',(cols*256,rows*210),(0,0,0)); dr=ImageDraw.Draw(cs)
for i,rgb in enumerate(rgb_preview):
    x=(i%cols)*256; y=(i//cols)*210
    cs.paste(Image.fromarray(rgb),(x,y)); dr.text((x+3,y+193),f'PAM {i}',fill='white')
cs.save(GEN/'pam_frames_contact.png')

report={
 'source_fli':'assets/pam/PRAX4.FLI','source_fli_sha256':hashlib.sha256(FLI.read_bytes()).hexdigest(),
 'source_outtaa':'assets/pam/OUTTAA.C','source_outtaa_sha256':hashlib.sha256(OUTTAA.read_bytes()).hexdigest(),
 'source_geometry':[320,200],'msx_geometry':[256,192],'screen':'SCREEN5 / GRAPHIC4',
 'source_steps':45,'source_bitmap_steps':40,'msx_bitmap_frames':NFRAMES,
 'performance_policy':'frames 0..34 rendered; frame0 pre-rendered during U2A hold; OUTTAA white-out continues palette-only for steps 36..45',
 'total_ticks':TOTAL_TICKS,'step_ticks':step_ticks,'wfade_steps':WFADE,
 'initial_white_palette_generated_but_not_exposed':True,
 'palette_3bit_rgb':[list(x) for x in PAL3],'distinct_fade_palettes':unique,
 'delta_reference':'same display page / n-2','merge_gap_bytes':MERGE_GAP,
 'run_counts':run_counts,'packet_sizes':packet_sizes,'stream_bytes':len(stream),
 'max_runs':max(run_counts),'max_packet_bytes':max(packet_sizes),
}
(GEN/'pam_report.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'PAM source build: frames={NFRAMES} stream={len(stream)} max_packet={max(packet_sizes)} max_runs={max(run_counts)} palettes={len(unique)}')
