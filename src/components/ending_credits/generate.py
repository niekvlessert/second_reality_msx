#!/usr/bin/env python3
from pathlib import Path
import struct,re,json,hashlib,subprocess,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'build'/'ending_credits'; OUT.mkdir(parents=True,exist_ok=True)
ASM=ROOT/'tools/legacy/z80asm.py'
B=8192
CTRL_BANK=1
RAM_ORG=0x8800
MAGIC1=0x8756; MAGIC2=0x8757
CREDIT_START_TICK=22250  # same visual start as v2.81+
ENTRY_STEPS=24; EXIT_STEPS=24; FRAME_TICKS=3; HOLD_TICKS=200
IMG_X=40; IMG_W=176; IMG_H=110; IMG_FINAL_Y=3
TXT_X=6; TXT_W=244; TXT_H=78; TXT_SRC_Y=112; TXT_FINAL_Y=113
CARD_ROWS=192
# ending state below the reused $8800 intro RAM area
STATE=0x8740; CARD=0x8741; FRAME=0x8742; NEXT_TICK=0x8743; HOLD_END=0x8745
SRC_PAGE=0x8747; LOAD_ACTIVE=0x8748; LOAD_ROW=0x8749; LOAD_PAGEBASE=0x874A
LAST_LOAD_TICK=0x874B; CHUNK_IDX=0x874D; SRC_PTR=0x874E; SRC_END=0x8750; CUR_BANK=0x8752
SCROLL_OFF=0x8754; SCROLL_ROWS=0x8758; LAST_SCROLL_TICK=0x875A
REMAIN=0x875C; FINAL_PAGE=0x875D
S_TICK=0xD3FA

# Explicitly source-owned FF holes. build_clean verifies every byte is still FF
# after all preceding semantic modules have been composed.
HOLES=[
 (661,0x0000,0x2000),(466,0x0003,0x2000),(412,0x007b,0x2000),
 (467,0x0192,0x2000),(1007,0x02ea,0x2000),(377,0x0302,0x2000),(156,0x0393,0x2000),
 (657,0x0446,0x2000),(336,0x051b,0x2000),(889,0x0600,0x2000),(411,0x0600,0x2000),
 (474,0x06b9,0x2000),(468,0x073f,0x2000),(410,0x07ec,0x2000),(696,0x0000,0x1800),
 (851,0x0800,0x2000),(776,0x0800,0x2000),(658,0x0800,0x2000),(148,0x0809,0x2000),
 (199,0x0823,0x2000),(464,0x08d7,0x2000),(458,0x0900,0x2000),(456,0x0925,0x2000),
 (19,0x095a,0x2000),(426,0x0996,0x2000),(772,0x0a00,0x2000),(768,0x0a00,0x2000),
 (686,0x0a4c,0x2000),(952,0x0c00,0x2000),(694,0x0ccc,0x2000),(469,0x0ce9,0x2000),
 (393,0x0d13,0x2000),(388,0x0d2f,0x2000),(149,0x0dff,0x2000),(462,0x0e46,0x2000),
 (459,0x0e89,0x2000),(214,0x0ee1,0x2000),
]

CREDIT_NAMES=['PIC01','PIC02','PIC03','PIC04','PIC05','PIC05B','PIC06','PIC07','PIC08','PIC09','PIC10','PIC10B','PIC11','PIC12','PIC13','PIC14','PIC14B','PIC15','PIC16','PIC17','PIC18']
SPACESHIP_SHOT=ROOT/'src/components/ending_credits/assets/pic02_spaceships.png'
CREDIT_TEXTS=[
['GRAPHICS - MARVEL','MUSIC - SKAVEN','CODE - WILDFIRE'],
['GRAPHICS - MARVEL','MUSIC - SKAVEN','CODE - PSI'],
['GRAPHICS - MARVEL','MUSIC - SKAVEN','CODE - WILDFIRE','ANIMATION - TRUG'],
['','GRAPHICS - PIXEL'],
['GRAPHICS - PIXEL','MUSIC - PURPLE MOTION','CODE - PSI'],
['','MUSIC - PURPLE MOTION','CODE - TRUG'],
['','MUSIC - PURPLE MOTION','CODE - PSI'],
['','MUSIC - PURPLE MOTION','CODE - PSI'],
['','GRAPHICS - PIXEL','MUSIC - PURPLE MOTION'],
['GRAPHICS - PIXEL','MUSIC - PURPLE MOTION','CODE - TRUG','RENDERING - TRUG'],
['GRAPHICS - PIXEL, SKAVEN','MUSIC - PURPLE MOTION','CODE - PSI'],
['GRAPHICS - PIXEL, SKAVEN','MUSIC - PURPLE MOTION','CODE - PSI'],
['','MUSIC - PURPLE MOTION','CODE - WILDFIRE'],
['','MUSIC - PURPLE MOTION','CODE - WILDFIRE'],
['','MUSIC - PURPLE MOTION','CODE - PSI'],
['GRAPHICS - PIXEL','MUSIC - PURPLE MOTION','CODE - TRUG','RENDERING - TRUG'],
['','MUSIC - PURPLE MOTION','CODE - PSI'],
['GRAPHICS - MARVEL','MUSIC - PURPLE MOTION','CODE - PSI'],
['','MUSIC - SKAVEN','CODE - PSI'],
['','GRAPHICS - PIXEL','MUSIC - PURPLE MOTION'],
['GRAPHICS - PIXEL','MUSIC - PURPLE MOTION','CODE - WILDFIRE'],
]

# ---------- IFF ILBM ----------
def iff_chunks(d):
 p=12
 while p+8<=len(d):
  cid=d[p:p+4]; n=struct.unpack('>I',d[p+4:p+8])[0]
  yield cid,d[p+8:p+8+n]
  p += 8+n+(n&1)

def br_row(data,p,need):
 out=bytearray()
 while len(out)<need:
  n=data[p]; p+=1
  if n<=127:
   c=n+1; out+=data[p:p+c]; p+=c
  elif n>=129:
   c=257-n; out+=bytes([data[p]])*c; p+=1
 return bytes(out[:need]),p

def load_ilbm(path):
 d=path.read_bytes(); assert d[:4]==b'FORM' and d[8:12]==b'ILBM'
 ch={k:v for k,v in iff_chunks(d)}
 w,h,x,y,npn,mask,comp,pad,trans,xa,ya,pw,ph=struct.unpack('>HHhhBBBBHBBhh',ch[b'BMHD'][:20])
 cmap=ch[b'CMAP']; pal=[tuple(cmap[i:i+3]) for i in range(0,len(cmap),3)]
 rb=((w+15)//16)*2; p=0; body=ch[b'BODY']; idx=np.zeros((h,w),dtype=np.uint8)
 for yy in range(h):
  planes=[]
  for pl in range(npn+(1 if mask==1 else 0)):
   if comp==1: row,p=br_row(body,p,rb)
   else: row=body[p:p+rb];p+=rb
   if pl<npn: planes.append(row)
  for xx in range(w):
   bi=xx>>3; bit=7-(xx&7); v=0
   for pl,row in enumerate(planes): v|=((row[bi]>>bit)&1)<<pl
   idx[yy,xx]=v
 rgb=np.zeros((h,w,3),dtype=np.uint8)
 for i,c in enumerate(pal): rgb[idx==i]=c
 return Image.fromarray(rgb,'RGB')

# ---------- credits font ----------
def parse_db_matrix(path, rows, cols):
 vals=[]
 for line in path.read_text(errors='ignore').splitlines():
  if re.search(r'\bdb\b',line,re.I):
   part=re.split(r'\bdb\b',line,maxsplit=1,flags=re.I)[1]
   vals += [int(x.strip(),0) for x in part.split(',') if x.strip()]
 if len(vals)<rows*cols: raise SystemExit((path,len(vals),rows*cols))
 return np.array(vals[:rows*cols],dtype=np.uint8).reshape(rows,cols)

cfont=parse_db_matrix(ROOT/'reference/original_pc_source/SecondReality-master/CREDITS/FONA.INC',32,1500)
forder="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/?!:,.\"()+-"
fonap={};fonaw={}; _x=0
for ch in forder:
 while _x<1500 and not np.any(cfont[:,_x]): _x+=1
 b=_x
 while _x<1500 and np.any(cfont[:,_x]): _x+=1
 fonap[ch]=b;fonaw[ch]=_x-b
fonap[' ']=1492;fonaw[' ']=8

def render_credit_text(lines):
 # Preserve the original CREDITS font, but make it pure white and guarantee
 # enough vertical room for the original four-line cards.
 out=np.zeros((TXT_H,TXT_W),dtype=np.uint8)
 n=max(1,len(lines)); slot=TXT_H/n
 for li,s in enumerate(lines):
  if not s: continue
  widths=[fonaw.get(ch,8)+2 for ch in s]; W=max(1,sum(widths)-2)
  src=np.zeros((32,W),dtype=np.uint8); xx=0
  for ch in s:
   w=fonaw.get(ch,8); sp=fonap.get(ch,fonap[' '])
   if ch!=' ': src[:,xx:xx+w]=cfont[:,sp:sp+w]
   xx+=w+2
  max_h=min(17,max(12,int(slot)-2))
  scale=min(max_h/32,(TXT_W-4)/max(1,W))
  nw=max(1,round(W*scale)); nh=max(1,round(32*scale))
  # LANCZOS then threshold: retain the shape but avoid gray antialias pixels.
  im=Image.fromarray((src*255).astype(np.uint8),'L').resize((nw,nh),Image.Resampling.LANCZOS)
  a=(np.array(im)>=96).astype(np.uint8)*255
  x0=max(0,(TXT_W-nw)//2); yy=int(round(li*slot+(slot-nh)/2))
  hh=min(nh,TXT_H-yy); ww=min(nw,TXT_W-x0)
  if hh>0 and ww>0: out[yy:yy+hh,x0:x0+ww]=a[:hh,:ww]
 return out

def packbits(row):
 out=bytearray(); i=0; n=len(row)
 while i<n:
  j=i+1
  while j<n and row[j]==row[i] and j-i<128:j+=1
  run=j-i
  if run>=3:
   out += bytes((0x80|(run-1),row[i])); i=j; continue
  st=i; i+=run
  while i<n and i-st<128:
   j=i+1
   while j<n and row[j]==row[i] and j-i<128:j+=1
   rr=j-i
   if rr>=3: break
   i+=rr
  out.append(i-st-1); out+=row[st:i]
 return bytes(out)

def rgb3_palette_for_image(a, k=14):
 # Force both black and white into every credit-image palette. This preserves
 # dark logo/text contours (important for cards like SECOND REALITY) while
 # still leaving 14 adaptive colors for the rest of the picture.
 q=np.rint(a.astype(np.float32)*7/255).astype(np.int16)
 vals,cnts=np.unique(q.reshape(-1,3),axis=0,return_counts=True)
 order=np.argsort(-cnts); vals=vals[order]; cnts=cnts[order]
 fixed=[(0,0,0),(7,7,7)]
 candidates=[tuple(int(x) for x in v) for v in vals if tuple(int(x) for x in v) not in fixed]
 if not candidates:
  pal3=[(0,0,0)] + [(0,0,0)]*k + [(7,7,7)]
  pg=np.array(pal3,dtype=np.int16)
  idx=((q[:,:,None,:]-pg[None,None,:,:])**2).sum(axis=3).argmin(axis=2).astype(np.uint8)
  return pal3,idx
 seed=[np.array(candidates[0],dtype=np.float64)]
 while len(seed)<k and candidates:
  c=np.array(seed)
  vv=np.array(candidates,dtype=np.int16)
  d=((vv[:,None,:]-c[None,:,:])**2).sum(axis=2).min(axis=1)
  counts=np.array([cnts[[tuple(int(x) for x in v) for v in vals].index(tuple(v))] if False else 1 for v in vv])
  # weighted farthest-point, but simple deterministic scoring is sufficient.
  score=d
  added=False
  for idx2 in np.argsort(-score):
   cand=vv[idx2]
   if not any(np.array_equal(cand,np.rint(x).astype(np.int16)) for x in seed):
    seed.append(cand.astype(np.float64)); added=True; break
  if not added: break
 while len(seed)<k: seed.append(seed[-1].copy())
 centers=np.array(seed)
 vv=np.array(candidates,dtype=np.int16)
 for _ in range(16):
  d=((vv[:,None,:]-centers[None,:,:])**2).sum(axis=2)
  lab=d.argmin(axis=1)
  nxt=centers.copy()
  for j in range(k):
   m=(lab==j)
   if np.any(m): nxt[j]=vv[m].mean(axis=0)
  nxt=np.clip(np.rint(nxt),0,7)
  if np.array_equal(nxt,centers): break
  centers=nxt
 cols=[(0,0,0)]
 for c in centers.astype(np.int16):
  z=tuple(int(x) for x in c)
  if z not in cols and z!=(7,7,7): cols.append(z)
 for v in vals:
  z=tuple(int(x) for x in v)
  if z not in cols and z!=(7,7,7): cols.append(z)
  if len(cols)>=1+k: break
 cols=cols[:1+k]
 while len(cols)<1+k: cols.append(cols[-1] if cols else (0,0,0))
 pal3=cols+[(7,7,7)]
 pg=np.array(pal3,dtype=np.int16)
 idx=((q[:,:,None,:]-pg[None,None,:,:])**2).sum(axis=3).argmin(axis=2).astype(np.uint8)
 return pal3,idx

def load_credit_source(name):
 if name=='PIC02' and SPACESHIP_SHOT.exists():
  im=Image.open(SPACESHIP_SHOT).convert('RGB')
  # Crop to the credit aspect ratio while keeping the incoming ships centered.
  tw,th=IMG_W,IMG_H
  target=tw/th
  w,h=im.size
  crop_w=min(w, int(round(h*target)))
  crop_h=min(h, int(round(crop_w/target)))
  # bias slightly upward to keep the ships prominent.
  x0=max(0,(w-crop_w)//2)
  y0=max(0,min((h-crop_h)//3, h-crop_h))
  im=im.crop((x0,y0,x0+crop_w,y0+crop_h))
  return im
 return load_ilbm(ROOT/f'reference/original_pc_source/SecondReality-master/CREDITS/PICS/{name}.LBM')

def card_asset(name,lines):
 orig=load_credit_source(name)
 im=orig.resize((IMG_W,IMG_H),Image.Resampling.LANCZOS); a=np.array(im,dtype=np.uint8)
 pal3,idx=rgb3_palette_for_image(a,14)
 canvas=np.zeros((192,256),dtype=np.uint8)
 canvas[0:IMG_H,IMG_X:IMG_X+IMG_W]=idx
 ta=render_credit_text(lines)
 # one single pure-white text index: no muddy gray antialias colors.
 ti=np.where(ta>0,15,0).astype(np.uint8)
 canvas[TXT_SRC_Y:TXT_SRC_Y+TXT_H,TXT_X:TXT_X+TXT_W]=np.maximum(
     canvas[TXT_SRC_Y:TXT_SRC_Y+TXT_H,TXT_X:TXT_X+TXT_W],ti)
 records=[]
 for y in range(192):
  row=bytes(((canvas[y,0::2]<<4)|canvas[y,1::2]).astype(np.uint8)); enc=packbits(row); assert len(enc)<=255
  records.append(bytes([len(enc)])+enc)
 prev=np.array([[round(v*255/7) for v in c] for c in pal3],dtype=np.uint8)[canvas]
 (OUT/'previews').mkdir(exist_ok=True); Image.fromarray(prev,'RGB').save(OUT/'previews'/f'{name}.png')
 palbytes=b''.join(bytes([((r&7)<<4)|(b&7),g&7]) for r,g,b in pal3)
 return records,palbytes

cards=[]; palettes=[]
for n,tlines in zip(CREDIT_NAMES,CREDIT_TEXTS):
 rec,pal=card_asset(n,tlines); cards.append(rec);palettes.append(pal)

# ---------- original ENDSCRL text with a clearer pure-white font ----------
# The original ENDSCRL font becomes very thin when reduced from the PC's 640px
# width to MSX 256px. The user explicitly prefers readability here, so use
# Pillow's built-in font (no external font file) and quantize it to pure white.
elines=(ROOT/'reference/original_pc_source/SecondReality-master/ENDSCRL/ENDSCROL.TXT').read_bytes().decode('latin1').splitlines()
# v2.91: ignore the 83 trailing empty source lines so the final signature appears promptly.
while elines and not elines[-1].strip():
 elines.pop()
LINE_H=18

def render_clean_text(text,max_width=248,preferred_size=14):
 text=text.replace('\t','    ')
 if not text.strip(): return np.zeros((24,max_width),dtype=np.uint8)
 size=preferred_size
 while size>=9:
  f=ImageFont.load_default(size=size)
  tmp=Image.new('L',(max_width,32),0); d=ImageDraw.Draw(tmp)
  bb=d.textbbox((0,0),text,font=f)
  w=bb[2]-bb[0]; h=bb[3]-bb[1]
  if w<=max_width-4: break
  size-=1
 f=ImageFont.load_default(size=size)
 tmp=Image.new('L',(max_width,24),0); d=ImageDraw.Draw(tmp)
 bb=d.textbbox((0,0),text,font=f); w=bb[2]-bb[0]; h=bb[3]-bb[1]
 x=max(0,(max_width-w)//2); y=max(0,(24-h)//2-bb[1])
 d.text((x,y),text,font=f,fill=255)
 a=np.array(tmp)
 # Pure-white binary glyphs: no gray palette entries, easier to read on CRT/video.
 return np.where(a>=88,15,0).astype(np.uint8)

scroll_canvas=np.zeros((len(elines)*LINE_H+192,256),dtype=np.uint8)
for li,s in enumerate(elines):
 line=render_clean_text(s,248,14)
 yy=li*LINE_H
 # crop 18 rows around the rendered 24-row line
 srcy=3
 scroll_canvas[yy:yy+LINE_H,4:252]=line[srcy:srcy+LINE_H,:]
scroll_records=[]
for y in range(scroll_canvas.shape[0]):
 row=bytes(((scroll_canvas[y,0::2]<<4)|scroll_canvas[y,1::2]).astype(np.uint8));enc=packbits(row);assert len(enc)<=255
 scroll_records.append(bytes([len(enc)])+enc)
spal=[(0,0,0)]*16;spal[15]=(7,7,7)
scroll_palette=b''.join(bytes([((r&7)<<4)|(b&7),g&7]) for r,g,b in spal)

# Static final page, preloaded into the unused source page during the final card.
final_canvas=np.zeros((192,256),dtype=np.uint8)
def place_final(text,baseline_y,size):
 f=ImageFont.load_default(size=size)
 tmp=Image.new('L',(256,40),0);d=ImageDraw.Draw(tmp)
 bb=d.textbbox((0,0),text,font=f);w=bb[2]-bb[0];h=bb[3]-bb[1]
 x=(256-w)//2; y=(40-h)//2-bb[1]
 d.text((x,y),text,font=f,fill=255)
 a=np.where(np.array(tmp)>=88,15,0).astype(np.uint8)
 top=baseline_y-20
 final_canvas[top:top+40,:]=np.maximum(final_canvas[top:top+40,:],a)
place_final('MSX port by Niek & AI',82,15)
place_final('The End',116,22)
final_records=[]
for y in range(192):
 row=bytes(((final_canvas[y,0::2]<<4)|final_canvas[y,1::2]).astype(np.uint8));enc=packbits(row);assert len(enc)<=255
 final_records.append(bytes([len(enc)])+enc)
(OUT/'previews').mkdir(exist_ok=True)
final_rgb=np.where(final_canvas[:,:,None]==15,255,0).astype(np.uint8).repeat(3,axis=2)
Image.fromarray(final_rgb,'RGB').save(OUT/'previews'/'FINAL.png')
# A representative scroll preview for visual regression checking.
sh=min(192,scroll_canvas.shape[0]); prev=np.zeros((192,256,3),dtype=np.uint8)
prev[:sh]=np.where(scroll_canvas[:sh,:,None]==15,255,0).astype(np.uint8).repeat(3,axis=2)
Image.fromarray(prev,'RGB').save(OUT/'previews'/'ENDSCROLL_FIRST.png')

# ---------- pack row records into FF-hole chunks ----------
hole_i=0; hole_pos=HOLES[0][1]; fragments=[bytearray() for _ in HOLES]
starts=[]
def alloc_records(records):
 global hole_i,hole_pos
 start_chunk=hole_i; start_addr=0x6000+hole_pos
 total=0
 for rec in records:
  while True:
   b,s,e=HOLES[hole_i]
   avail=e-hole_pos
   if len(rec)<=avail:break
   hole_i+=1
   if hole_i>=len(HOLES):raise SystemExit('ending resource holes exhausted')
   hole_pos=HOLES[hole_i][1]
  b,s,e=HOLES[hole_i]
  frag=fragments[hole_i]
  expected=hole_pos-s
  if len(frag)!=expected: raise SystemExit(('fragment position mismatch',hole_i,len(frag),expected))
  frag+=rec; hole_pos+=len(rec); total+=len(rec)
 return start_chunk,start_addr,total

card_starts=[]; card_sizes=[]
for recs in cards:
 st,addr,n=alloc_records(recs);card_starts.append((st,addr));card_sizes.append(n)
scroll_start_chunk,scroll_start_addr,scroll_size=alloc_records(scroll_records)
final_start_chunk,final_start_addr,final_size=alloc_records(final_records)
used_holes=hole_i+1
placements=[]
for i in range(used_holes):
 b,s,e=HOLES[i]; data=bytes(fragments[i]);
 if not data:continue
 fn=f'fragment_{i:02d}_bank_{b:04d}_{s:04x}.bin'; (OUT/fn).write_bytes(data)
 placements.append({'chunk':i,'bank':b,'offset':s,'length':len(data),'file':fn,'end_offset':s+len(data)})
# chunk table covers used holes, with actual data end (not full hole end), except intermediate chunks can switch at fragment end.
# A card never has a row split, so switching at used-data end is safe.
chunk_table=[]
for i in range(used_holes):
 b,s,e=HOLES[i]; used=len(fragments[i]); end=s+used
 chunk_table.append((b,0x6000+s,0x6000+end))

# ---------- motion tables ----------
def ease_out(start,end,steps):
 a=[]
 for i in range(steps):
  u=(i+1)/steps;e=1-(1-u)**3;a.append(int(round(start+(end-start)*e)))
 a[-1]=end;return a
def ease_in(start,end,steps):
 a=[]
 for i in range(steps):
  u=(i+1)/steps;e=u**3;a.append(int(round(start+(end-start)*e)))
 a[-1]=end;return a
def vis(y,h):
 sy=max(0,-y);dy=max(0,y);hh=max(0,min(h-sy,192-dy));return sy,dy,hh
def motion(iylist,tylist,enter):
 out=[]; pi=(-IMG_H if enter else IMG_FINAL_Y); pt=(192 if enter else TXT_FINAL_Y)
 for iy,ty in zip(iylist,tylist):
  isy,idy,ih=vis(iy,IMG_H); psy,pdy,ph=vis(pi,IMG_H)
  if iy>=pi: icy=pdy;ich=max(0,idy-pdy) if ph else 0
  else:
   curbot=min(192,idy+ih); prevbot=min(192,pdy+ph);icy=curbot;ich=max(0,prevbot-curbot) if ph else 0
  tsy,tdy,th=vis(ty,TXT_H); ptsy,ptdy,pth=vis(pt,TXT_H)
  if ty<=pt:
   cb=min(192,tdy+th);pb=min(192,ptdy+pth);tcy=cb;tch=max(0,pb-cb) if pth else 0
  else:
   tcy=ptdy;tch=max(0,tdy-ptdy) if pth else 0
  out.append((isy,idy,ih,icy,ich,TXT_SRC_Y+tsy,tdy,th,tcy,tch));pi=iy;pt=ty
 return out
entry_motion=motion(ease_out(-IMG_H,IMG_FINAL_Y,ENTRY_STEPS),ease_out(192,TXT_FINAL_Y,ENTRY_STEPS),True)
exit_motion=motion(ease_in(IMG_FINAL_Y,-IMG_H,EXIT_STEPS),ease_in(TXT_FINAL_Y,192,EXIT_STEPS),False)
entry_bytes=b''.join(bytes(x) for x in entry_motion);exit_bytes=b''.join(bytes(x) for x in exit_motion)

# ---------- RAM ending runtime ----------
def db_lines(data,per=24):
 return '\n'.join('    db '+','.join(f'0x{x:02X}' for x in data[i:i+per]) for i in range(0,len(data),per))
card_desc=bytearray()
for ci,(ch,addr) in enumerate(card_starts):card_desc+=bytes([ch,addr&255,(addr>>8)&255])
chunks=bytearray()
for bank,st,en in chunk_table:
 chunks+=bytes([bank&255,(bank>>8)&255,st&255,(st>>8)&255,en&255,(en>>8)&255])
pal_blob=b''.join(palettes)

asm=f'''org 0x{RAM_ORG:04X}
S_TICK equ 0x{S_TICK:04X}
STATE equ 0x{STATE:04X}
CARD equ 0x{CARD:04X}
FRAME equ 0x{FRAME:04X}
NEXT_TICK equ 0x{NEXT_TICK:04X}
HOLD_END equ 0x{HOLD_END:04X}
SRC_PAGE equ 0x{SRC_PAGE:04X}
LOAD_ACTIVE equ 0x{LOAD_ACTIVE:04X}
LOAD_ROW equ 0x{LOAD_ROW:04X}
LOAD_PAGEBASE equ 0x{LOAD_PAGEBASE:04X}
LAST_LOAD_TICK equ 0x{LAST_LOAD_TICK:04X}
CHUNK_IDX equ 0x{CHUNK_IDX:04X}
SRC_PTR equ 0x{SRC_PTR:04X}
SRC_END equ 0x{SRC_END:04X}
CUR_BANK equ 0x{CUR_BANK:04X}
SCROLL_OFF equ 0x{SCROLL_OFF:04X}
SCROLL_ROWS equ 0x{SCROLL_ROWS:04X}
LAST_SCROLL_TICK equ 0x{LAST_SCROLL_TICK:04X}
REMAIN equ 0x{REMAIN:04X}
FINAL_PAGE equ 0x{FINAL_PAGE:04X}
MAGIC1 equ 0x{MAGIC1:04X}
MAGIC2 equ 0x{MAGIC2:04X}

entry:
    ld a,(MAGIC1)
    cp 0xA5
    jp nz,init
    ld a,(MAGIC2)
    cp 0x5A
    jp nz,init
main:
    call preload_tick
    ld a,(STATE)
    or a
    jp z,wait_first
    cp 1
    jp z,entry_anim
    cp 2
    jp z,hold_card
    cp 3
    jp z,exit_anim
    cp 4
    jp z,scroll_tick
    jp done

init:
    ld a,0xA5
    ld (MAGIC1),a
    ld a,0x5A
    ld (MAGIC2),a
    xor a
    ld (STATE),a
    ld (CARD),a
    ld (SRC_PAGE),a
    ld (FINAL_PAGE),a
    ld (SCROLL_OFF),a
    ld hl,0xffff
    ld (LAST_LOAD_TICK),hl
    ld (LAST_SCROLL_TICK),hl
    xor a
    ld d,a
    call start_preload_card
    jp main

wait_first:
    ld hl,(S_TICK)
    ld de,{CREDIT_START_TICK}
    or a
    sbc hl,de
    jp c,done
    ld a,(LOAD_ACTIVE)
    or a
    jp nz,flush_preload
    call start_entry
    jp done
flush_preload:
    call load_card_row
    ld a,(LOAD_ACTIVE)
    or a
    jp nz,flush_preload
    call start_entry
    jp done

entry_anim:
    ld a,(FRAME)
    cp {ENTRY_STEPS}
    jp nc,entry_finished
    ld hl,(S_TICK)
    ld de,(NEXT_TICK)
    or a
    sbc hl,de
    jp c,done
    ld a,(FRAME)
    ld hl,entry_motion
    call draw_motion_frame
    ld a,(FRAME)
    inc a
    ld (FRAME),a
    ld hl,(NEXT_TICK)
    ld de,{FRAME_TICKS}
    add hl,de
    ld (NEXT_TICK),hl
    jp done
entry_finished:
    ld hl,(S_TICK)
    ld de,{HOLD_TICKS}
    add hl,de
    ld (HOLD_END),hl
    ld a,2
    ld (STATE),a
    jp done

hold_card:
    ld hl,(S_TICK)
    ld de,(HOLD_END)
    or a
    sbc hl,de
    jp c,done
    xor a
    ld (FRAME),a
    ld hl,(S_TICK)
    ld (NEXT_TICK),hl
    ld a,3
    ld (STATE),a
    jp done

exit_anim:
    ld a,(FRAME)
    cp {EXIT_STEPS}
    jp nc,exit_finished
    ld hl,(S_TICK)
    ld de,(NEXT_TICK)
    or a
    sbc hl,de
    jp c,done
    ld a,(FRAME)
    ld hl,exit_motion
    call draw_motion_frame
    ld a,(FRAME)
    inc a
    ld (FRAME),a
    ld hl,(NEXT_TICK)
    ld de,{FRAME_TICKS}
    add hl,de
    ld (NEXT_TICK),hl
    jp done
exit_finished:
    ld a,(CARD)
    cp 20
    jp z,start_scroll
    inc a
    ld (CARD),a
    ld a,(SRC_PAGE)
    xor 2
    ld (SRC_PAGE),a
    call start_entry
    jp done

start_entry:
    call clear_page1_192
    call apply_card_palette
    xor a
    ld (FRAME),a
    ld hl,(S_TICK)
    ld (NEXT_TICK),hl
    ld a,1
    ld (STATE),a
    ; show SCREEN5 page1
    ld a,0x3f
    ld c,2
    call wrreg
    xor a
    ld c,23
    call wrreg
    ; preload following card into opposite source page while current card animates/holds
    ld a,(CARD)
    cp 20
    jp z,preload_final_page
    inc a
    ld d,a
    ld a,(SRC_PAGE)
    xor 2
    ld e,a
    ld a,d
    ld d,e
    jp start_preload_card

preload_final_page:
    ld a,(SRC_PAGE)
    xor 2
    ld (FINAL_PAGE),a
    ld d,a
    jp start_preload_final

; D=source-page high (0 or 2). Final signature page is already row-compressed.
start_preload_final:
    ld a,d
    add a,a
    ld (LOAD_PAGEBASE),a
    xor a
    ld (LOAD_ROW),a
    inc a
    ld (LOAD_ACTIVE),a
    ld a,{final_start_chunk}
    ld (CHUNK_IDX),a
    ld hl,0x{final_start_addr:04X}
    ld (SRC_PTR),hl
    ld a,{final_start_chunk}
    jp load_chunk_meta_keep_ptr

; A=card index, D=source-page high (0 or 2)
start_preload_card:
    push af
    ld a,d
    add a,a
    ld (LOAD_PAGEBASE),a
    xor a
    ld (LOAD_ROW),a
    inc a
    ld (LOAD_ACTIVE),a
    pop af
    call set_card_stream
    ret

preload_tick:
    ld a,(LOAD_ACTIVE)
    or a
    ret z
    ld hl,(S_TICK)
    ld de,(LAST_LOAD_TICK)
    or a
    sbc hl,de
    ret z
    ld hl,(S_TICK)
    ld (LAST_LOAD_TICK),hl
    jp load_card_row

; A=card index -> resource stream position
set_card_stream:
    ld l,a
    ld h,0
    ld e,l
    ld d,h
    add hl,hl
    add hl,de
    ld de,card_desc
    add hl,de
    ld a,(hl)
    ld (CHUNK_IDX),a
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld (SRC_PTR),de
    ld a,(CHUNK_IDX)
    jp load_chunk_meta_keep_ptr

load_chunk_meta_keep_ptr:
    push de
    call chunk_ptr
    ld a,(hl)
    ld (CUR_BANK),a
    inc hl
    ld a,(hl)
    ld (CUR_BANK+1),a
    inc hl
    inc hl
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld (SRC_END),de
    pop de
    ret
load_next_chunk:
    ld a,(CHUNK_IDX)
    inc a
    ld (CHUNK_IDX),a
    call chunk_ptr
    ld a,(hl)
    ld (CUR_BANK),a
    inc hl
    ld a,(hl)
    ld (CUR_BANK+1),a
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld (SRC_PTR),de
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld (SRC_END),de
    ret
chunk_ptr:
    ld l,a
    ld h,0
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,de
    ld de,chunk_table
    add hl,de
    ret
ensure_chunk:
    ld hl,(SRC_PTR)
    ld de,(SRC_END)
    or a
    sbc hl,de
    ret nz
    jp load_next_chunk

map_chunk:
    ld a,(CUR_BANK+1)
    ld (0x6801),a
    ld a,(CUR_BANK)
    ld (0x6800),a
    ret

load_card_row:
    call ensure_chunk
    di
    call map_chunk
    ld hl,(SRC_PTR)
    ld a,(hl)
    inc hl
    ld (REMAIN),a
    ; set direct VRAM write address for page0/page2 row LOAD_ROW
    ld a,(LOAD_ROW)
    ld e,a
    and 0x80
    ld a,(LOAD_PAGEBASE)
    jr z,lcr_page
    inc a
lcr_page:
    out (0x99),a
    ld a,0x8e
    out (0x99),a
    ld a,e
    and 0x7f
    ld e,a
    ld d,0
    ex de,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ex de,hl
    ld a,e
    out (0x99),a
    ld a,d
    and 0x3f
    or 0x40
    out (0x99),a
    ; restore stream pointer after address arithmetic
    ld hl,(SRC_PTR)
    inc hl
    call decode_row
    ld (SRC_PTR),hl
    ld a,(LOAD_ROW)
    inc a
    ld (LOAD_ROW),a
    cp {CARD_ROWS}
    jr c,lcr_done
    xor a
    ld (LOAD_ACTIVE),a
lcr_done:
    ret

decode_row:
row_loop:
    ld a,(REMAIN)
    or a
    ret z
    ld a,(hl)
    inc hl
    push af
    ld a,(REMAIN)
    dec a
    ld (REMAIN),a
    pop af
    bit 7,a
    jr nz,row_run
    inc a
    ld b,a
    ld a,(REMAIN)
    sub b
    ld (REMAIN),a
    ld c,0x98
    db 0xed,0xb3
    jr row_loop
row_run:
    and 0x7f
    inc a
    ld b,a
    ld a,(hl)
    inc hl
    push af
    ld a,(REMAIN)
    dec a
    ld (REMAIN),a
    pop af
row_run_loop:
    out (0x98),a
    djnz row_run_loop
    jr row_loop

; A=frame, HL=table base. 10 bytes/frame.
draw_motion_frame:
    ld e,a
    ld d,0
    ld a,e
    add a,a
    ld e,a
    ld d,0
    push de
    add hl,de
    add hl,de
    add hl,de
    add hl,de
    pop de
    add hl,de
    ; image clear
    push hl
    inc hl
    inc hl
    inc hl
    ld c,(hl)
    inc hl
    ld e,(hl)
    ld a,e
    or a
    call nz,clear_image
    pop hl
    ld b,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld e,(hl)
    ld a,e
    or a
    call nz,copy_image
    inc hl
    inc hl
    inc hl
    push hl
    inc hl
    inc hl
    inc hl
    ld c,(hl)
    inc hl
    ld e,(hl)
    ld a,e
    or a
    call nz,clear_text
    pop hl
    ld b,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld e,(hl)
    ld a,e
    or a
    call nz,copy_text
    call wait_ce
    ret

wait_ce:
    push bc
wce_loop:
    di
    ld a,2
    out (0x99),a
    ld a,0x8f
    out (0x99),a
    in a,(0x99)
    and 1
    ld b,a
    xor a
    out (0x99),a
    ld a,0x8f
    out (0x99),a
    ld a,b
    or a
    jr z,wce_done
    ei
    nop
    di
    jr wce_loop
wce_done:
    pop bc
    ret

clear_image:
    call wait_ce
    di
    ld a,36
    out (0x99),a
    ld a,0x91
    out (0x99),a
    ld a,{IMG_X}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,c
    out (0x9b),a
    ld a,1
    out (0x9b),a
    ld a,{IMG_W}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,e
    out (0x9b),a
    xor a
    out (0x9b),a
    out (0x9b),a
    out (0x9b),a
    ld a,0xc0
    out (0x9b),a
    ret
clear_text:
    call wait_ce
    di
    ld a,36
    out (0x99),a
    ld a,0x91
    out (0x99),a
    ld a,{TXT_X}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,c
    out (0x9b),a
    ld a,1
    out (0x9b),a
    ld a,{TXT_W}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,e
    out (0x9b),a
    xor a
    out (0x9b),a
    out (0x9b),a
    out (0x9b),a
    ld a,0xc0
    out (0x9b),a
    ret
copy_image:
    call wait_ce
    di
    ld a,32
    out (0x99),a
    ld a,0x91
    out (0x99),a
    ld a,{IMG_X}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,b
    out (0x9b),a
    ld a,(SRC_PAGE)
    out (0x9b),a
    ld a,{IMG_X}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,c
    out (0x9b),a
    ld a,1
    out (0x9b),a
    ld a,{IMG_W}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,e
    out (0x9b),a
    xor a
    out (0x9b),a
    out (0x9b),a
    out (0x9b),a
    ld a,0xd0
    out (0x9b),a
    ret
copy_text:
    call wait_ce
    di
    ld a,32
    out (0x99),a
    ld a,0x91
    out (0x99),a
    ld a,{TXT_X}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,b
    out (0x9b),a
    ld a,(SRC_PAGE)
    out (0x9b),a
    ld a,{TXT_X}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,c
    out (0x9b),a
    ld a,1
    out (0x9b),a
    ld a,{TXT_W}
    out (0x9b),a
    xor a
    out (0x9b),a
    ld a,e
    out (0x9b),a
    xor a
    out (0x9b),a
    out (0x9b),a
    out (0x9b),a
    ld a,0xd0
    out (0x9b),a
    ret

clear_page1_192:
    call wait_ce
    di
    ld a,36
    out (0x99),a
    ld a,0x91
    out (0x99),a
    xor a
    out (0x9b),a
    out (0x9b),a
    out (0x9b),a
    ld a,1
    out (0x9b),a
    xor a
    out (0x9b),a
    inc a
    out (0x9b),a
    ld a,192
    out (0x9b),a
    xor a
    out (0x9b),a
    out (0x9b),a
    out (0x9b),a
    ld a,0xc0
    out (0x9b),a
    call wait_ce
    ret
clear_page1_256:
    call wait_ce
    di
    ld a,36
    out (0x99),a
    ld a,0x91
    out (0x99),a
    xor a
    out (0x9b),a
    out (0x9b),a
    out (0x9b),a
    ld a,1
    out (0x9b),a
    xor a
    out (0x9b),a
    inc a
    out (0x9b),a
    xor a
    out (0x9b),a
    inc a
    out (0x9b),a
    xor a
    out (0x9b),a
    out (0x9b),a
    ld a,0xc0
    out (0x9b),a
    call wait_ce
    ret

apply_card_palette:
    ld a,(CARD)
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld de,card_palettes
    add hl,de
apply_palette_hl:
    di
    xor a
    ld c,16
    call wrreg
    ld b,32
    ld c,0x9a
    db 0xed,0xb3
    ret

start_scroll:
    call clear_page1_256
    ld hl,scroll_palette
    call apply_palette_hl
    xor a
    ld (SCROLL_OFF),a
    ld c,23
    call wrreg
    ld a,0x3f
    ld c,2
    call wrreg
    ld a,{scroll_start_chunk}
    ld (CHUNK_IDX),a
    ld hl,0x{scroll_start_addr:04X}
    ld (SRC_PTR),hl
    ld a,{scroll_start_chunk}
    call load_chunk_meta_keep_ptr
    ld hl,{len(scroll_records)}
    ld (SCROLL_ROWS),hl
    ld hl,0xffff
    ld (LAST_SCROLL_TICK),hl
    ld a,4
    ld (STATE),a
    jp done

scroll_tick:
    ld hl,(SCROLL_ROWS)
    ld a,h
    or l
    jp z,scroll_done
    ld hl,(S_TICK)
    ld de,(LAST_SCROLL_TICK)
    or a
    sbc hl,de
    jp z,done
    ld hl,(S_TICK)
    ld (LAST_SCROLL_TICK),hl
    call ensure_chunk
    di
    call map_chunk
    ld hl,(SRC_PTR)
    ld a,(hl)
    inc hl
    ld (REMAIN),a
    ; increment viewport first, then write new row at its bottom edge
    ld a,(SCROLL_OFF)
    inc a
    ld (SCROLL_OFF),a
    ld e,a
    add a,191
    ld b,a
    ; page1 direct-write base is R14=2/3
    ld a,b
    and 0x80
    ld a,2
    jr z,scr_page
    inc a
scr_page:
    out (0x99),a
    ld a,0x8e
    out (0x99),a
    ld a,b
    and 0x7f
    ld e,a
    ld d,0
    ex de,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ex de,hl
    ld a,e
    out (0x99),a
    ld a,d
    and 0x3f
    or 0x40
    out (0x99),a
    ld hl,(SRC_PTR)
    inc hl
    call decode_row
    ld (SRC_PTR),hl
    ld a,(SCROLL_OFF)
    ld c,23
    call wrreg
    ld hl,(SCROLL_ROWS)
    dec hl
    ld (SCROLL_ROWS),hl
    jp done
scroll_done:
    ; Original scroll has fully left the viewport. Reveal the preloaded static
    ; MSX-port signature page, centered and non-scrolling.
    xor a
    ld c,23
    call wrreg
    ld a,(FINAL_PAGE)
    or a
    jr z,show_final_page0
    ld a,0x5f
    jr show_final_page
show_final_page0:
    ld a,0x1f
show_final_page:
    ld c,2
    call wrreg
    ld hl,scroll_palette
    call apply_palette_hl
    ld a,5
    ld (STATE),a
    jp done

wrreg:
    out (0x99),a
    ld a,c
    or 0x80
    out (0x99),a
    ret

done:
    di
    xor a
    ld c,15
    call wrreg
    ei
    ret

card_desc:
{db_lines(card_desc,24)}
chunk_table:
{db_lines(chunks,24)}
entry_motion:
{db_lines(entry_bytes,20)}
exit_motion:
{db_lines(exit_bytes,20)}
card_palettes:
{db_lines(pal_blob,16)}
scroll_palette:
{db_lines(scroll_palette,16)}
'''
# First assemble the ordinary runtime/tables, then pad to a fixed RAM address for
# the late-music seamless loop helper. The resident MoonSound ISR jumps here only
# after its finite SRM stream reaches the proved order-35 loop boundary.
asm_path=OUT/'ending_runtime_base.asm';asm_path.write_text(asm)
base_bin=OUT/'ending_runtime_base.bin'
subprocess.run([sys.executable,str(ASM),str(asm_path),str(base_bin)],check=True,cwd=ROOT)
base_runtime=base_bin.read_bytes()
_music=json.loads((ROOT/'build/music_skaven_citysync/manifest.json').read_text())
_loop=_music['stream_loop']; MUSIC_HELPER_ADDR=0x97C0
_pad=MUSIC_HELPER_ADDR-(RAM_ORG+len(base_runtime))
if _pad<0: raise SystemExit(('ending runtime overlaps music helper',len(base_runtime),_pad))
helper=f'''\n    defs {_pad},0xFF\nmusic_loop_helper:\n    ld a,0x{_loop['bank_low']:02X}\n    ld (0xD3F9),a\n    ld (0x6000),a\n    ld hl,0x{int(_loop['pointer'],16):04X}\n    ld (0xD3F7),hl\n    xor a\n    ld (0xD3F6),a\n    jp 0xD122\n'''
asm_final=asm+helper
asm_path=OUT/'ending_runtime.asm';asm_path.write_text(asm_final)
runtime_bin=OUT/'ending_runtime.bin'
subprocess.run([sys.executable,str(ASM),str(asm_path),str(runtime_bin)],check=True,cwd=ROOT)
runtime=runtime_bin.read_bytes()
if len(runtime)>0x1f00: raise SystemExit(('ending runtime too large',len(runtime)))
# Source-level overlay for resident runtime ld144h: replace the six-byte stop
# sequence with JP $97C0 + padding. At the loop boundary the helper immediately
# re-enters D122, so S_TICK keeps advancing without a dead VBlank.
(OUT/'bank256_music_end_patch.bin').write_bytes(bytes([0xC3,MUSIC_HELPER_ADDR&255,MUSIC_HELPER_ADDR>>8,0,0,0]))
# bank1 launcher copies RAM runtime once, then jumps into it.
stub=f'''org 0x6000
entry:
    ld a,(0x{MAGIC1:04X})
    cp 0xA5
    jr nz,install
    ld a,(0x{MAGIC2:04X})
    cp 0x5A
    jr z,run
install:
    ld hl,runtime_blob
    ld de,0x{RAM_ORG:04X}
    ld bc,{len(runtime)}
    ldir
run:
    jp 0x{RAM_ORG:04X}
runtime_blob:
{db_lines(runtime,24)}
'''
stubp=OUT/'bank1.asm';stubp.write_text(stub)
stubb=OUT/'bank_0001.bin'
subprocess.run([sys.executable,str(ASM),str(stubp),str(stubb)],check=True,cwd=ROOT)
bctrl=stubb.read_bytes()
if len(bctrl)>B: raise SystemExit(('bank1 overflow',len(bctrl)))
stubb.write_bytes(bctrl+b'\xff'*(B-len(bctrl)))

manifest={
 'format':'Second Reality v2.89 corrected credits + white endscroll + final signature resource pack v1',
 'controller_bank':CTRL_BANK,'ram_runtime_origin':hex(RAM_ORG),'runtime_bytes':len(runtime),'controller_used_bytes':len(bctrl),
 'credit_count':len(cards),'credit_start_tick':CREDIT_START_TICK,'entry_steps':ENTRY_STEPS,'exit_steps':EXIT_STEPS,'frame_ticks':FRAME_TICKS,'hold_ticks':HOLD_TICKS,
 'card_compressed_bytes':card_sizes,'card_total_bytes':sum(card_sizes),'card_starts':[{'chunk':c,'addr':hex(a)} for c,a in card_starts],
 'endscroll_lines':len(elines),'endscroll_rows':len(scroll_records),'endscroll_bytes':scroll_size,'endscroll_seconds_at_52hz':len(scroll_records)/52,'final_signature_bytes':final_size,'final_signature_page':['MSX port by Niek & AI','The End'],
 'resource_used_holes':used_holes,'resource_bytes':sum(len(fragments[i]) for i in range(used_holes)),'placements':placements,
 'chunks':[{'bank':b,'start':hex(st),'end':hex(en)} for b,st,en in chunk_table],
 'motion':'image enters from top / exits upward; text enters from bottom / exits downward; cubic easing; 110px image + 78px dynamic 1-4 line text zone',
 'source_credits':'reference/original_pc_source/SecondReality-master/CREDITS/MAIN.C + PICS/*.LBM + FONA.INC',
 'source_endscroll':'reference/original_pc_source/SecondReality-master/ENDSCRL/MAIN.C + ENDSCROL.TXT + FONA.INC',
 'music_loop':{'helper_ram':hex(MUSIC_HELPER_ADDR),'resident_patch_bank':256,'resident_patch_offset':0x144,**_loop},
 'sha256':{'controller_bank':hashlib.sha256(stubb.read_bytes()).hexdigest()},
}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:manifest[k] for k in ['runtime_bytes','controller_used_bytes','credit_count','card_total_bytes','endscroll_rows','endscroll_bytes','resource_used_holes','resource_bytes']},indent=2))
