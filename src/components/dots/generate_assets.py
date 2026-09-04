#!/usr/bin/env python3
from pathlib import Path
import importlib.util,json,hashlib,struct,math
from collections import defaultdict
from PIL import Image

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'source'; OUT=ROOT/'generated'; OUT.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('alg',SRC/'build_v252zn.py')
alg=importlib.util.module_from_spec(spec); spec.loader.exec_module(alg)

W,H=256,192
SOURCE_FRAMES=921
FRAMES=1820
MATCH_RADIUS=20
MAIN_BANKS=list(range(736,765))  # known-safe historical DOTS bank set
TAILS=json.loads((ROOT/'tail_holes.json').read_text())['holes']


def greedy_matches(a,b,radius=MATCH_RADIUS):
    """Deterministic one-to-one nearest matching without a SciPy dependency."""
    if not a or not b:
        return [],set(range(len(a))),set(range(len(b)))
    cell=8; reach=(radius+cell-1)//cell
    bins=defaultdict(list)
    for j,(x,y) in enumerate(b): bins[(x//cell,y//cell)].append(j)
    cand=[]; r2=radius*radius
    for i,(x,y) in enumerate(a):
        cx,cy=x//cell,y//cell
        for by in range(cy-reach,cy+reach+1):
            for bx in range(cx-reach,cx+reach+1):
                for j in bins.get((bx,by),()):
                    dx=b[j][0]-x; dy=b[j][1]-y; d2=dx*dx+dy*dy
                    if d2<=r2: cand.append((d2,i,j))
    cand.sort()
    ua=set(range(len(a))); ub=set(range(len(b))); m=[]
    for d2,i,j in cand:
        if i in ua and j in ub:
            ua.remove(i); ub.remove(j); m.append((i,j))
    return m,ua,ub


def interpolate_points(source):
    if len(source)!=SOURCE_FRAMES: raise SystemExit((len(source),SOURCE_FRAMES))
    matches=[greedy_matches(source[i],source[i+1]) for i in range(len(source)-1)]
    out=[]
    for oi in range(FRAMES):
        if oi==FRAMES-1:
            out.append(list(source[-1])); continue
        pos=oi*(SOURCE_FRAMES-1)/(FRAMES-1)
        i=int(math.floor(pos)); f=pos-i
        a=source[i]; b=source[i+1]; m,ua,ub=matches[i]
        p=[]
        for ia,ib in m:
            ax,ay=a[ia]; bx,by=b[ib]
            x=round(ax+(bx-ax)*f); y=round(ay+(by-ay)*f)
            p.append((x,y))
        # Video extraction naturally creates/loses tiny dots. Keep unmatched dots
        # on the nearer source side so counts do not pop twice per source frame.
        if f<0.5: p.extend(a[k] for k in ua)
        else: p.extend(b[k] for k in ub)
        out.append(sorted(set((max(0,min(W-3,x)),max(0,min(H-3,y))) for x,y in p)))
    return out


def frame_tile_masks(pts):
    # DOS drawdots draws a 3-row mini-ball. After 320->256 horizontal scaling,
    # 2/4/2 pixels maps closely to 2/3/2. This is deliberately larger than the
    # old MSX 2x1 representation.
    rows=[bytearray(W) for _ in range(H)]
    for x,y in pts:
        for xx in (x,x+1):
            if y<H: rows[y][xx]=1
        for xx in (x,x+1,x+2):
            if y+1<H: rows[y+1][xx]=1
        for xx in (x,x+1):
            if y+2<H: rows[y+2][xx]=1
    masks=[]
    for ty in range(24):
        for tx in range(32):
            m=0; x0=tx*8
            for yy in range(8):
                rb=0; row=rows[ty*8+yy]
                for xx in range(8):
                    if row[x0+xx]: rb |= 0x80>>xx
                m=(m<<8)|rb
            masks.append(m)
    return masks


def encode_frame(i,frames):
    cur=frames[i]
    if i<2:return bytearray([1])+bytearray(cur)
    # n-2 is required because alternate frames update alternate G2 name pages.
    runs=alg.make_runs(frames[i-2],cur,1)
    if len(runs)>255:runs=alg.make_runs(frames[i-2],cur,8)
    rec=bytearray([0,len(runs)])
    for off,data in runs:
        h=((len(data)-1)<<10)|off; rec+=struct.pack('<H',h)+data
    if len(runs)>255 or len(rec)>=769:return bytearray([1])+bytearray(cur)
    return rec


def pack_records(records):
    specs=[{'bank':b,'start':0,'end':8192,'kind':'full'} for b in MAIN_BANKS]
    specs += [{'bank':int(h['bank']),'start':int(h['start']),'end':int(h['end']),'kind':'tail','owner':h.get('owner','')} for h in TAILS]
    bufs=[]; used_specs=[]; ci=0; last_start=None
    def open_chunk(idx):
        s=specs[idx]; used_specs.append(s); bufs.append(bytearray()); return s
    spec_cur=open_chunk(0)
    for fi,rec0 in enumerate(records):
        rec=bytearray(rec0)
        capacity=spec_cur['end']-spec_cur['start']
        if len(bufs[-1])+len(rec)>capacity:
            if last_start is None: raise RuntimeError('empty DOTS chunk overflow')
            bufs[-1][last_start] |= 0x80  # switch bank after decoding previous record
            ci+=1
            if ci>=len(specs): raise RuntimeError('DOTS tail-hole pool exhausted')
            spec_cur=open_chunk(ci); last_start=None
            capacity=spec_cur['end']-spec_cur['start']
            if len(rec)>capacity: raise RuntimeError(('DOTS record exceeds hole',fi,len(rec),spec_cur))
        last_start=len(bufs[-1]); bufs[-1]+=rec
    return used_specs,bufs


def preview_frame(nameframe,patterns,colors,path):
    # Decode the G2 dictionary approximation itself, not the ideal source dots.
    img=Image.new('RGB',(W,H),(0,0,0)); px=img.load()
    for ty in range(24):
        reg=0 if ty<8 else 1 if ty<16 else 2
        for tx in range(32):
            code=nameframe[ty*32+tx]; off=reg*2048+code*8
            for yy in range(8):
                pat=patterns[off+yy]; col=colors[off+yy]; fg=(col>>4)&15; bg=col&15
                # visual-only palette: cyan foreground, neutral floor.
                for xx in range(8):
                    idx=fg if pat&(0x80>>xx) else bg
                    if idx==10: c=(0,255,255)
                    elif idx==2: c=(72,72,72)
                    elif idx==1: c=(36,36,36)
                    else: c=(0,0,0)
                    px[tx*8+xx,ty*8+yy]=c
    img.save(path)

source=alg.load_points(SRC/'dots_points.bin')
points=interpolate_points(source)
masks=[frame_tile_masks(p) for p in points]
patterns,colors,nameframes,drep=alg.make_dict_and_names(masks)
records=[encode_frame(i,nameframes) for i in range(FRAMES)]
specs,bufs=pack_records(records)

(OUT/'g2_patterns.bin').write_bytes(patterns);(OUT/'g2_colors.bin').write_bytes(colors);(OUT/'name_frames.bin').write_bytes(b''.join(nameframes))
# First historical full banks are composed at the normal DOTS build point.
bd=OUT/'stream_banks';bd.mkdir(exist_ok=True)
for old in bd.glob('*.bin'): old.unlink()
td=OUT/'tail_fragments';td.mkdir(exist_ok=True)
for old in td.glob('*.bin'): old.unlink()
placements=[]
for i,(s,data) in enumerate(zip(specs,bufs)):
    if s['kind']=='full':
        fn=f'bank_{s["bank"]:03d}.bin'; (bd/fn).write_bytes(data)
    else:
        fn=f'tail_{i:03d}_bank_{s["bank"]:04d}_{s["start"]:04x}.bin'; (td/fn).write_bytes(data)
        placements.append({'chunk':i,'bank':s['bank'],'offset':s['start'],'length':len(data),'file':fn,'owner':s.get('owner','')})
# Runtime descriptors: bank low/high, CPU start address low/high.
desc=bytearray()
for s in specs:
    cpu=0x6000+s['start']; desc+=bytes((s['bank']&255,(s['bank']>>8)&255,cpu&255,(cpu>>8)&255))
(OUT/'stream_descriptors.bin').write_bytes(desc)

# Audit helper points and previews.
with (OUT/'dots_points_1820.dpt1').open('wb') as f:
    f.write(b'DPT1');f.write(struct.pack('<HHH',W,H,FRAMES))
    for p in points:
        f.write(struct.pack('<H',len(p)))
        for x,y in p:f.write(bytes((x,y)))
for fi in (300,600,900,1200,1500,1700,1780): preview_frame(nameframes[fi],patterns,colors,OUT/f'preview_{fi:04d}.png')

rep={'frames':FRAMES,'source_frames':SOURCE_FRAMES,'match_radius':MATCH_RADIUS,'dot_shape':'2/3/2 over 3 rows',
     'chunks_used':len(specs),'full_chunks':sum(s['kind']=='full' for s in specs),'tail_chunks':sum(s['kind']=='tail' for s in specs),
     'record_bytes':sum(map(len,records)),'raw_frames':sum(1 for r in records if r[0]&1),'max_record_bytes':max(map(len,records)),
     'avg_visible_points':sum(map(len,points))/FRAMES,'max_visible_points':max(map(len,points)),
     'descriptor_bytes':len(desc),'tail_placements':placements,'patterns_sha256':hashlib.sha256(patterns).hexdigest(),'colors_sha256':hashlib.sha256(colors).hexdigest(),'dictionary':drep}
(OUT/'report.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps({k:rep[k] for k in ('frames','chunks_used','full_chunks','tail_chunks','record_bytes','descriptor_bytes','avg_visible_points')},indent=2))
