from pathlib import Path
import sys, collections, math, numpy as np
from PIL import Image
# Run from the project root. Rebuilds only the 23 tunnel-occlusion replacement frames.
ROOT=Path.cwd()
RB=ROOT/'src/components/u2e_screen1_city/reference_builder'
SRC=RB/'source'
sys.path.insert(0,str(SRC))
# Load renderer definitions only, without executing its CLI main.
text=(SRC/'generate_hiddenline_frames.py').read_text()
pre=text.split('ap=argparse.ArgumentParser()',1)[0]
ns={'__file__':str(SRC/'generate_hiddenline_frames.py'),'__name__':'tunnel_defs'}
exec(compile(pre,str(SRC/'generate_hiddenline_frames.py'),'exec'),ns)
U2EScene=ns['U2EScene']; raster_face_fill=ns['raster_face_fill']; erase_visible_line=ns['erase_visible_line']; make_patterns=ns['make_patterns']; make_tile_classes=ns['make_tile_classes']; clip_line_near=ns['clip_line_near']; project=ns['project']; clip_screen_line=ns['clip_screen_line']; NEAR=ns['NEAR']; W=ns['W']; H=ns['H']
SCENE=RB/'reference/original_u2e_subset/SecondReality-master/VISU/C/SCENE'
START,END=106,129
FS=2848
BASE=(ROOT/'src/components/u2e_screen1_city/assets/stable_screen1_frames_901.bin').read_bytes()
assert len(BASE)==901*FS
base_frames=[BASE[i*FS:(i+1)*FS] for i in range(901)]
COLOR_BYTES={1:0x41,2:0x51,3:0x71,4:0xE1}
CLASS_WEIGHT={1:1,2:1,3:1,4:2}
GROUPS=32

def face_class(poly3):
    if len(poly3)<3:return 2
    v0=np.asarray(poly3[0],dtype=float);v1=np.asarray(poly3[1],dtype=float);v2=np.asarray(poly3[2],dtype=float)
    n=np.cross(v1-v0,v2-v0);ax=np.abs(n)
    if ax[1]>=ax[0] and ax[1]>=ax[2]:cls=3
    elif ax[0]>=ax[2]:cls=2
    else:cls=1
    if float(np.mean([p[2] for p in poly3]))>32000 and cls>1:cls-=1
    return cls

def draw_ship_occluded(classbuf,qbuf,a3,b3,fx,fy):
    c=clip_line_near(a3,b3,NEAR)
    if c is None:return (0,0)
    a,b=c;x0,y0=project(a,fx,fy);x1,y1=project(b,fx,fy);q0,q1=1.0/a[2],1.0/b[2]
    cs=clip_screen_line(x0,y0,q0,x1,y1,q1)
    if cs is None:return (0,0)
    x0,y0,q0,x1,y1,q1=cs;dx,dy=x1-x0,y1-y0;steps=max(1,int(math.ceil(max(abs(dx),abs(dy)))))
    vis=occ=0
    for s in range(steps+1):
        t=s/steps;x=int(round(x0+dx*t));y=int(round(y0+dy*t))
        if not(0<=x<W and 0<=y<H):continue
        q=q0+(q1-q0)*t;bias=max(2.5e-7,abs(q)*0.006)
        near=float(np.max(qbuf[max(0,y-1):min(H,y+2),max(0,x-1):min(W,x+2)]))
        if near!=0 and q+bias<near:
            occ+=1;continue
        classbuf[y,x]=0;vis+=1
    return vis,occ

def dist(src,dst):return 4*(src & ~dst).bit_count()+(dst & ~src).bit_count()
def pattobytes(p):return int(p).to_bytes(8,'big')
def allocate_groups(cnts,blank_cls):
    active=sorted(cnts);groups={c:1 for c in active}
    if not active:return {1:GROUPS}
    ordered={c:[n for _,n in cnts[c].most_common()] for c in active};left=GROUPS-len(active)
    while left>0:
        best=None;gain=-1
        for c in active:
            cap=groups[c]*8-(1 if c==blank_cls else 0);vals=ordered[c][cap:cap+8];g=sum(vals)*CLASS_WEIGHT.get(c,1)
            if g>gain:gain=g;best=c
        if gain<=0:groups[blank_cls]+=left;break
        groups[best]+=1;left-=1
    return groups

def quantize(rawp,clfr):
    cnts={}
    for p,c in zip(rawp,clfr):
        p=int(p);c=int(c)
        if p==0:continue
        cnts.setdefault(c,collections.Counter())[p]+=1
    active=sorted(cnts) or [1];blank_cls=1 if 1 in active else active[0];groups=allocate_groups(cnts,blank_cls)
    used=sum(groups.values())
    if used<GROUPS:groups[blank_cls]=groups.get(blank_cls,0)+(GROUPS-used)
    dic=[];ct=[];selby={};idxby={};blank=None
    for c in sorted(groups):
        slots=groups[c]*8;sel=[]
        if c==blank_cls:sel.append(0)
        if c in cnts:
            for p,_ in cnts[c].most_common():
                if len(sel)>=slots:break
                if p not in sel:sel.append(p)
        sel += [0]*(slots-len(sel));base=len(dic)
        if c==blank_cls:blank=base
        dic.extend(sel);ct.extend([COLOR_BYTES[c]]*groups[c]);selby[c]=[p for p in sel if p]
        im={}
        for j,p in enumerate(sel):
            if p not in im:im[p]=base+j
        idxby[c]=im
    names=[]
    for p,c in zip(rawp,clfr):
        p=int(p);c=int(c)
        if p==0:names.append(blank);continue
        exact=idxby[c]
        if p in exact:idx=exact[p]
        else:
            q=min(selby[c],key=lambda x:dist(p,x));idx=exact[q]
        names.append(idx)
    return b''.join(pattobytes(p) for p in dic)+bytes(names)+bytes(ct)

def parse_frame(buf):
    return [bytes(buf[i*8:(i+1)*8]) for i in range(256)],list(buf[2048:2816]),list(buf[2816:2848])
def pack_frame(p,n,c):return b''.join(p)+bytes(n)+bytes(c)
def desired_tiles(buf):
    p,n,c=parse_frame(buf);return [(p[i],c[i//8]) for i in n]
def byteeq(a,b):return sum(x==y for x,y in zip(a,b))
def stabilize(prev,want_frame):
    want=desired_tiles(want_frame);prev_pats,prev_names,prev_cols=parse_frame(prev)
    req=collections.defaultdict(set);positions=collections.defaultdict(list)
    for ti,(p,c) in enumerate(want):req[c].add(p);positions[(c,p)].append(ti)
    req_groups={c:math.ceil(len(ps)/8) for c,ps in req.items()}
    new_cols=prev_cols[:];counts=collections.Counter(new_cols)
    for target in sorted(req_groups,key=lambda c:req_groups[c]-counts[c],reverse=True):
        while counts[target]<req_groups[target]:
            cand=[]
            for g,c in enumerate(new_cols):
                if c==target or counts[c]<=req_groups.get(c,0):continue
                slots=range(g*8,g*8+8);reusable=sum(prev_pats[s] in req.get(c,set()) for s in slots);referenced=sum(1 for n in prev_names if n//8==g);targetmatch=sum(prev_pats[s] in req[target] for s in slots)
                cand.append((reusable*100+referenced-targetmatch*40,g,c))
            if not cand:raise RuntimeError(('alloc',target,counts,req_groups))
            _,g,old=min(cand);new_cols[g]=target;counts[old]-=1;counts[target]+=1
    new_pats=prev_pats[:]
    for c,patterns in req.items():
        slots=[s for g,gc in enumerate(new_cols) if gc==c for s in range(g*8,g*8+8)]
        present=collections.defaultdict(list)
        for s in slots:
            if new_pats[s] in patterns:present[new_pats[s]].append(s)
        protected=set();dups=[]
        for ptn,ss in present.items():
            pc=collections.Counter(prev_names[t] for t in positions[(c,ptn)]);ranked=sorted(ss,key=lambda s:(pc.get(s,0),byteeq(prev_pats[s],ptn),-s),reverse=True);protected.add(ranked[0]);dups += [(pc.get(s2,0),s2) for s2 in ranked[1:]]
        for _,s2 in sorted(dups,reverse=True)[:len(slots)-len(patterns)]:protected.add(s2)
        missing=list(patterns-set(present));free=[s for s in slots if s not in protected];missing.sort(key=lambda p:len(positions[(c,p)]),reverse=True)
        if len(free)<len(missing):raise RuntimeError(('slots',c,len(free),len(missing)))
        for ptn in missing:
            pc=collections.Counter(prev_names[t] for t in positions[(c,ptn)]);best=max(free,key=lambda s:(pc.get(s,0)*64+byteeq(prev_pats[s],ptn),pc.get(s,0),byteeq(prev_pats[s],ptn),-s));new_pats[best]=ptn;free.remove(best)
    lookup=collections.defaultdict(list)
    for s,p in enumerate(new_pats):lookup[(new_cols[s//8],p)].append(s)
    new_names=[]
    for ti,(p,c) in enumerate(want):
        old=prev_names[ti]
        if new_cols[old//8]==c and new_pats[old]==p:idx=old
        else:
            opts=lookup[(c,p)];pc=collections.Counter(prev_names[t] for t in positions[(c,p)]);idx=max((pc.get(s,0),-s,s) for s in opts)[2]
        new_names.append(idx)
    out=pack_frame(new_pats,new_names,new_cols)
    assert desired_tiles(out)==want
    return out

scene=U2EScene(SCENE); corrected={}; occstats={}
while True:
    fr=scene.next_frame()
    if fr is None:break
    fi=fr['index']
    if fi%2:continue
    di=fi//2
    if di<START:continue
    if di>=END:break
    qbuf=np.zeros((H,W),dtype=np.float64);classbuf=np.ones((H,W),dtype=np.uint8)
    for obj,tv in fr['objects']:
        if obj['name']=='s01':continue
        for face in obj['faces']:
            poly=[tv[i] for i in face];raster_face_fill(qbuf,classbuf,poly,fr['fx'],fr['fy'],face_class(poly))
    raw=np.zeros((H,W),np.uint8);edge=np.zeros((H,W),np.uint8)
    for obj,tv in fr['objects']:
        if obj['name']=='s01':continue
        for ia,ib in obj['edges']:erase_visible_line(classbuf,raw,edge,qbuf,tv[ia],tv[ib],fr['fx'],fr['fy'])
    vis=occ=0
    for obj,tv in fr['objects']:
        if obj['name']!='s01':continue
        for ia,ib in obj['edges']:
            v,o=draw_ship_occluded(classbuf,qbuf,tv[ia],tv[ib],fr['fx'],fr['fy']);vis+=v;occ+=o
    rawp=make_patterns(classbuf);cl=make_tile_classes(classbuf);qf=quantize(rawp,cl);corrected[di]=qf;occstats[di]=(vis,occ)

# Stabilize each parity through the corrected interval, starting from the existing same-parity frame.
out={}
for parity in (0,1):
    first=START if START%2==parity else START+1;prev=base_frames[first-2]
    for fi in range(first,END,2):
        st=stabilize(prev,corrected[fi]);out[fi]=st;prev=st
blob=b''.join(out[i] for i in range(START,END))
outpath=ROOT/'src/components/u2e_screen1_city/assets/tunnel_occlusion_frames_106_128.bin';outpath.write_bytes(blob)
# previews from exact resulting SCREEN1 payload
RGBMSX={0:(0,0,0),1:(0,0,0),4:(89,85,224),5:(128,118,241),7:(101,219,239),14:(204,204,204),15:(255,255,255)}
def decode(buf):
 p,n,c=parse_frame(buf);arr=np.zeros((192,256,3),np.uint8)
 for ti,idx in enumerate(n):
  bb=p[idx];cb=c[idx//8];fg=(cb>>4)&15;bg=cb&15;y=(ti//32)*8;x=(ti%32)*8
  for r,b in enumerate(bb):
   for bit in range(8):arr[y+r,x+bit]=RGBMSX.get(fg if b&(0x80>>bit) else bg,(0,0,0))
 return arr
prevdir=ROOT/'reports/tunnel_occlusion';prevdir.mkdir(exist_ok=True)
for fi in (106,112,118,120,122,128):Image.fromarray(decode(out[fi])).save(prevdir/f'frame_{fi:03d}.png')
print('wrote',outpath,len(blob),'frames',len(out))
for fi in range(START,END):print(fi,occstats[fi])
