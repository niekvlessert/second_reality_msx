#!/usr/bin/env python3
from pathlib import Path
import hashlib, json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SRC=ROOT/'src/components/mode6_frozen_screen5_assets/plasma_physical_64k.bin'
OUT=ROOT/'build/screen8_colorwave'
OUT.mkdir(parents=True,exist_ok=True)
packed=SRC.read_bytes(); assert len(packed)==0x10000

# Reconstruct the original logical SCREEN12 payload from the accepted physical
# preload.  v0.46 made one remaining layout mistake here: it treated the packed
# physical regions as two directly interleavable 32 KiB byte lanes.  The v0.43
# source generator documents the actual mapping:
#
#   logical A -> physical P=(A>>1)|((A&1)<<16)
#
# with logical 00000h..07FFFh holding the left 256x128 strip and logical
# 10000h..17FFFh the right 256x128 strip.  First restore the four packed
# physical 16 KiB regions, invert that mapping byte-exactly, then concatenate
# the two 256-pixel strips *per scanline*.  This removes the artificial
# green->pink discontinuity that remained at source row 63/64 in v0.46.
phys_src=bytearray(0x20000)
source_regions=((0x00000,0x04000),(0x08000,0x0C000),(0x10000,0x14000),(0x18000,0x1C000))
pos=0
for a,b in source_regions:
    phys_src[a:b]=packed[pos:pos+(b-a)]
    pos += b-a
assert pos==0x10000

def inverse_logical(base):
    out=bytearray(0x8000)
    for i in range(0x8000):
        A=base+i
        P=(A>>1)|((A&1)<<16)
        out[i]=phys_src[P]
    return bytes(out)

left=inverse_logical(0x00000)
right=inverse_logical(0x10000)
yjk_wide=bytearray(0x10000)
for y in range(128):
    d=y*512
    yjk_wide[d:d+256]=left[y*256:(y+1)*256]
    yjk_wide[d+256:d+512]=right[y*256:(y+1)*256]
assert len(yjk_wide)==512*128
(OUT/'source_yjk_512x128.bin').write_bytes(yjk_wide)

# V9958 YJK -> 5-bit RGB, then nearest fixed SCREEN8 GGGRRRBB colour.
def s6(v): return v-64 if v>=32 else v
def clip5(v): return 0 if v<0 else 31 if v>31 else v
rlevels=(0,4,9,13,18,22,27,31)
blevels=(0,9,18,31)  # SCREEN8 B=0..3 -> V9938 levels 0,2,4,7 -> 5-bit DAC approx

def nearest(v, levels):
    return min(range(len(levels)), key=lambda i:(abs(levels[i]-v),i))

def to_s8_4(q):
    k=s6((q[0]&7)|((q[1]&7)<<3))
    j=s6((q[2]&7)|((q[3]&7)<<3))
    out=[]
    for b in q:
        y=b>>3
        r=clip5(y+j)
        g=clip5(y+k)
        bl=clip5((5*y-2*j-k+2)//4)
        rr=nearest(r,rlevels); gg=nearest(g,rlevels); bb=nearest(bl,blevels)
        out.append((gg<<5)|(rr<<2)|bb)
    return out

wide8=bytearray(0x10000)
for p in range(0,0x10000,4):
    wide8[p:p+4]=bytes(to_s8_4(yjk_wide[p:p+4]))

# The old V9958 helper combined horizontal R#26/R#27 scrolling with V9938 R#23
# vertical scrolling.  V9938 has no pixel-precise horizontal scroll, so retain a
# 256-pixel crop of the essentially repeating 512-wide source and preserve the
# vertical motion.  The source is 128 lines high; build a seamless 256-line
# SCREEN8 page by mirroring it.  This makes both joins exact:
#   row127 == row128, row255 == row0
# and eliminates the v0.45 green->pink hard line during R#23 scrolling.
WIDE_W=512; SRC_H=128; VIEW_W=256
crop_x=0
rows=[bytes(wide8[y*WIDE_W+crop_x:y*WIDE_W+crop_x+VIEW_W]) for y in range(SRC_H)]
assert all(len(r)==256 for r in rows)
rows256=rows + list(reversed(rows))
scr8=b''.join(rows256)
assert len(scr8)==0x10000
assert scr8[127*256:128*256] == scr8[128*256:129*256]
assert scr8[255*256:256*256] == scr8[0:256]
(OUT/'screen8_64k.bin').write_bytes(scr8)

# Stage SCREEN8 bitmap page 1.  Logical page1 A=10000h..1FFFFh maps physically
# to R#14 pages 2,3,6,7, which remain disjoint from the unchanged head zoom on
# physical page 5.
phys8=bytearray(0x20000)
for i,v in enumerate(scr8):
    A=0x10000+i
    P=(A>>1)|((A&1)<<16)
    phys8[P]=v
regions=((0x08000,0x0C000),(0x0C000,0x10000),(0x18000,0x1C000),(0x1C000,0x20000))
physical=b''.join(phys8[a:b] for a,b in regions)
assert len(physical)==0x10000
(OUT/'screen8_physical_64k.bin').write_bytes(physical)


def packbits_stream(data: bytes) -> bytes:
    """Simple PackBits-like stream with 0xFF end marker.

    Header 0x00..0x7F: copy header+1 literal bytes.
    Header 0x80..0xFE: repeat next byte (header&0x7F)+1 times.
    Header 0xFF: end of stream.
    The encoder never emits 0xFF except as terminator.
    """
    out=bytearray(); i=0; n=len(data)
    while i<n:
        j=i+1
        while j<n and data[j]==data[i] and (j-i)<127:
            j+=1
        run=j-i
        if run>=3:
            out.append(0x80 | (run-1))
            out.append(data[i])
            i=j
            continue
        lit_start=i
        i+=run
        while i<n:
            j=i+1
            while j<n and data[j]==data[i] and (j-i)<127:
                j+=1
            run=j-i
            if run>=3 or (i-lit_start)>=128:
                break
            i+=run
        lit_len=i-lit_start
        out.append(lit_len-1)
        out.extend(data[lit_start:i])
    out.append(0xFF)
    return bytes(out)

# v2.99J: split the 64 KiB physical SCREEN8 page into 128 independent
# 512-byte PackBits chunks.  A whole 16 KiB page decode in one MUSIC1 tick
# caused long DI windows and corrupted/slowed the live head-zoom scene.  Each
# chunk is self-terminating and never crosses an 8 KiB mapper bank.
CHUNK_RAW=512
packed_chunks=[]
for chunk_idx in range(0x10000//CHUNK_RAW):
    raw_chunk=physical[chunk_idx*CHUNK_RAW:(chunk_idx+1)*CHUNK_RAW]
    pc=packbits_stream(raw_chunk)
    packed_chunks.append(pc)

chunk_records=[]
packed_banks=[]
bank=140
pos=0
buf=bytearray([0xFF])*0x2000
for chunk_idx,pc in enumerate(packed_chunks):
    if pos+len(pc)>0x2000:
        (OUT/f'bank_{bank:04d}.bin').write_bytes(buf)
        packed_banks.append(bank)
        bank+=1; pos=0; buf=bytearray([0xFF])*0x2000
    if bank>143:
        raise SystemExit(('SCREEN8 512-byte chunk stream exceeded banks 140..143',bank,chunk_idx))
    addr=0x6000+pos
    buf[pos:pos+len(pc)]=pc
    chunk_records.append((bank,addr,len(pc)))
    pos+=len(pc)
(OUT/f'bank_{bank:04d}.bin').write_bytes(buf)
packed_banks.append(bank)
# record format consumed by runtime_late_sequence: bank word + CPU source word.
rec=bytearray()
for b,a,_ in chunk_records:
    rec += int(b).to_bytes(2,'little') + int(a).to_bytes(2,'little')
(OUT/'chunk_records.bin').write_bytes(rec)
assert len(chunk_records)==128 and len(rec)==512
# Independent inverse check of logical bitmap page 1.
got=bytearray(0x10000)
for i in range(0x10000):
    A=0x10000+i
    P=(A>>1)|((A&1)<<16)
    got[i]=phys8[P]
assert bytes(got)==scr8

rep={
 'format':'Second Reality color-wave SCREEN8 raster v5 smooth vertical-scroll',
 'source':'accepted v0.43 SCREEN12 physical preload inverse-mapped to two logical 256x128 strips',
 'source_geometry':'512x128 YJK texture',
 'source_layout':'inverse SCREEN12 physical mapping into logical 00000-07FFF and 10000-17FFF strips, concatenated horizontally per row',
 'runtime_vdp':'V9938',
 'mode':'GRAPHIC7 / SCREEN8 RGB',
 'pixel_format':'GGGRRRBB',
 'screen8_geometry':'256x256; source x=0..255; rows 0..127 + mirrored 127..0',
 'vertical_wrap':'row127==row128 and row255==row0 byte-exact',
 'runtime_motion':'original V9938 R#23 triangular vertical-scroll term from v0.43 helper; V9958 R#26/R#27 omitted',
 'bytes':len(scr8),
 'visible_bytes':256*212,
 'sha256':hashlib.sha256(scr8).hexdigest(),
 'physical_sha256':hashlib.sha256(physical).hexdigest(),
 'source_yjk_sha256':hashlib.sha256(yjk_wide).hexdigest(),
 'screen8_mapping':'page1 P=((0x10000+i)>>1)|(((0x10000+i)&1)<<16)',
 'physical_regions':[[a,b-1] for a,b in regions],
 'preload_during_zoom_bytes':0x10000,
 'post_zoom_tail_bytes':0,
 'conversion':'correct logical SCREEN12 reconstruction; YJK->5-bit RGB using V9958 formula; nearest V9938 SCREEN8 fixed colour',
 'packed_format':'128 independent 512-byte PackBits streams; 0xFF terminator; no stream crosses an 8 KiB bank',
 'packed_banks':packed_banks,
 'packed_chunk_raw_bytes':CHUNK_RAW,
 'packed_chunk_count':len(chunk_records),
 'packed_total_bytes':sum(len(x) for x in packed_chunks),
 'packed_chunk_max_bytes':max(len(x) for x in packed_chunks),
 'chunk_record_bytes':len(rec),
 'packed_chunks':[{'index':i,'bank':b,'source_addr':a,'packed_bytes':ln} for i,(b,a,ln) in enumerate(chunk_records)]
}
(OUT/'report.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps(rep,indent=2))
