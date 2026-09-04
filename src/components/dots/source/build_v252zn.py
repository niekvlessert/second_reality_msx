#!/usr/bin/env python3
"""Build v2.52ZN on v2.52ZI.

Changes:
  * clean original-source DOTS points (same conservative no-false-particle rule as ZJ)
  * original-formula inspired fine scanline floor gradient in GRAPHIC2
  * cold-boot flash removal at the exact mode-15/audio-load boundary
  * mode-15 init keeps display blank while 42D8 performs the blocking audio load
  * fixed-ROM startup trampoline enables display immediately after 42D8 returns
  * actual mode-15 intro renderer/timeline remains untouched

Runtime code for DOTS/city and the real intro state machine remains unchanged.
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse, json, struct, hashlib

W,H,FRAMES=256,192,921
BANK=8192
PAT_BANK=46
COL_BANK=47
PALETTE_OFF_IN_BANK=0x1A47
DATA_BANKS=list(range(736,776))+list(range(48,60))
FG=10

# Region-local code allocation. A floor tile-row owns its codes, which lets the
# G2 color bytes follow the original floor curve on every scanline (not 16-line bands).
GROUP_SPECS={
    0:[('sky',0,256)],
    1:[('sky',0,96),('y12',96,32),('y13',128,40),('y14',168,48),('y15',216,40)],
    2:[('y16',0,40),('y17',40,48),('y18',88,40),('y19',128,36),
       ('y20',164,32),('y21',196,24),('y22',220,20),('y23',240,16)],
}

def group_for_ty(ty):
    if ty < 8: return 0,'sky'
    if ty < 12: return 1,'sky'
    if ty < 16: return 1,f'y{ty}'
    return 2,f'y{ty}'

def original_floor_target_component(y):
    """Map original DOS DOTS floor formula to a V9958 0..7 component.

    Original MAIN.C (floor line a=0..99):
      c = 64 - 256/(a+4); c = c*c/64; VGA_DAC = c/4 (0..63 scale)
    Map that DAC level to V9958's 0..7 scale. Our cropped floor starts at y=96.
    """
    if y < 96: return 0.0
    a=min(99,max(0,y-96))
    c=64.0-256.0/(a+4.0)
    c=(c*c)/64.0
    dac=c/4.0
    return dac*7.0/63.0

def make_floor_indices():
    # 1-D sigma-delta quantization to 0/1/2 neutral levels. This preserves the
    # original low (~24% max) floor luminance while replacing six 16-line bands
    # with a fine scanline gradient. The running error avoids a single giant step.
    out=[0]*H
    err=0.0
    for y in range(96,H):
        target=original_floor_target_component(y)
        q=max(0,min(2,int(round(target+err))))
        out[y]=q
        err += target-q
    return out
FLOOR_INDEX=make_floor_indices()

def load_points(path):
    b=Path(path).read_bytes(); p=0
    if b[:4]!=b'DPT1': raise ValueError('bad DPT1')
    p=4; w,h,n=struct.unpack_from('<HHH',b,p); p+=6
    if (w,h,n)!=(W,H,FRAMES): raise ValueError((w,h,n))
    out=[]
    for _ in range(n):
        c=struct.unpack_from('<H',b,p)[0]; p+=2
        pts=[]
        for __ in range(c):
            x,y=b[p],b[p+1]; p+=2; pts.append((x,y))
        out.append(pts)
    if p!=len(b): raise ValueError('trailing point bytes')
    return out

def frame_tile_masks(pts):
    rows=[bytearray(W) for _ in range(H)]
    for x,y in pts:
        if 0<=y<H and 0<=x<W-1:
            rows[y][x]=1; rows[y][x+1]=1
    masks=[]
    for ty in range(24):
        for tx in range(32):
            m=0; x0=tx*8
            for yy in range(8):
                rb=0; row=rows[ty*8+yy]
                for xx in range(8):
                    if row[x0+xx]: rb |= (0x80>>xx)
                m=(m<<8)|rb
            masks.append(m)
    return masks

def select_masks(counter,k):
    nonzero=[m for m,c in counter.most_common() if m!=0]
    return [0]+nonzero[:k-1]

def nearest_subset(m,selected):
    # Hard quality invariant: approximation may remove cyan source pixels but
    # can never create cyan pixels that were not in the source mask.
    best=0; bits=-1
    for s in selected:
        if s & ~m: continue
        n=s.bit_count()
        if n>bits: best=s; bits=n
    return best

def mask_bytes(m): return int(m).to_bytes(8,'big')

def make_dict_and_names(frames_masks):
    counts=defaultdict(Counter)
    for masks in frames_masks:
        for ty in range(24):
            reg,g=group_for_ty(ty); base=ty*32
            for tx in range(32): counts[(reg,g)][masks[base+tx]] += 1
    patterns=bytearray(6144); colors=bytearray(6144)
    code_for={}; reports={}
    for reg,specs in GROUP_SPECS.items():
        for g,start,k in specs:
            cnt=counts[(reg,g)]; sel=select_masks(cnt,k); lut={m:start+i for i,m in enumerate(sel)}
            exact=lost=0; total=sum(cnt.values()); mapped_lut={}
            for m,c in cnt.items():
                if m in lut: mapped=m; exact+=c
                else: mapped=nearest_subset(m,sel); lost+=(m^mapped).bit_count()*c
                mapped_lut[m]=lut[mapped]
            code_for[(reg,g)]=mapped_lut
            reports[f'r{reg}_{g}']={'codes':k,'unique_masks':len(cnt),
                'exact_tile_fraction':exact/total if total else 1.0,
                'lost_pixels_per_tile':lost/total if total else 0.0}
            if g=='sky': ty_for_colors=0
            else: ty_for_colors=int(g[1:])
            for i,m in enumerate(sel):
                code=start+i; po=reg*2048+code*8
                patterns[po:po+8]=mask_bytes(m)
                if g=='sky':
                    colors[po:po+8]=bytes([((FG&15)<<4)|0])*8
                else:
                    colors[po:po+8]=bytes([((FG&15)<<4)|(FLOOR_INDEX[ty_for_colors*8+yy]&15) for yy in range(8)])
    nameframes=[]
    for masks in frames_masks:
        nt=bytearray(768)
        for ty in range(24):
            reg,g=group_for_ty(ty); lut=code_for[(reg,g)]; base=ty*32
            for tx in range(32): nt[base+tx]=lut[masks[base+tx]]
        nameframes.append(bytes(nt))
    return bytes(patterns),bytes(colors),nameframes,reports

def make_runs(prev,cur,gap=2):
    changed=[i for i,(a,b) in enumerate(zip(prev,cur)) if a!=b]
    if not changed:return []
    groups=[]; s=last=changed[0]
    for p in changed[1:]:
        if p-last-1<=gap and p-s<64: last=p; continue
        groups.append((s,last+1)); s=last=p
    groups.append((s,last+1)); runs=[]
    for s,e in groups:
        while s<e:
            ee=min(e,s+64); runs.append((s,cur[s:ee])); s=ee
    return runs

def encode_frame(i,frames):
    cur=frames[i]
    if i<2:return bytearray([1])+bytearray(cur)
    runs=make_runs(frames[i-2],cur,2)
    if len(runs)>255:runs=make_runs(frames[i-2],cur,8)
    rec=bytearray([0,len(runs)])
    for off,data in runs:
        h=((len(data)-1)<<10)|off; rec+=struct.pack('<H',h)+data
    if len(runs)>255 or len(rec)>=769:return bytearray([1])+bytearray(cur)
    return rec

def pack_records(records):
    banks=[bytearray() for _ in DATA_BANKS]; placements=[]; bi=0
    for fi,rec in enumerate(records):
        if len(banks[bi])+len(rec)>BANK:
            if placements:
                prev_off=placements[-1][2]; banks[bi][prev_off]|=0x80
            bi+=1
            if bi>=len(banks):raise RuntimeError('DOTS stream exceeds reserved banks')
        off=len(banks[bi]); banks[bi]+=rec; placements.append((fi,bi,off,len(rec)))
    return banks,placements,bi+1

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--base-rom',required=True); ap.add_argument('--points',required=True)
    ap.add_argument('--palette-bin',required=True); ap.add_argument('--mode15-init-bin',required=True); ap.add_argument('--startup-trampoline-bin',required=True)
    ap.add_argument('--out-rom',required=True); ap.add_argument('--generated',required=True); a=ap.parse_args()
    rom=bytearray(Path(a.base_rom).read_bytes())
    if len(rom)!=8*1024*1024:raise ValueError(len(rom))
    points=load_points(a.points); masks=[frame_tile_masks(p) for p in points]
    patterns,colors,nameframes,drep=make_dict_and_names(masks)
    records=[encode_frame(i,nameframes) for i in range(FRAMES)]
    packed,placements,used=pack_records(records)
    palette=Path(a.palette_bin).read_bytes(); init_patch=Path(a.mode15_init_bin).read_bytes(); trampoline=Path(a.startup_trampoline_bin).read_bytes()
    if len(palette)!=32 or len(init_patch)!=5 or len(trampoline)!=7:raise ValueError((len(palette),len(init_patch),len(trampoline)))

    rom[PAT_BANK*BANK:PAT_BANK*BANK+6144]=patterns
    rom[COL_BANK*BANK:COL_BANK*BANK+6144]=colors
    po=COL_BANK*BANK+PALETTE_OFF_IN_BANK; rom[po:po+32]=palette

    # Patch only the banks occupied by the new DOTS stream. The DATA_BANKS list
    # is a placement pool shared with lineage packing; do NOT erase unused entries.
    for bi,data in enumerate(packed[:used]):
        phys=DATA_BANKS[bi]; off=phys*BANK; rom[off:off+len(data)]=data

    # Precise cold-boot cleanup. The actual mode-15 intro renderer is retained.
    # Its initializer used to jump to shared C4BC and enable the display while
    # the startup path was still blocked inside audio loader 42D8, exposing an
    # obsolete checkerboard/diamond VRAM page. Keep the display blank at this
    # specific init tail only.
    init_phys=245*BANK+(0x6607-0x6000)
    expected_init=bytes.fromhex('c3bcc40000')
    old_init=bytes(rom[init_phys:init_phys+5])
    if old_init!=expected_init:
        raise RuntimeError(f'unexpected bank245 mode15 init tail: {old_init.hex()}')
    rom[init_phys:init_phys+5]=init_patch

    # Fixed bank0 startup originally CALLed 42D8 directly at 4018. Redirect to
    # unreachable padding at 4046, where the assembled 7-byte trampoline calls
    # 42D8, then existing display-only helper 5B00, then returns. 4046 lies after
    # JP 401C and is never reached by the normal main loop.
    call_phys=0x4018-0x4000
    expected_call=bytes.fromhex('cdd842')
    if bytes(rom[call_phys:call_phys+3])!=expected_call:
        raise RuntimeError(f'unexpected startup audio call: {rom[call_phys:call_phys+3].hex()}')
    rom[call_phys:call_phys+3]=bytes.fromhex('cd4640')
    tramp_phys=0x4046-0x4000
    if any(rom[tramp_phys:tramp_phys+9]):
        raise RuntimeError(f'startup trampoline padding not empty: {rom[tramp_phys:tramp_phys+9].hex()}')
    rom[tramp_phys:tramp_phys+len(trampoline)]=trampoline

    out=Path(a.out_rom); out.write_bytes(rom)
    gd=Path(a.generated); gd.mkdir(parents=True,exist_ok=True)
    (gd/'g2_patterns.bin').write_bytes(patterns); (gd/'g2_colors.bin').write_bytes(colors)
    (gd/'name_frames.bin').write_bytes(b''.join(nameframes)); (gd/'palette.bin').write_bytes(palette)
    (gd/'mode15_init_black.bin').write_bytes(init_patch); (gd/'startup_audio_return_trampoline.bin').write_bytes(trampoline)
    bd=gd/'stream_banks'; bd.mkdir(exist_ok=True)
    for bi,data in enumerate(packed[:used]):(bd/f'bank_{DATA_BANKS[bi]:03d}.bin').write_bytes(data)
    rep={
      'version':'2.52ZN-test','base_rom':Path(a.base_rom).name,'frames':FRAMES,
      'render':'GRAPHIC2 conservative clean DOTS; scanline floor gradient derived from original MAIN.C formula',
      'no_false_particles_rule':'dictionary fallback subset-only; no synthetic cyan pixels',
      'floor':'96 scanlines, V9958 0/1/2 neutral levels sigma-delta quantized from original low-luminance curve',
      'floor_palette_indices_by_scanline':FLOOR_INDEX[96:],
      'dictionary':drep,'record_bytes':sum(map(len,records)),'banks_used':used,'reserved_banks':len(DATA_BANKS),
      'raw_frames':sum(1 for r in records if r[0]&1),'max_record_bytes':max(map(len,records)),
      'avg_record_bytes':sum(map(len,records))/FRAMES,
      'startup_fix':{'mode15_bank':245,'mode15_init_cpu_source':'0x6607','init_bytes':init_patch.hex(),
                  'fixed_call_cpu':'0x4018','trampoline_cpu':'0x4046','trampoline_bytes':trampoline.hex(),
                  'effect':'hide only obsolete pre-intro VRAM flash during blocking audio load; re-enable display after 42D8; real mode15 intro unchanged'},
      'rom_sha256':sha(rom),'patterns_sha256':sha(patterns),'colors_sha256':sha(colors),
    }
    (gd/'BUILD_REPORT_v252zn.json').write_text(json.dumps(rep,indent=2)+'\n')
    print(json.dumps({k:v for k,v in rep.items() if k!='floor_palette_indices_by_scanline'},indent=2))
if __name__=='__main__':main()
