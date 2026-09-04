#!/usr/bin/env python3
from pathlib import Path
import struct, json, math, copy
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
SRC=Path(__file__).resolve().parent
AS=SRC/'assets'; U2=AS/'u2a'; GEN=SRC/'generated'; GEN.mkdir(exist_ok=True)
BANK=0x2000
ALKU_FRAMES=3180  # v0.63: 3 fast 512px loops finish at x=0 on frame 3072; stars continue to cue
DELTA_MERGE_GAP=6

# ---------------------------------------------------------------------------
# IFF PBM decoder (same source assets as the original Second Reality intro)
# ---------------------------------------------------------------------------
def chunks(d):
    p=12
    while p+8<=len(d):
        cid=d[p:p+4]; n=struct.unpack('>I',d[p+4:p+8])[0]
        yield cid,d[p+8:p+8+n]
        p += 8+n+(n&1)

def byterun(data,need):
    out=bytearray(); p=0
    while len(out)<need:
        n=data[p]; p+=1
        if n<=127:
            c=n+1; out+=data[p:p+c]; p+=c
        elif n>=129:
            c=257-n; out+=bytes([data[p]])*c; p+=1
    return bytes(out[:need])

def load_pbm(path):
    d=path.read_bytes(); assert d[:4]==b'FORM' and d[8:12]==b'PBM '
    ch={k:v for k,v in chunks(d)}
    w,h,_,_,planes,_,comp,_,_,_,_,_,_=struct.unpack('>HHhhBBBBHBBhh',ch[b'BMHD'][:20])
    assert planes==8
    raw=byterun(ch[b'BODY'],w*h) if comp==1 else ch[b'BODY'][:w*h]
    cmap=ch[b'CMAP']; pal=[]
    for i in range(0,len(cmap),3): pal.extend(cmap[i:i+3])
    pal += [0]*(768-len(pal))
    im=Image.new('P',(w,h)); im.putdata(raw); im.putpalette(pal[:768]); return im

# ---------------------------------------------------------------------------
# ALKU landscape + fixed 16-colour V9938 palette
# ---------------------------------------------------------------------------
hoi=load_pbm(AS/'HOI.LBM').convert('RGB')
land=hoi.crop((0,72,640,144)).resize((512,72),Image.Resampling.LANCZOS)
arr=np.clip(np.array(land,dtype=np.float32)*2.05,0,255).astype(np.uint8)
# Remove baked PC star noise in the retained sky strip. Stars are independent.
for _ in range(2):
    lum=0.2126*arr[:,:,0]+0.7152*arr[:,:,1]+0.0722*arr[:,:,2]
    src=arr.copy()
    for y in range(1,34):
        for x in range(1,511):
            med=float(np.median(lum[y-1:y+2,x-1:x+2]))
            if lum[y,x] > med+28 and med < 75:
                arr[y,x]=np.median(src[y-1:y+2,x-1:x+2],axis=(0,1)).astype(np.uint8)

v3=np.rint(arr.astype(np.float32)*7/255).astype(np.int16)
q=Image.fromarray(arr).quantize(colors=12,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
qp=q.getpalette(); rawcols=[tuple(qp[i:i+3]) for i in range(0,36,3)]
grid=[]
for c in rawcols:
    t=tuple(int(round(v*7/255)) for v in c)
    if t!=(0,0,0) and t not in grid: grid.append(t)
vals,counts=np.unique(v3.reshape(-1,3),axis=0,return_counts=True)
while len(grid)<12:
    best=None; bestscore=-1
    for val,cnt in zip(vals,counts):
        t=tuple(int(x) for x in val)
        if t==(0,0,0) or t in grid: continue
        md=min(sum((t[k]-g[k])**2 for k in range(3)) for g in grid) if grid else 1
        score=int(cnt)*(1+md*3)
        if score>bestscore: bestscore=score; best=t
    if best is None: break
    grid.append(best)
grid=[(0,0,0)]+grid[:12]
while len(grid)<13: grid.append(grid[-1])
palgrid=(grid+[(2,3,5),(4,5,7),(7,7,7)])[:16]
pg=np.array(palgrid[:13],dtype=np.int16)
d=((v3[:,:,None,:]-pg[None,None,:,:])**2).sum(axis=3)
LAND=d.argmin(axis=2).astype(np.uint8)
PAL=np.array([[round(v*255/7) for v in c] for c in palgrid],dtype=np.uint8)

# Phase-0 is ordinary panorama. Phase-1 is panorama shifted left by one pixel.
# Runtime always HMMM-copies from EVEN X coordinates. Odd visual offsets use
# phase-1, eliminating SCREEN5 HMMM nibble alignment jitter.
phase0=LAND
phase1=np.empty_like(LAND); phase1[:,:-1]=LAND[:,1:]; phase1[:,-1]=LAND[:,-1]

def pack_256(a):
    assert a.shape==(72,256)
    return bytes(((a[:,0::2]<<4)|a[:,1::2]).astype(np.uint8).ravel())
assets={
    'phase0_left':pack_256(phase0[:,:256]),
    'phase0_right':pack_256(phase0[:,256:]),
    'phase1_left':pack_256(phase1[:,:256]),
    'phase1_right':pack_256(phase1[:,256:]),
}

# Palette pairs for VDP port 9A: 0RRR0BBB, 00000GGG
palbytes=bytearray()
for r,g,b in palgrid: palbytes+=bytes([(r<<4)|b,g])
(GEN/'palette.bin').write_bytes(palbytes)

# ---------------------------------------------------------------------------
# Original FONA -> SCREEN5 atlas + proportional text descriptors
# ---------------------------------------------------------------------------
fona=load_pbm(AS/'FONA.LBM'); fa=np.array(fona)>0; fw,fh=fona.size
order="ABCDEFGHIJKLMNOPQRSTUVWXabcdefghijklmnopqrstuvwxyz0123456789!?,.:  ()+-*='"
spans=[]; x=0
while x<fw and len(spans)<len(order):
    while x<fw and not fa[:,x].any(): x+=1
    s=x
    while x<fw and fa[:,x].any(): x+=1
    if s<x: spans.append((s,x))
glyph_src={ch:sp for ch,sp in zip(order,spans)}; glyph_src['Y']=glyph_src.get('y'); glyph_src['Z']=glyph_src.get('z')
texts=[['Graphics','Marvel','Pixel'],['Music','Purple Motion','Skaven'],['Code','Psi','Trug','Wildfire'],['Additional Design','Abyss','Gore']]
needed=[]
for s in sum(texts,[]):
    for ch in s:
        if ch!=' ' and ch not in needed: needed.append(ch)
blank_id=len(needed); char_id={ch:i for i,ch in enumerate(needed)}; char_id[' ']=blank_id
CELL_W=14; CELL_H=20; ATLAS_Y=144
atlas=np.zeros((40,256),dtype=np.uint8); glyph_width={}
for i,ch in enumerate(needed):
    sp=glyph_src.get(ch) or glyph_src.get(ch.lower())
    if not sp: continue
    x0,x1=sp; sim=Image.fromarray((fa[:,x0:x1]*255).astype(np.uint8),'L')
    scale=min(12/max(1,sim.width),18/max(1,sim.height)); nw=max(1,round(sim.width*scale)); nh=max(1,round(sim.height*scale))
    sim=sim.resize((nw,nh),Image.Resampling.LANCZOS); bits=np.array(sim)>=72
    cellx=(i%16)*CELL_W; celly=(i//16)*CELL_H; oy=celly+(CELL_H-nh)//2
    atlas[oy:oy+nh,cellx:cellx+nw][bits]=15; glyph_width[ch]=nw
for ch in char_id:
    if ch==' ': glyph_width[ch]=5
    elif ch not in glyph_width: glyph_width[ch]=6
font_packed=bytes(((atlas[:,0::2]<<4)|atlas[:,1::2]).astype(np.uint8).ravel()); assert len(font_packed)==5120
assets['font_atlas']=font_packed

ys=[[15,50,85],[15,50,85],[5,33,61,89],[15,50,85]]
inc=['; generated by build_assets.py','GLYPH_CELL_W equ 14','GLYPH_CELL_H equ 20','FONT_ATLAS_Y equ 144','', 'scene_ptrs: dw scene0,scene1,scene2,scene3','']
for si,lines in enumerate(texts):
    inc.append(f'scene{si}:'); inc.append(f'    db {len(lines)}')
    for y,s in zip(ys[si],lines):
        ids=[char_id[ch] for ch in s]; adv=[glyph_width[ch]+2 for ch in s]; width=max(1,sum(adv)-2); xpos=max(0,(256-width)//2)
        desc=[y,xpos,len(ids)]
        for gid,a in zip(ids,adv): desc += [gid,a]
        inc.append('    db '+','.join(map(str,desc)))
    inc.append('')
inc.append('glyph_src_xy:'); pairs=[]
for i in range(blank_id+1): pairs += [(i%16)*CELL_W, ATLAS_Y+(i//16)*CELL_H]
for i in range(0,len(pairs),16): inc.append('    db '+','.join(map(str,pairs[i:i+16])))
(GEN/'text_data.inc').write_text('\n'.join(inc)+'\n')

# Runtime palette + sprite colour data.
ri=['; generated by build_assets.py','palette_data:']
for i in range(0,len(palbytes),16): ri.append('    db '+','.join(str(x) for x in palbytes[i:i+16]))
ri.append(''); ri.append('star_colors:')
sc=[]
# Sprite entries 0..11 are star-cluster sprites.  Palette entry 14 is the
# stable bright star colour; entry 13 is temporarily forced to black by the
# ALKU runtime and restored before U2A.
for _ in range(12): sc += [14]*16
# Entries 12..16 are right-border spill masks: opaque black (palette 13).
# Their pattern covers only the 1..3 pixels shifted beyond the normal right
# viewport edge.
for _ in range(5): sc += [13]*16
# v0.10: entries 17..21 are an opaque black one-pixel LEFT crop used only
# in the aligned R#18 phase. Entries 22..31 stay transparent/unused.
for _ in range(5): sc += [13]*16
sc += [0]*(10*16)
assert len(sc)==512
for i in range(0,len(sc),16): ri.append('    db '+','.join(str(x) for x in sc[i:i+16]))
(GEN/'runtime_data.inc').write_text('\n'.join(ri)+'\n')

# Exact LEFT fill pixels for every coarse ALKU page C=0,4,...,256.
# Negative R#18 fine scroll displays page C shifted right by g=3..0.  The
# missing left pixels are therefore panorama C-3,C-2,C-1.  Store those three
# 72-row columns as packed nibbles: 3 * 72 / 2 = 108 bytes per coarse page.
edge_guard_table=bytearray()
for vx in range(0,257,4):
    nibbles=[]
    for col in range(3):
        sx=max(0,vx-3+col)
        nibbles.extend(int(LAND[y,sx]) for y in range(72))
    assert len(nibbles)==216
    for i in range(0,len(nibbles),2):
        edge_guard_table.append((nibbles[i]<<4)|nibbles[i+1])
assert len(edge_guard_table)==65*108

# ---------------------------------------------------------------------------
# U2A original object/animation decoder + fixed-palette rasterizer
# ---------------------------------------------------------------------------
F_VISIBLE=0x0001;F_2SIDE=0x0200;F_GOURAUD=0x1000;F_SHADE32=0x0C00;F_DEFAULT=0xf001
LIGHT=(12118/16384,10603/16384,3030/16834); CLIPY=(25,174); CLIPZ=(512,9999999); CLIPX=(0,319)
def u16(d,o): return struct.unpack_from('<H',d,o)[0]
def s16(d,o): return struct.unpack_from('<h',d,o)[0]
def u32(d,o): return struct.unpack_from('<I',d,o)[0]
def s32(d,o): return struct.unpack_from('<i',d,o)[0]

def load_obj(path):
    raw=path.read_bytes(); o={'flags':F_DEFAULT,'pl':[],'name':''}; offmap={}; p=0
    while p<len(raw):
        p0=p; tag=raw[p:p+4]; ln=u32(raw,p+4); p+=8
        if tag==b'NAME': o['name']=raw[p:p+ln].split(b'\0')[0].decode('latin1')
        elif tag==b'VERT':
            n=u16(raw,p); p+=4; o['v0']=[]
            for _ in range(n): o['v0'].append((s32(raw,p)/16384,s32(raw,p+4)/16384,s32(raw,p+8)/16384,s16(raw,p+12))); p+=16
        elif tag==b'NORM':
            o['nnum']=u16(raw,p); o['nnum1']=u16(raw,p+2); p+=4; o['n0']=[]
            for _ in range(o['nnum']): o['n0'].append((s16(raw,p)/16384,s16(raw,p+2)/16384,s16(raw,p+4)/16384)); p+=8
        elif tag==b'POLY':
            p+=2; o['pd']=[]; end=p0+8+ln
            while p<end:
                rel=p-(p0+8); sides=raw[p]; p+=1
                if sides==0: break
                flags=raw[p]; color=raw[p+1]; p+=3; ni=u16(raw,p); p+=2; verts=[u16(raw,p+2*i) for i in range(sides)]; p+=2*sides
                offmap[rel]=len(o['pd']); o['pd'].append((flags,color,ni,verts))
        elif tag in (b'ORD0',b'ORDE'):
            sz=u16(raw,p)-2; p+=2; o['pl'].append([u16(raw,p+2*i) for i in range(sz)])
        p=p0+8+ln
        if tag==b'END ': break
    for pl in o['pl']:
        for i in range(1,len(pl)): pl[i]=offmap.get(pl[i],-1)
    o['r0']=[0.0]*12; o['r']=[0.0]*12; o['on']=False; return o

def scene_init():
    scene=(U2/'U2A.00M').read_bytes(); ip=u32(scene,4); conum=u16(scene,ip); ip+=2
    raws={i:load_obj(U2/f'U2A.{i:03d}') for i in (1,2,3)}; co=[None]*conum
    for c in range(1,conum): e=u16(scene,ip); ip+=2; co[c]=copy.deepcopy(raws[e]); co[c]['index']=e
    co[0]={'r0':[0.0]*12,'on':False}
    sp=[]
    for i in range(256): sp.append(tuple(min(255,round(scene[16+i*3+k]*255/63)) for k in range(3)))
    return co,sp

class Anim:
    def __init__(self,co): self.d=(U2/'U2A.0AB').read_bytes(); self.p=0; self.co=co; self.fov=40; self.end=False
    def lsget(self,f):
        mode=f&3
        if mode==0:return 0
        if mode==1:v=struct.unpack_from('<b',self.d,self.p)[0];self.p+=1;return v
        if mode==2:v=struct.unpack_from('<h',self.d,self.p)[0];self.p+=2;return v
        v=struct.unpack_from('<i',self.d,self.p)[0];self.p+=4;return v
    def step(self):
        onum=0
        while True:
            if self.p>=len(self.d): self.end=True; return
            a=self.d[self.p]; self.p+=1
            if a==0xff:
                a=self.d[self.p]; self.p+=1
                if a<=0x7f: self.fov=a/256*360; return
                if a==0xff: self.end=True; return
            if a&0xc0==0xc0: onum=(a&0x3f)<<4; a=self.d[self.p]; self.p+=1
            onum=(onum&0xff0)|(a&0xf)
            if a&0xc0==0x80:self.co[onum]['on']=True
            elif a&0xc0==0x40:self.co[onum]['on']=False
            pf=0; n=(a>>4)&3
            if n==1:pf=self.d[self.p];self.p+=1
            elif n==2:pf=u16(self.d,self.p);self.p+=2
            elif n==3:pf=self.d[self.p]|(self.d[self.p+1]<<8)|(self.d[self.p+2]<<16);self.p+=3
            r=self.co[onum]['r0']; fac=1 if onum==0 else 128
            r[9]+=self.lsget(pf)/fac; r[10]+=self.lsget(pf>>2)/fac; r[11]+=self.lsget(pf>>4)/fac
            if pf&0x40:
                for b in range(9):
                    if pf&(0x80<<b): r[b]+=self.lsget(2)/128
            else:
                for b in range(9):
                    if pf&(0x80<<b): r[b]+=self.lsget(1)/128

def apply(src,cam):
    d=[0.0]*12
    d[0]=cam[0]*src[0]+cam[1]*src[3]+cam[2]*src[6]; d[1]=cam[0]*src[1]+cam[1]*src[4]+cam[2]*src[7]; d[2]=cam[0]*src[2]+cam[1]*src[5]+cam[2]*src[8]
    d[3]=cam[3]*src[0]+cam[4]*src[3]+cam[5]*src[6]; d[4]=cam[3]*src[1]+cam[4]*src[4]+cam[5]*src[7]; d[5]=cam[3]*src[2]+cam[4]*src[5]+cam[5]*src[8]
    d[6]=cam[6]*src[0]+cam[7]*src[3]+cam[8]*src[6]; d[7]=cam[6]*src[1]+cam[7]*src[4]+cam[8]*src[7]; d[8]=cam[6]*src[2]+cam[7]*src[5]+cam[8]*src[8]
    tx=src[9]*cam[0]+src[10]*cam[1]+src[11]*cam[2]; ty=src[9]*cam[3]+src[10]*cam[4]+src[11]*cam[5]; tz=src[9]*cam[6]+src[10]*cam[7]+src[11]*cam[8]
    d[9]=tx+cam[9];d[10]=ty+cam[10];d[11]=tz+cam[11]; return d

def rotate_point(s,r):
    x,y,z=s[:3]; return (round(x*r[0]+y*r[1]+z*r[2]+r[9]),round(x*r[3]+y*r[4]+z*r[5]+r[10]),round(x*r[6]+y*r[7]+z*r[8]+r[11]))
def rotate_norm(s,r):
    x,y,z=s; return (x*r[0]+y*r[1]+z*r[2],x*r[3]+y*r[4]+z*r[5],x*r[6]+y*r[7]+z*r[8])
def calc_light(flags,n):
    dd=(n[0]*LIGHT[0]+n[1]*LIGHT[1]+n[2]*LIGHT[2])/16384*128; light=max(0,min(255,dd+128)); f=(flags&F_SHADE32)>>10; div=16
    if f==1:div=32
    elif f==3:div=8
    light=light/div; return math.floor(max(2,min(256/div-1,light)))
def clip_poly(poly,axis,lo,hi):
    def one(points,limit,islo):
        out=[]
        if not points:return out
        prev=points[-1]; pin=(prev[axis]>=limit if islo else prev[axis]<=limit)
        for cur in points:
            cin=(cur[axis]>=limit if islo else cur[axis]<=limit)
            if cin!=pin:
                den=cur[axis]-prev[axis]
                if abs(den)>1e-9:
                    t=(limit-prev[axis])/den; q=list(prev); q[0]=prev[0]+t*(cur[0]-prev[0]); q[1]=prev[1]+t*(cur[1]-prev[1]); q[axis]=limit; out.append(tuple(q))
            if cin:out.append(cur)
            prev=cur;pin=cin
        return out
    return one(one(poly,lo,True),hi,False)

def clip_poly_z(poly,near):
    # Clip a camera-space polygon against z >= near.  v0.4 discarded the
    # complete polygon when only one vertex crossed the near plane; on the
    # U2A fly-over that removed the main hull while its inset light panels
    # were already visible.  The original VISU renderer clips that case.
    out=[]
    if not poly:return out
    prev=poly[-1]; pin=prev[2]>=near
    for cur in poly:
        cin=cur[2]>=near
        if cin!=pin:
            den=cur[2]-prev[2]
            if abs(den)>1e-12:
                t=(near-prev[2])/den
                out.append((prev[0]+t*(cur[0]-prev[0]),
                            prev[1]+t*(cur[1]-prev[1]), near))
        if cin: out.append(cur)
        prev=cur; pin=cin
    return out

def render_objects(co,scene_pal,fov,map256):
    idxim=Image.new('L',(320,200),0); maskim=Image.new('L',(320,200),0); draw=ImageDraw.Draw(idxim); mdraw=ImageDraw.Draw(maskim); cam=co[0]['r0']
    half=max(3,min(90,fov/2)); projx=160/math.tan(math.radians(half)); projy=projx*(172/200); order=[]
    for a in range(1,len(co)):
        o=co[a]
        if not o['on']:continue
        r=apply(o['r0'],cam);o['r']=r;vi=o['pl'][0][0];z=rotate_point(o['v0'][vi],r)[2];order.append((z,a))
    order.sort(reverse=True)
    for _,a in order:
        o=co[a];r=o['r'];verts=[rotate_point(v,r) for v in o['v0']]; norms=[rotate_norm(n,r) for n in o['n0'][:o['nnum']]]
        best=1;bestz=verts[o['pl'][1][0]][2]
        for oi in range(2,len(o['pl'])):
            zz=verts[o['pl'][oi][0]][2]
            if zz<bestz:bestz=zz;best=oi
        for pidx in o['pl'][best][1:]:
            if pidx<0 or pidx>=len(o['pd']):continue
            pflags,base,ni,idxs=o['pd'][pidx];flags=(pflags<<8)&(o['flags']|0x0f00)
            if any(i>=len(verts) for i in idxs):continue
            npv=norms[ni] if ni<len(norms) else (0,0,0);vp=verts[idxs[0]]
            if not(flags&F_2SIDE) and (npv[0]*vp[0]+npv[1]*vp[1]+npv[2]*vp[2]>=0):continue

            # Real 3-D near-plane clipping before perspective projection.
            # If all vertices are behind the near plane, nothing is visible;
            # otherwise keep the visible part of the polygon, including new
            # intersection vertices on z=CLIPZ[0].
            poly3=clip_poly_z([verts[i] for i in idxs],CLIPZ[0])
            if len(poly3)<3:continue
            pv=[(x*projx/z+159,y*projy/z+99) for x,y,z in poly3]
            pts=clip_poly(pv,1,CLIPY[0],CLIPY[1]); pts=clip_poly(pts,0,CLIPX[0],CLIPX[1])
            if len(pts)<3:continue
            if flags&F_GOURAUD:
                ls=[]
                for vi in idxs:
                    nn=norms[o['v0'][vi][3]] if o['v0'][vi][3]<len(norms) else npv;ls.append(calc_light(flags,nn))
                col=base+round(sum(ls)/len(ls))
            else: col=base+calc_light(flags,npv)
            col=max(0,min(255,col)); poly=[(int(round(x)),int(round(y))) for x,y in pts]; draw.polygon(poly,fill=int(map256[col])); mdraw.polygon(poly,fill=255)
    return np.array(idxim.resize((256,200),Image.Resampling.NEAREST),np.uint8), np.array(maskim.resize((256,200),Image.Resampling.NEAREST),np.uint8)>0

# Exact star-cluster positions visible in SAT after ALKU_FRAMES iterations.
STAR_Y=[2,11,20,29,38,47,56,65,74,83,92,101]
STAR_X0=[17,61,109,157,205,249,33,81,129,177,225,13]
STAR_MASK=[3,1,3,0,3,1,3,0,3,1,3,0]
STAR_PATTERN=[0,1,2,0,1,2,0,1,2,0,1,2]
STAR_POINTS={
    0:[(2,2),(3,11)],
    1:[(2,3),(3,3),(3,13),(4,13)],
    2:[(4,1),(3,2),(4,2),(5,2),(4,3),(12,4)],
}
state=STAR_X0.copy(); visible=STAR_X0.copy()
for fr in range(1,ALKU_FRAMES+1):
    visible=state.copy()
    for i,m in enumerate(STAR_MASK):
        if (fr&m)==0: state[i]=(state[i]-1)&255
FINAL_STAR_X=visible

def paint_stars(dst,xs):
    for x,y,pt in zip(xs,STAR_Y,STAR_PATTERN):
        for dx,dy in STAR_POINTS[pt]:
            xx=(x+dx)&255; yy=y+dy
            if yy<120: dst[yy,xx]=14

# v0.71: stars belong to ALKU only.  They are live SCREEN5 sprites during the
# credits/floor section, but the U2A spaceship scene must begin on a clean black
# sky.  Earlier restored-star builds baked the final ALKU stars into the U2A
# baseline, leaving stars visibly above/behind the ship as it entered from the top.
# Generate every U2A frame against a starless baseline instead.  The transition
# still happens on VBlank: sprite stars disappear atomically as the first U2A
# page takes over, so there is no intermediate grey/dirty frame.
base=np.zeros((192,256),np.uint8); base[120:192]=LAND[:,:256]

# Keep the runtime table ABI, but make the sparse bitmap star patch empty.
# write_u2a_star_patch_page therefore becomes a no-op without special-case code.
base_sky=((base[:120,0::2]<<4)|base[:120,1::2]).astype(np.uint8)
star_patch=[]
for y in range(120):
    xs=np.flatnonzero(base_sky[y])
    for xb in xs: star_patch.append((y,int(xb),int(base_sky[y,xb])))
assert len(star_patch)==0

co,scene_pal=scene_init(); sp=np.array(scene_pal,np.int32); pp=PAL.astype(np.int32); MAP=((sp[:,None,:]-pp[None,:,:])**2).sum(2).argmin(1).astype(np.uint8); anim=Anim(co)
frames=[]
uf=0
while not anim.end:
    if uf>0: anim.step()
    oi,mask=render_objects(co,scene_pal,anim.fov,MAP); out=base.copy(); mm=mask[:192]; out[mm]=oi[:192][mm]; frames.append(out); uf+=1
    if uf>2000: raise RuntimeError('U2A animation did not terminate')
print('U2A rendered frames:',len(frames))

def pack_screen5(f): return ((f[:,0::2]<<4)|f[:,1::2]).astype(np.uint8)
basep=pack_screen5(base); packs=[pack_screen5(f) for f in frames]

# Delta packet: [run_count][xbyte,y,len][literal bytes]... ; page i already has i-2.
# Changed runs separated by <= DELTA_MERGE_GAP unchanged bytes are merged.
packets=[]; stats=[]
for i,pck in enumerate(packs):
    prev=basep if i<2 else packs[i-2]; diff=(pck!=prev); runs=[]
    for y in range(192):
        xs=np.flatnonzero(diff[y])
        if not len(xs): continue
        x0=last=int(xs[0])
        for xv in xs[1:]:
            x=int(xv)
            if x-last-1>DELTA_MERGE_GAP:
                runs.append((x0,y,last-x0+1,bytes(pck[y,x0:last+1]))); x0=x
            last=x
        runs.append((x0,y,last-x0+1,bytes(pck[y,x0:last+1])))
    if len(runs)>255: raise RuntimeError(f'frame {i}: {len(runs)} runs > 255')
    pkt=bytearray([len(runs)])
    for xb,y,n,lit in runs:
        assert 1<=n<=128
        pkt += bytes([xb,y,0 if n==128 else n]); pkt += lit
    if len(pkt)>BANK: raise RuntimeError(f'frame {i}: packet {len(pkt)} > bank')
    packets.append(bytes(pkt)); stats.append({'runs':len(runs),'bytes':len(pkt),'literal':sum(r[2] for r in runs)})

# ---------------------------------------------------------------------------
# 512 KiB ASCII8 payload allocation. Bank0 remains assembly code.
# ---------------------------------------------------------------------------
payload=[bytearray([0xFF])*BANK for _ in range(63)] # ROM banks 1..63
next_bank=1
asset_upload=[]
def place_asset(name,data,vram_linear):
    global next_bank
    pos=0; v=vram_linear
    while pos<len(data):
        # A direct VDP port upload may not cross an R14 16 KiB VRAM window.
        # Split on both ROM-bank and VRAM-window boundaries.
        vroom=0x4000-(v&0x3fff)
        n=min(BANK,vroom,len(data)-pos); b=next_bank; next_bank+=1
        if b>63: raise RuntimeError('out of ROM banks while placing assets')
        payload[b-1][:n]=data[pos:pos+n]
        asset_upload.append((b,0,v,n,name))
        pos+=n; v+=n

# SCREEN5 page2 = 0x10000, page3 = 0x18000. Font atlas is page2 y=144.
place_asset('phase0_left', assets['phase0_left'], 0x10000 + 0*128)
place_asset('phase0_right',assets['phase0_right'],0x10000 + 72*128)
place_asset('phase1_left', assets['phase1_left'], 0x18000 + 0*128)
place_asset('phase1_right',assets['phase1_right'],0x18000 + 72*128)
place_asset('font_atlas', assets['font_atlas'], 0x10000 + 144*128)
stream_first_bank=next_bank

# Fit complete frame packets within individual 8 KiB banks; frame table can then
# map once and use OTIR without any mapper boundary checks in the hot path.
frame_index=[]; curbank=next_bank; curoff=0
for i,pkt in enumerate(packets):
    if curoff+len(pkt)>BANK:
        curbank+=1; curoff=0
    if curbank>63: raise RuntimeError(f'U2A stream exceeds 512 KiB at frame {i}')
    payload[curbank-1][curoff:curoff+len(pkt)]=pkt
    frame_index.append((curbank,curoff)); curoff+=len(pkt)

# The U2A stream leaves enough slack in its final bank for the 4.6 KiB ALKU
# edge-guard table. Keep it in one bank so the runtime only maps once/update.
if curoff+len(edge_guard_table)>BANK:
    curbank+=1; curoff=0
if curbank>63: raise RuntimeError('edge guard table exceeds 512 KiB ROM')
edge_guard_bank=curbank; edge_guard_off=curoff
payload[curbank-1][curoff:curoff+len(edge_guard_table)]=edge_guard_table
curoff += len(edge_guard_table)
next_bank=curbank+1

(GEN/'payload_banks_1_63.bin').write_bytes(b''.join(payload))

# Assembly includes: asset upload table, frame index, star baseline patch, constants.
def vparts(addr): return ((addr>>14)&7, addr&0x3fff)
au=['; generated asset upload chunks: bank, romoff, r14, vaddr-lo, vaddr-hi, blocks, tail','asset_upload_table:']
for b,off,v,n,name in asset_upload:
    r14,va=vparts(v); blocks=n//256; tail=n%256
    au.append(f'    db {b},{off&255},{off>>8},{r14},{va&255},{va>>8},{blocks},{tail} ; {name} {n}')
au.append('    db 0')
(GEN/'asset_upload.inc').write_text('\n'.join(au)+'\n')

ui=['; generated U2A frame index: bank, offset lo, offset hi','U2A_FRAME_COUNT equ '+str(len(frame_index)),'U2A_ALKU_FRAMES equ '+str(ALKU_FRAMES),f'EDGE_GUARD_BANK equ {edge_guard_bank}',f'EDGE_GUARD_OFF equ {edge_guard_off}','u2a_frame_index:']
flat=[]
for b,o in frame_index: flat += [b,o&255,o>>8]
for i in range(0,len(flat),18): ui.append('    db '+','.join(map(str,flat[i:i+18])))
ui.append(''); ui.append('u2a_star_patch:'); ui.append('    db '+str(len(star_patch)))
spbytes=[]
for y,xb,val in star_patch: spbytes += [y,xb,val]
for i in range(0,len(spbytes),18): ui.append('    db '+','.join(map(str,spbytes[i:i+18])))
(GEN/'u2a_data.inc').write_text('\n'.join(ui)+'\n')

# Preview / reports.
rgb=PAL[base]; Image.fromarray(rgb).resize((1024,768),Image.Resampling.NEAREST).save(GEN/'u2a_static_background.png')
sel=[0,30,60,100,120,150,180,240,270,320,400,500]
sel=[x for x in sel if x<len(frames)]; cs=Image.new('RGB',(768,((len(sel)+2)//3)*210),'black'); dr=ImageDraw.Draw(cs)
for j,i in enumerate(sel):
    im=Image.fromarray(PAL[frames[i]]).resize((256,192),Image.Resampling.NEAREST); x=(j%3)*256; y=(j//3)*210; cs.paste(im,(x,y)); dr.text((x+3,y+194),f'U2A {i}',fill='white')
cs.save(GEN/'u2a_frames_contact.png')
meta={
 'alku_frames_before_u2a':ALKU_FRAMES,
 'final_star_x':FINAL_STAR_X,
 'star_patch_bytes':len(star_patch)*3+1,
 'u2a_frames':len(frames),
 'delta_merge_gap':DELTA_MERGE_GAP,
 'delta_total_packet_bytes':sum(x['bytes'] for x in stats),
 'delta_avg_packet_bytes':sum(x['bytes'] for x in stats)/len(stats),
 'delta_max_packet_bytes':max(x['bytes'] for x in stats),
 'delta_avg_runs':sum(x['runs'] for x in stats)/len(stats),
 'delta_max_runs':max(x['runs'] for x in stats),
 'stream_first_bank':stream_first_bank,
 'last_used_bank':max(b for b,_ in frame_index),
 'free_banks_after_stream':63-max(b for b,_ in frame_index),
 'edge_guard_table_bytes':len(edge_guard_table),
 'edge_guard_bank':edge_guard_bank,
 'edge_guard_offset':edge_guard_off,
 'palette_grid':palgrid,
 'asset_upload_chunks':[{'bank':b,'vram':v,'bytes':n,'name':name} for b,_,v,n,name in asset_upload],
}
(GEN/'asset_report.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps(meta,indent=2))
