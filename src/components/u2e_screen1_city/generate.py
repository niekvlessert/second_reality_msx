#!/usr/bin/env python3
"""Build integrated SCREEN1 City v2m replacement for the old U2E scene.

The input is the exact 901-frame stabilized SCREEN1 payload generated from
original U2E source frames 0,2,4,...,1800. Frames 0/1 are full seeds;
subsequent records are n-2 deltas so the two alternating SCREEN1 pages remain
independently stable. v2.99K keeps the precomputed VRAM-destination delta
model but uses a compact nibble run header, 3-byte packed frame pointers and
record deduplication. The RAM decoder still opens short audio IRQ windows
during heavy frames so city playback remains synchronized with the soundtrack.

The old bank379 U2E controller is replaced. Record data is placed only in
blank <256 NEO-8 banks. A small decoder is copied to RAM $8200 because the
record bank temporarily replaces bank379 at $6000 while decoding.
"""
from pathlib import Path
import hashlib, json, statistics, subprocess, sys
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'build'/'u2e_screen1_city'
OUT.mkdir(parents=True,exist_ok=True)
ASM=ROOT/'tools/legacy/z80asm.py'
B=8192
FRAMES=901
FRAME_SIZE=2848
MERGE_GAP=2
BOUNDS=(0,2048,2816,2848)
CTRL_BANK=379
CTRL_HIGH=(CTRL_BANK>>8)&0xff
CTRL_LOW=CTRL_BANK&0xff
START_TICK=19318
END_TICK=21790
HOLD_PRELOAD_TICK=20000
HOLD_A_BANK=659
HOLD_B_BANK=660
CREDIT01_BANK=661
HOLD_ROWS=192
HOLD_W=256
HOLD_H=192
HOLD_A_SHOW_TICKS=208
BG_FADE_TICK_STEP=2
BG_FADE_STEPS=12
BG_FADE_END_TICK=END_TICK+(BG_FADE_TICK_STEP*BG_FADE_STEPS)
FADE_TICK_STEP=2
FADE_STEPS=16
FADE_START_TICK=END_TICK+HOLD_A_SHOW_TICKS
FINAL_SHOW_TICK=FADE_START_TICK+(FADE_TICK_STEP*FADE_STEPS)
CREDIT01_PRELOAD_TICK=FINAL_SHOW_TICK
CREDIT01_START_TICK=FINAL_SHOW_TICK+220
CREDIT01_FRAME_TICKS=3
CREDIT01_STEPS=24
CREDIT01_IMG_X=32
CREDIT01_IMG_SRC_Y=0
CREDIT01_IMG_W=192
CREDIT01_IMG_H=120
CREDIT01_IMG_FINAL_Y=8
CREDIT01_TEXT_X=8
CREDIT01_TEXT_SRC_Y=128
CREDIT01_TEXT_W=240
CREDIT01_TEXT_H=60
CREDIT01_TEXT_FINAL_Y=130
S_TICK=0xd3fa
MAGIC=0xca82
MAGIC_VALUE=0xb4
LAST_FRAME=0x81c0
NEXT_TICK=0x81c2
HIDDEN=0x81c4
STARTED=0x81c5
DATA_BANK=0x81c6      # 16-bit physical NEO-8 bank
DATA_OFF=0x81cb       # 16-bit offset inside mapped bank
RUNS=0x81c9
RUNLEN=0x81ca
RUNEND=0x81cd         # compact-delta previous VRAM destination end (16-bit)
CAD_ERR=0x81cf        # piecewise cadence error accumulator
RUNIRQ=0x81E0         # span countdown to audio IRQ service window
RUNHDR=0x81E1         # compact gap/length nibble header
RAM_LOADER=0x8200
RAM_MUSIC_SWITCH=0x8400
RAM_HOLD_A_LOADER=0x8500
RAM_HOLD_B_LOADER=0x85C0
RAM_CREDIT01_LOADER=0x8680
RAM_END_GATE=0x87C0
HOLD_A_CHUNK=0x81D0
HOLD_A_SRC=0x81D1
HOLD_A_REMAIN=0x81D3
HOLD_A_LAST_TICK=0x81D4
HOLD_STATE=0x81D6
HOLD_B_CHUNK=0x81D7
HOLD_B_SRC=0x81D8
HOLD_B_REMAIN=0x81DA
HOLD_B_LAST_TICK=0x81DB
AUDIO_READY=0x81E3
MUSIC_SWITCHED=0x81E9
CREDIT01_CHUNK=0x81F0
CREDIT01_SRC=0x81F1
CREDIT01_REMAIN=0x81F3
CREDIT01_LAST_TICK=0x81F4
CREDIT01_FRAME=0x81F6
CREDIT01_NEXT_TICK=0x81F7
ORDER18_HEADER_BANK=411
ORDER18_STREAM_BANK=427
ORDER18_STREAM_LOW=ORDER18_STREAM_BANK&0xff
ORDER18_PCM_FIRST_BANK=394
ORDER18_EARLY_BYTES=118272
ORDER18_TAIL_BYTES=14828
ORDER18_TAIL_RAM=0x21D400
ORDER18_TAIL_BODY_OFFSET=ORDER18_EARLY_BYTES
ORDER18_TAIL_FIRST_BANK=ORDER18_PCM_FIRST_BANK+(ORDER18_TAIL_BODY_OFFSET//8192) # 408
ORDER18_TAIL_FIRST_OFFSET=ORDER18_TAIL_BODY_OFFSET%8192                     # 0x0E00
assert ORDER18_TAIL_FIRST_BANK==408 and ORDER18_TAIL_FIRST_OFFSET==0x0E00
assert ORDER18_TAIL_BYTES==18*256+32*256+7*256+236
# v2.99K city data pool: compact records fit in 134 banks. Keep the original
# 113 established SCREEN1 banks plus only 21 of the 39 reclaimed legacy-U2E
# banks. Physical banks 669..686 are therefore released again for future scenes.
# The packed 3-byte frame pointer carries a 10-bit physical bank and 13-bit
# bank-local offset, matching the 8 MiB / 8 KiB mapper geometry.
DATA_BANKS=(list(range(70,136))+list(range(180,196))+[219]+list(range(221,239))+
            list(range(240,245))+list(range(246,251))+[253,254]+
            list(range(48,57))+[378,380,381,382,383]+list(range(662,669)))
assert len(DATA_BANKS)==134
RELEASED_CITY_BANKS=list(range(669,687))

# v0.76 final U2E ending: first keep the city finale composition as a filled
# Future Crew logo with a lower-right MSX badge, then do a white fade into the
# later ring/dobbelsteen Future Crew screen which must remain in the demo.
# Both 256x192 SCREEN5 images are stored as one-bank row-compressed streams.
FILLED_RGB_TO_INDEX={
    (0,0,0):0,(24,24,96):1,(72,72,80):9,(96,96,106):10,(120,120,132):11,
    (148,148,160):12,(184,184,198):13,(220,220,230):14,(255,255,255):15,
}
RING_RGB_TO_INDEX={
    (0,0,0):0,(10,15,80):9,(30,60,130):10,(60,100,180):11,
    (100,145,220):12,(150,190,245):13,(200,215,250):14,(255,255,255):15,
}
CREDIT01_RGB_TO_INDEX={
    (0,0,0):0,(0,0,36):1,(36,36,73):4,(73,73,146):8,
    (182,182,219):13,(255,255,255):15,
}

def build_screen5_stream(asset_name, rgb_to_index, bank, raw_name):
    img=Image.open(HERE/'assets'/asset_name).convert('RGB')
    if img.size!=(HOLD_W,HOLD_H):
        raise SystemExit((asset_name,'size',img.size))
    idx=[]
    for rgb in img.getdata():
        if rgb not in rgb_to_index:
            raise SystemExit((asset_name,'unexpected colour',rgb))
        idx.append(rgb_to_index[rgb])
    raw=bytearray()
    for y in range(HOLD_H):
        row=idx[y*HOLD_W:(y+1)*HOLD_W]
        for x in range(0,HOLD_W,2):
            raw.append((row[x]<<4)|row[x+1])
    assert len(raw)==HOLD_ROWS*128
    def _packbits(row):
        out=bytearray(); i=0; n=len(row)
        while i<n:
            j=i+1
            while j<n and row[j]==row[i] and j-i<128: j+=1
            run=j-i
            if run>=3:
                out += bytes((0x80|(run-1),row[i])); i=j; continue
            start=i; i+=run
            while i<n and i-start<128:
                j=i+1
                while j<n and row[j]==row[i] and j-i<128: j+=1
                rr=j-i
                if rr>=3: break
                i+=rr
            out.append(i-start-1); out += row[start:i]
        return bytes(out)
    stream=bytearray(); row_sizes=[]
    for y in range(HOLD_ROWS):
        row=bytes(raw[y*128:(y+1)*128]); enc=_packbits(row)
        if len(enc)>255:
            raise SystemExit((asset_name,'row too large',y,len(enc)))
        stream.append(len(enc)); stream += enc; row_sizes.append(len(enc))
    if len(stream)>B:
        raise SystemExit((asset_name,'stream bank overflow',len(stream)))
    bank_bytes=bytes(stream)+b'\xff'*(B-len(stream))
    (OUT/f'bank_{bank:04d}.bin').write_bytes(bank_bytes)
    (OUT/raw_name).write_bytes(raw)
    return img, bytes(stream), bank_bytes, row_sizes

_hold_a_img,_hold_a_stream,_hold_a_bank,_hold_a_row_sizes=build_screen5_stream(
    'futurecrew_filled_msx_hold_screen5.png', FILLED_RGB_TO_INDEX, HOLD_A_BANK,
    'futurecrew_filled_msx_hold_screen5.raw')
_hold_b_img,_hold_b_stream,_hold_b_bank,_hold_b_row_sizes=build_screen5_stream(
    'futurecrew_msx2_hold_screen5.png', RING_RGB_TO_INDEX, HOLD_B_BANK,
    'futurecrew_msx2_ring_screen5.raw')
_credit01_img,_credit01_stream,_credit01_bank,_credit01_row_sizes=build_screen5_stream(
    'credit01_source_screen5.png', CREDIT01_RGB_TO_INDEX, CREDIT01_BANK,
    'credit01_source_screen5.raw')

# First-card vertical motion table. Image descends from above; text rises from below.
def _ease_out_cubic(start,end,steps):
    out=[]
    for i in range(steps):
        u=(i+1)/steps
        e=1.0-(1.0-u)**3
        out.append(int(round(start+(end-start)*e)))
    out[-1]=end
    return out

def _visible_rect(obj_y,height):
    sy=max(0,-obj_y)
    dy=max(0,obj_y)
    hh=max(0,min(height-sy,192-dy))
    return sy,dy,hh
_img_ys=_ease_out_cubic(-CREDIT01_IMG_H,CREDIT01_IMG_FINAL_Y,CREDIT01_STEPS)
_txt_ys=_ease_out_cubic(192,CREDIT01_TEXT_FINAL_Y,CREDIT01_STEPS)
_credit01_motion=[]
_prev_img=(-CREDIT01_IMG_H); _prev_txt=192
for iy,ty in zip(_img_ys,_txt_ys):
    isy,idy,ih=_visible_rect(iy,CREDIT01_IMG_H)
    psy,pdy,ph=_visible_rect(_prev_img,CREDIT01_IMG_H)
    # image moves down: only its vacated top strip needs clearing
    icy=pdy; ich=max(0,idy-pdy) if ph else 0
    tsy,tdy,th=_visible_rect(ty,CREDIT01_TEXT_H)
    ptsy,ptdy,pth=_visible_rect(_prev_txt,CREDIT01_TEXT_H)
    # text moves up: clear only the vacated bottom strip
    cur_bottom=min(192,tdy+th); prev_bottom=min(192,ptdy+pth)
    tcy=cur_bottom; tch=max(0,prev_bottom-cur_bottom) if pth else 0
    _credit01_motion.append((
        CREDIT01_IMG_SRC_Y+isy,idy,ih,icy,ich,
        CREDIT01_TEXT_SRC_Y+tsy,tdy,th,tcy,tch))
    _prev_img=iy; _prev_txt=ty
assert len(_credit01_motion)==CREDIT01_STEPS

raw=(HERE/'assets'/'stable_screen1_frames_901.bin').read_bytes()
assert len(raw)==FRAMES*FRAME_SIZE
frames=[raw[i*FRAME_SIZE:(i+1)*FRAME_SIZE] for i in range(FRAMES)]
# v2.92: in the original U2E flythrough the ship enters the small tunnel under
# the building. The earlier SCREEN1 builder intentionally drew the ship *after*
# all city geometry without a depth test, so the wireframe remained visible
# through the wall and destroyed that illusion. Only frames 106..128 are truly
# behind this building in the wanted MSX timeline; keep every other ship frame
# untouched. These 23 replacement frames were regenerated from the original
# U2E scene geometry with the same city z-buffer and SCREEN1 quantizer, but with
# the ship lines depth-tested against the city surfaces.
_tunnel_start=106; _tunnel_end=129
_tunnel=(HERE/'assets'/'tunnel_occlusion_frames_106_128.bin').read_bytes()
assert len(_tunnel)==(_tunnel_end-_tunnel_start)*FRAME_SIZE
for _fi in range(_tunnel_start,_tunnel_end):
    _o=(_fi-_tunnel_start)*FRAME_SIZE
    frames[_fi]=_tunnel[_o:_o+FRAME_SIZE]

def runs_for(prev,cur):
    out=[]
    for lo,hi in zip(BOUNDS[:-1],BOUNDS[1:]):
        diffs=[i for i in range(lo,hi) if prev[i]!=cur[i]]
        if not diffs: continue
        s=p=diffs[0]
        for j in diffs[1:]:
            if j-p-1 <= MERGE_GAP and j-s < 256:
                p=j
            else:
                out.append((s,p+1)); s=p=j
        out.append((s,p+1))
    return out

# SCREEN1 frame payload is [pattern 2048][name 768][colour 32]. The two
# alternating display pages use different VRAM table bases. Since frame parity
# is known offline, encode the final VRAM write address directly in each delta
# record instead of deriving table + hidden-page address for every span on Z80.
def frame_offset_to_vram(frame_no, s):
    page=frame_no&1
    if s < 2048:
        return s + (0x0800 if page else 0x0000)
    if s < 2816:
        return s + (0x1400 if page else 0x1000)
    return s + (0x1540 if page else 0x1500)

def vram_to_frame_offset(frame_no, a):
    page=frame_no&1
    if page:
        if 0x0800 <= a < 0x1000: return a-0x0800
        if 0x1C00 <= a < 0x1F00: return a-0x1400
        if 0x2040 <= a < 0x2060: return a-0x1540
    else:
        if 0x0000 <= a < 0x0800: return a
        if 0x1800 <= a < 0x1B00: return a-0x1000
        if 0x2000 <= a < 0x2020: return a-0x1500
    raise RuntimeError(('bad precomputed VRAM address',frame_no,hex(a)))

records=[]; frame_report=[]
for i,cur in enumerate(frames):
    if i<2:
        rec=bytes([0])+cur
        frame_report.append({'frame':i,'type':'full','stored_bytes':len(rec),'write_bytes':FRAME_SIZE,'runs':1})
    else:
        rs=runs_for(frames[i-2],cur)
        if len(rs)>255: raise RuntimeError((i,len(rs)))
        # v2.99K compact delta record:
        #   [4][run_count]
        #   per run: [gap4|len4] [optional gap extension] [optional len8] [data]
        # gap nibble 0..14 is relative to previous VRAM destination end.
        # gap nibble F consumes one extra byte: 00..FE is an 8-bit relative gap,
        # FF escapes to an absolute little-endian VRAM address.
        # length nibble 1..15 is direct; 0 consumes len8 where 0 means 256.
        x=bytearray([4,len(rs)]); wb=0; prev_vend=0
        abs_escapes=0; gap_extensions=0; len_extensions=0
        for s0,e in rs:
            ln=e-s0; dest=frame_offset_to_vram(i,s0); gap=dest-prev_vend
            gap_nib=gap if 0 <= gap <= 14 else 15
            len_nib=ln if 1 <= ln <= 15 else 0
            x.append((gap_nib<<4)|len_nib)
            if gap_nib==15:
                gap_extensions += 1
                if 0 <= gap <= 254:
                    x.append(gap)
                else:
                    x += bytes([0xff,dest&255,(dest>>8)&255])
                    abs_escapes += 1
            if len_nib==0:
                x.append(0 if ln==256 else ln)
                len_extensions += 1
            x += cur[s0:e]; wb += ln; prev_vend=dest+ln
        if len(x)>=1+FRAME_SIZE:
            rec=bytes([0])+cur; typ='full'; nr=1; wb=FRAME_SIZE
            abs_escapes=gap_extensions=len_extensions=0
        else:
            rec=bytes(x); typ='delta4'; nr=len(rs)
        frame_report.append({
            'frame':i,'type':typ,'stored_bytes':len(rec),'write_bytes':wb,'runs':nr,
            'gap_extensions':gap_extensions,'absolute_gap_escapes':abs_escapes,
            'length_extensions':len_extensions})
    records.append(rec)

# Deduplicate byte-identical records before mapper-bank packing. This is safe:
# the same record bytes can be replayed into either hidden SCREEN1 page because
# full records derive their destination from HIDDEN and delta records already
# contain parity-specific VRAM destinations.
record_first={}
for i,rec in enumerate(records):
    record_first.setdefault(rec,i)
unique_records=list(record_first)
logical_stored=sum(map(len,records))
unique_stored=sum(map(len,unique_records))

# Pack unique complete records without crossing an 8 KiB mapper bank. Stable
# first-fit-decreasing keeps the hot decoder simple: no mid-record mapper switch.
bank_images={b:bytearray(b'\xff'*B) for b in DATA_BANKS}
used=[0]*len(DATA_BANKS)
record_locations={}
for rec in sorted(unique_records,key=lambda r:(-len(r),record_first[r])):
    if len(rec)>B: raise RuntimeError((record_first[rec],len(rec)))
    for bi,bank in enumerate(DATA_BANKS):
        pos=used[bi]
        if pos+len(rec)<=B:
            bank_images[bank][pos:pos+len(rec)]=rec
            record_locations[rec]=(bank,pos)
            used[bi]+=len(rec)
            break
    else:
        raise RuntimeError('SCREEN1 City compact FFD bank pool exhausted')
locations=[record_locations[rec] for rec in records]
assert all(u>0 for u in used), [i for i,u in enumerate(used) if not u]

# Independent offline reconstruction from the final bank-local representation.
recon=[None]*FRAMES
for i,(bank,ino) in enumerate(locations):
    x=bank_images[bank]; p=ino; typ=x[p]; p+=1
    if typ==0:
        recon[i]=bytes(x[p:p+FRAME_SIZE])
    elif typ==4:
        if i<2: raise RuntimeError('delta seed')
        base=bytearray(recon[i-2]); nr=x[p]; p+=1; prev_vend=0
        for _ in range(nr):
            hdr=x[p]; p+=1
            gap_nib=(hdr>>4)&15
            len_nib=hdr&15
            if gap_nib<15:
                dest=prev_vend+gap_nib
            else:
                ext=x[p]; p+=1
                if ext==0xff:
                    dest=x[p]|(x[p+1]<<8); p+=2
                else:
                    dest=prev_vend+ext
            if len_nib:
                ln=len_nib
            else:
                ln=x[p] or 256; p+=1
            s0=vram_to_frame_offset(i,dest)
            base[s0:s0+ln]=x[p:p+ln]; p+=ln; prev_vend=dest+ln
        recon[i]=bytes(base)
    else: raise RuntimeError((i,typ))
    if recon[i]!=frames[i]: raise RuntimeError(f'offline reconstruction mismatch frame {i}')
for bank,img in bank_images.items():
    (OUT/f'bank_{bank:04d}.bin').write_bytes(img)

loader_asm=f'''\
        org 0x{RAM_LOADER:04X}
HIDDEN    equ 0x{HIDDEN:04X}
DATA_BANK equ 0x{DATA_BANK:04X}
DATA_OFF  equ 0x{DATA_OFF:04X}
RUNS      equ 0x{RUNS:04X}
RUNLEN    equ 0x{RUNLEN:04X}
RUNEND    equ 0x{RUNEND:04X}
RUNIRQ    equ 0x{RUNIRQ:04X}
RUNHDR    equ 0x{RUNHDR:04X}

; Callable decoder entry is exactly RAM_LOADER ($8200).
entry:
        di
        ; Shared bitmap code/ISR may leave R#14 nonzero. SCREEN1 tables all
        ; live in the first 16 KiB, so force CPU VRAM page 0 every record.
        xor a
        out (0x99),a
        ld a,0x8e
        out (0x99),a

        ld a,(DATA_BANK+1)
        ld (0x6801),a
        ld a,(DATA_BANK)
        ld (0x6800),a
        ld hl,(DATA_OFF)
        ld de,0x6000
        add hl,de
        ld a,(hl)
        inc hl
        or a
        jp z,load_full
        cp 4
        jp nz,restore

        ld a,(hl)
        inc hl
        ld (RUNS),a
        ld a,32
        ld (RUNIRQ),a
        xor a
        ld (RUNEND),a
        ld (RUNEND+1),a

 delta_loop:
        ld a,(RUNS)
        or a
        jp z,restore

        ; v2.99K nibble header: high nibble is relative VRAM gap 0..14,
        ; F selects an extension byte (FF then selects absolute addr16).
        ; Low nibble is run length 1..15, 0 selects a len8 extension.
        ld a,(hl)
        inc hl
        ld (RUNHDR),a
        and 0xf0
        rrca
        rrca
        rrca
        rrca
        cp 0x0f
        jp z,delta_gap_ext
        ld e,a
        ld d,0
 delta_rel_dest:
        push hl
        ld hl,(RUNEND)
        add hl,de
        ex de,hl
        pop hl
        jp delta_have_dest
 delta_gap_ext:
        ld a,(hl)
        inc hl
        cp 0xff
        jp z,delta_abs_start
        ld e,a
        ld d,0
        jp delta_rel_dest
 delta_abs_start:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
 delta_have_dest:
        ; Length 0 in the low nibble consumes one extension byte; extension 0
        ; means 256. Keep DE intact while calculating previous-end with BC.
        ld a,(RUNHDR)
        and 0x0f
        jp nz,delta_len_have
        ld a,(hl)
        inc hl
 delta_len_have:
        ld c,a
        push hl
        ld h,d
        ld l,e
        ld b,0
        or a
        jp nz,delta_len_ready
        inc b
 delta_len_ready:
        add hl,bc
        ld (RUNEND),hl
        pop hl

        ; Inline VDP write-address setup (R#14 remains zero in SCREEN1).
        ld a,e
        out (0x99),a
        ld a,d
        and 0x3f
        or 0x40
        out (0x99),a
        ld b,c
        ld c,0x98
        db 0xED,0xB3       ; OTIR, B=0 intentionally means 256 bytes

        ld a,(RUNS)
        dec a
        ld (RUNS),a
        jp z,restore
        ld a,(RUNIRQ)
        dec a
        ld (RUNIRQ),a
        jp nz,delta_loop
        call audio_irq_window
        ld a,32
        ld (RUNIRQ),a
        jp delta_loop

 ; Long frame updates previously kept DI across ~100-155 individual spans.
 ; Every 32 spans, briefly restore the resident controller bank and permit one
 ; pending 52-Hz music IRQ. The stream pointer is safe on the RAM stack while
 ; its data bank is temporarily unmapped.
 audio_irq_window:
        push hl
        ld a,{CTRL_HIGH}
        ld (0x6801),a
        ld a,0x{CTRL_LOW:02X}
        ld (0x6800),a
        ; Music ISR expects VDP status-register select R#15=0.
        xor a
        out (0x99),a
        ld a,0x8f
        out (0x99),a
        ei
        nop
        di
        ; The ISR can alter VDP state; re-establish SCREEN1 CPU VRAM page 0.
        xor a
        out (0x99),a
        ld a,0x8e
        out (0x99),a
        ld a,(DATA_BANK+1)
        ld (0x6801),a
        ld a,(DATA_BANK)
        ld (0x6800),a
        pop hl
        ret

load_full:
        ld a,(HIDDEN)
        or a
        jp z,f_pat0
        push hl
        ld de,0x0800
        call set_vram
        pop hl
        jp f_patgo
f_pat0:
        push hl
        ld de,0x0000
        call set_vram
        pop hl
f_patgo:
        ld a,8
        call copy_blocks

        ld a,(HIDDEN)
        or a
        jp z,f_name0
        push hl
        ld de,0x1c00
        call set_vram
        pop hl
        jp f_namego
f_name0:
        push hl
        ld de,0x1800
        call set_vram
        pop hl
f_namego:
        ld a,3
        call copy_blocks

        ld a,(HIDDEN)
        or a
        jp z,f_col0
        push hl
        ld de,0x2040
        call set_vram
        pop hl
        jp f_colgo
f_col0:
        push hl
        ld de,0x2000
        call set_vram
        pop hl
f_colgo:
        ld bc,0x2098
        db 0xED,0xB3       ; OTIR 32 colour bytes
        jp restore

copy_blocks:
        ld e,a
cb_loop:
        ld bc,0x0098
        db 0xED,0xB3       ; OTIR 256 bytes
        dec e
        jp nz,cb_loop
        ret

set_vram:
        ld a,e
        out (0x99),a
        ld a,d
        and 0x3f
        or 0x40
        out (0x99),a
        ret

restore:
        ld a,{CTRL_HIGH}
        ld (0x6801),a
        ld a,0x{CTRL_LOW:02X}
        ld (0x6800),a
        ; Return to bank379 with interrupts still disabled. The controller
        ; restores VDP status selection and EI only from its common return path.
        ret
'''
loader_src=OUT/'loader_generated.asm'; loader_src.write_text(loader_asm)
loader_bin=OUT/'loader.bin'
subprocess.run([sys.executable,str(ASM),str(loader_src),str(loader_bin)],check=True,cwd=ROOT)
loader=loader_bin.read_bytes(); assert 0<len(loader)<0x180,len(loader)

# Original MAIN/U2.ASM restarts module 0 at order 18 immediately before U2E.
# PCM is preloaded by the preceding v0.51 late bridge; this RAM helper swaps
# the OPL4 wave headers and resident SRM stream exactly at city start.
music_switch_asm=f'''\
        org 0x{RAM_MUSIC_SWITCH:04X}
entry:
        di
        ; Stop/mute Purple Motion before overwriting the part of its PCM image
        ; that overlaps the compact Skaven order18 tail.
        ld d,0x50
        ld b,0x18
mute1:
        ld a,d
        out (0x7e),a
        ld a,0xff
        out (0x7f),a
        inc d
        djnz mute1
        ld d,0x68
        ld b,0x18
mute2:
        ld a,d
        out (0x7e),a
        ld a,0x40
        out (0x7f),a
        inc d
        djnz mute2

        ; Standard Sunrise MoonSound RAM is $200000-$29FFFF. The compact
        ; order18 prefix $200600-$21D3FF was preloaded safely during RAYS.
        ; Copy only its 14,828-byte tail here, after Purple Motion is muted.
        ld a,2
        out (0x7e),a
        ld a,0x11
        out (0x7f),a
        ld a,3
        out (0x7e),a
        ld a,0x21
        out (0x7f),a
        ld a,4
        out (0x7e),a
        ld a,0xd4
        out (0x7f),a
        ld a,5
        out (0x7e),a
        xor a
        out (0x7f),a
        ld a,6
        out (0x7e),a

        ; Tail begins in physical NEO-8 bank 408 at CPU $6E00.
        ld a,0x98
        ld (0x6800),a
        ld a,1
        ld (0x6801),a
        ld hl,0x6e00
        ld d,18
pcm408:
        ld bc,0x007f
        db 0xed,0xb3
        dec d
        jp nz,pcm408

        ; Full physical bank 409.
        ld a,0x99
        ld (0x6800),a
        ld hl,0x6000
        ld d,32
pcm409:
        ld bc,0x007f
        db 0xed,0xb3
        dec d
        jp nz,pcm409

        ; First 2028 bytes of physical bank 410 = 7*256 + 236.
        ld a,0x9a
        ld (0x6800),a
        ld hl,0x6000
        ld d,7
pcm410_blocks:
        ld bc,0x007f
        db 0xed,0xb3
        dec d
        jp nz,pcm410_blocks
        ld bc,0xec7f
        db 0xed,0xb3

        ; Install compact order18 wave headers at $200000.
        ld a,3
        out (0x7e),a
        ld a,0x20
        out (0x7f),a
        ld a,4
        out (0x7e),a
        xor a
        out (0x7f),a
        ld a,5
        out (0x7e),a
        xor a
        out (0x7f),a
        ld a,6
        out (0x7e),a
        ld a,0x{ORDER18_HEADER_BANK&255:02X}
        ld (0x6800),a
        ld a,0x{ORDER18_HEADER_BANK>>8:02X}
        ld (0x6801),a
        ld hl,0x6000
        ld d,6
hdr_loop:
        ld bc,0x007f
        db 0xed,0xb3
        dec d
        jp nz,hdr_loop

        ; Restore city controller mapper and normal wave mode.
        ld a,0x{CTRL_LOW:02X}
        ld (0x6800),a
        ld a,0x{CTRL_HIGH:02X}
        ld (0x6801),a
        ld a,2
        out (0x7e),a
        ld a,0x10
        out (0x7f),a

        ; Restart original module 0 / order 18 stream.
        xor a
        ld (0xc03d),a
        ld (0xd3f2),a
        ld (0xd3f3),a
        ld (0xd3f6),a
        ld (0xd3fd),a
        ld a,0x{ORDER18_STREAM_LOW:02X}
        ld (0xd3f9),a
        ld hl,0x4010
        ld (0xd3f7),hl
        ld hl,250
        ld (0xd3f4),hl
        ld a,1
        ld (0xd3f1),a
        ld (0x{MUSIC_SWITCHED:04X}),a
        ; Caller/main scene path owns interrupt state. R#15 may still select
        ; S#2 here, so do not EI until common done has restored R#15=0.
        nop
        ret
'''
music_switch_src=OUT/'music_switch_generated.asm'; music_switch_src.write_text(music_switch_asm)
music_switch_bin=OUT/'music_switch.bin'
subprocess.run([sys.executable,str(ASM),str(music_switch_src),str(music_switch_bin)],check=True,cwd=ROOT)
music_switch=music_switch_bin.read_bytes(); assert 0<len(music_switch)<0x180,len(music_switch)

def make_hold_loader(loader_addr, stream_bank, chunk_addr, src_addr, remain_addr, cpu_page_base):
    return f'''\
        org 0x{loader_addr:04X}
HOLD_CHUNK equ 0x{chunk_addr:04X}
HOLD_SRC equ 0x{src_addr:04X}
HOLD_REMAIN equ 0x{remain_addr:04X}
entry:
        di
        ld a,0x{stream_bank>>8:02X}
        ld (0x6801),a
        ld a,0x{stream_bank&255:02X}
        ld (0x6800),a
        ld hl,(HOLD_SRC)
        ld de,0x6000
        add hl,de
        ld a,(hl)
        inc hl
        ld (HOLD_REMAIN),a
        ld a,(HOLD_CHUNK)
        bit 7,a
        ld a,{cpu_page_base}
        jp z,hold_page
        inc a
hold_page:
        out (0x99),a
        ld a,0x8e
        out (0x99),a
        ld a,(HOLD_CHUNK)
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
        ld hl,(HOLD_SRC)
        ld de,0x6001
        add hl,de
row_loop:
        ld a,(HOLD_REMAIN)
        or a
        jp z,row_done
        ld a,(hl)
        inc hl
        push af
        ld a,(HOLD_REMAIN)
        dec a
        ld (HOLD_REMAIN),a
        pop af
        bit 7,a
        jp nz,run_token
        inc a
        ld b,a
        ld a,(HOLD_REMAIN)
        sub b
        ld (HOLD_REMAIN),a
        ld c,0x98
        db 0xed,0xb3
        jp row_loop
run_token:
        and 0x7f
        inc a
        ld b,a
        ld a,(hl)
        inc hl
        push af
        ld a,(HOLD_REMAIN)
        dec a
        ld (HOLD_REMAIN),a
        pop af
run_loop:
        out (0x98),a
        djnz run_loop
        jp row_loop
row_done:
        ld de,0x6000
        or a
        sbc hl,de
        ld (HOLD_SRC),hl
        ld a,(HOLD_CHUNK)
        inc a
        ld (HOLD_CHUNK),a
        ld a,0x{CTRL_HIGH:02X}
        ld (0x6801),a
        ld a,0x{CTRL_LOW:02X}
        ld (0x6800),a
        xor a
        out (0x99),a
        ld a,0x8e
        out (0x99),a
        ret
'''

hold_a_loader_asm=make_hold_loader(RAM_HOLD_A_LOADER,HOLD_A_BANK,HOLD_A_CHUNK,HOLD_A_SRC,HOLD_A_REMAIN,2)
hold_a_loader_src=OUT/'hold_a_loader_generated.asm'; hold_a_loader_src.write_text(hold_a_loader_asm)
hold_a_loader_bin=OUT/'hold_a_loader.bin'
subprocess.run([sys.executable,str(ASM),str(hold_a_loader_src),str(hold_a_loader_bin)],check=True,cwd=ROOT)
hold_a_loader=hold_a_loader_bin.read_bytes(); assert len(hold_a_loader)==169,len(hold_a_loader)

hold_b_loader_asm=make_hold_loader(RAM_HOLD_B_LOADER,HOLD_B_BANK,HOLD_B_CHUNK,HOLD_B_SRC,HOLD_B_REMAIN,4)
hold_b_loader_src=OUT/'hold_b_loader_generated.asm'; hold_b_loader_src.write_text(hold_b_loader_asm)
hold_b_loader_bin=OUT/'hold_b_loader.bin'
subprocess.run([sys.executable,str(ASM),str(hold_b_loader_src),str(hold_b_loader_bin)],check=True,cwd=ROOT)
hold_b_loader=hold_b_loader_bin.read_bytes(); assert len(hold_b_loader)==169,len(hold_b_loader)

credit01_loader_asm=make_hold_loader(RAM_CREDIT01_LOADER,CREDIT01_BANK,CREDIT01_CHUNK,CREDIT01_SRC,CREDIT01_REMAIN,0)
credit01_loader_src=OUT/'credit01_loader_generated.asm'; credit01_loader_src.write_text(credit01_loader_asm)
credit01_loader_bin=OUT/'credit01_loader.bin'
subprocess.run([sys.executable,str(ASM),str(credit01_loader_src),str(credit01_loader_bin)],check=True,cwd=ROOT)
credit01_loader=credit01_loader_bin.read_bytes(); assert len(credit01_loader)==169,len(credit01_loader)

# v2.88 standalone ending handoff gate. It runs from RAM so mapper bank 379 can
# safely be replaced by bank 1. The first CALL installs the full ending runtime;
# after that the gate owns the ending forever and services it once per interrupt.
end_gate_asm=f'''\
        org 0x{RAM_END_GATE:04X}
entry:
        di
        xor a
        ld (0x6801),a
        ld a,1
        ld (0x6800),a
        ei
        call 0x6000
ending_loop:
        halt
        call 0x8800
        jp ending_loop
'''
end_gate_src=OUT/'end_gate_generated.asm'; end_gate_src.write_text(end_gate_asm)
end_gate_bin=OUT/'end_gate.bin'
subprocess.run([sys.executable,str(ASM),str(end_gate_src),str(end_gate_bin)],check=True,cwd=ROOT)
end_gate=end_gate_bin.read_bytes(); assert 0<len(end_gate)<64,len(end_gate)


def pal(r,g,b): return bytes([((r&7)<<4)|(b&7),g&7])
colors={0:(0,0,0),1:(0,0,0),2:(1,6,1),3:(3,7,3),4:(2,2,6),5:(4,3,7),6:(5,1,1),7:(3,6,7),8:(7,1,1),9:(7,3,3),10:(6,6,1),11:(6,6,4),12:(1,4,1),13:(6,2,5),14:(5,5,5),15:(7,7,7)}
palette=b''.join(pal(*colors[i]) for i in range(16)); assert len(palette)==32
hold_a_colors={0:(0,0,0),1:(2,2,6),9:(2,2,2),10:(3,3,3),11:(4,4,4),12:(5,5,5),13:(6,6,6),14:(7,7,6),15:(7,7,7)}
hold_a_palette=b''.join(pal(*hold_a_colors.get(i,(0,0,0))) for i in range(16)); assert len(hold_a_palette)==32
hold_b_colors={0:(0,0,0),7:(1,6,7),9:(0,0,2),10:(1,2,4),11:(2,3,5),12:(3,4,6),13:(4,5,7),14:(5,6,7),15:(7,7,7)}
hold_b_palette=b''.join(pal(*hold_b_colors.get(i,(0,0,0))) for i in range(16)); assert len(hold_b_palette)==32
credit01_colors={
    0:(0,0,0),1:(0,0,1),4:(1,1,2),8:(2,2,4),13:(5,5,6),15:(7,7,7),
}
credit01_palette=b''.join(pal(*credit01_colors.get(i,(0,0,0))) for i in range(16)); assert len(credit01_palette)==32
credit01_motion_table=b''.join(bytes(x) for x in _credit01_motion)
assert len(credit01_motion_table)==CREDIT01_STEPS*10
# Background fade: only color index 1 moves from the city-blue tone down to black.
def fade_hold_a_bg(src, t_num, t_den):
    out=bytearray(src)
    rb=src[2]; g=src[3]   # entry 1 at bytes 2/3
    r=(rb>>4)&7; b=rb&7
    rr=(r*(t_den-t_num))//t_den
    gg=(g*(t_den-t_num))//t_den
    bb=(b*(t_den-t_num))//t_den
    out[2:4]=pal(rr,gg,bb)
    return bytes(out)
bg_fade_palettes=b''.join(fade_hold_a_bg(hold_a_palette,step,BG_FADE_STEPS) for step in range(1,BG_FADE_STEPS+1))
# White fade from filled Future Crew screen to a fully white screen.
def blend_pal(src, t_num, t_den):
    out=bytearray()
    for i in range(0,len(src),2):
        rb=src[i]; g=src[i+1]
        r=(rb>>4)&7; b=rb&7
        rr=(r*(t_den-t_num)+7*t_num)//t_den
        gg=(g*(t_den-t_num)+7*t_num)//t_den
        bb=(b*(t_den-t_num)+7*t_num)//t_den
        out += pal(rr,gg,bb)
    return bytes(out)
fade_palettes=b''.join(blend_pal(hold_a_palette,step,FADE_STEPS) for step in range(1,FADE_STEPS+1))

def db_lines(data,per=24):
    return '\n'.join('        db '+','.join(f'0x{x:02X}' for x in data[i:i+per]) for i in range(0,len(data),per))
ptrs=bytearray()
for bank,ino in locations:
    assert 0 <= bank < 1024 and 0 <= ino < 8192
    # 23-bit pointer in three bytes:
    #   byte0 = bank bits 0..7
    #   byte1 = offset bits 0..7
    #   byte2 bits0..1 = bank bits8..9; bits2..6 = offset bits8..12
    ptrs += bytes([bank&255,ino&255,((bank>>8)&3)|(((ino>>8)&0x1f)<<2)])
assert len(ptrs)==FRAMES*3

controller_asm=f'''\
        org 0x6000
S_TICK     equ 0x{S_TICK:04X}
MAGIC      equ 0x{MAGIC:04X}
LAST_FRAME equ 0x{LAST_FRAME:04X}
NEXT_TICK  equ 0x{NEXT_TICK:04X}
HIDDEN     equ 0x{HIDDEN:04X}
STARTED    equ 0x{STARTED:04X}
DATA_BANK  equ 0x{DATA_BANK:04X}
DATA_OFF   equ 0x{DATA_OFF:04X}
RAM_LOADER equ 0x{RAM_LOADER:04X}
RAM_MUSIC_SWITCH equ 0x{RAM_MUSIC_SWITCH:04X}
AUDIO_READY equ 0x{AUDIO_READY:04X}
MUSIC_SWITCHED equ 0x{MUSIC_SWITCHED:04X}
RAM_HOLD_A_LOADER equ 0x{RAM_HOLD_A_LOADER:04X}
RAM_HOLD_B_LOADER equ 0x{RAM_HOLD_B_LOADER:04X}
RAM_CREDIT01_LOADER equ 0x{RAM_CREDIT01_LOADER:04X}
RAM_END_GATE equ 0x{RAM_END_GATE:04X}
HOLD_A_CHUNK equ 0x{HOLD_A_CHUNK:04X}
HOLD_A_SRC equ 0x{HOLD_A_SRC:04X}
HOLD_A_REMAIN equ 0x{HOLD_A_REMAIN:04X}
HOLD_A_LAST_TICK equ 0x{HOLD_A_LAST_TICK:04X}
HOLD_STATE equ 0x{HOLD_STATE:04X}
HOLD_B_CHUNK equ 0x{HOLD_B_CHUNK:04X}
HOLD_B_SRC equ 0x{HOLD_B_SRC:04X}
HOLD_B_REMAIN equ 0x{HOLD_B_REMAIN:04X}
HOLD_B_LAST_TICK equ 0x{HOLD_B_LAST_TICK:04X}
CAD_ERR equ 0x{CAD_ERR:04X}
CREDIT01_CHUNK equ 0x{CREDIT01_CHUNK:04X}
CREDIT01_SRC equ 0x{CREDIT01_SRC:04X}
CREDIT01_REMAIN equ 0x{CREDIT01_REMAIN:04X}
CREDIT01_LAST_TICK equ 0x{CREDIT01_LAST_TICK:04X}
CREDIT01_FRAME equ 0x{CREDIT01_FRAME:04X}
CREDIT01_NEXT_TICK equ 0x{CREDIT01_NEXT_TICK:04X}

entry:
        ld hl,(S_TICK)
        ld de,{END_TICK}
        or a
        sbc hl,de
        jp nc,handle_finale

        ld hl,(S_TICK)
        ld de,{START_TICK}
        or a
        sbc hl,de
        jp c,prestart

        ld a,(MAGIC)
        cp 0x{MAGIC_VALUE:02X}
        call nz,install_loader
        ld a,(STARTED)
        or a
        call z,init_scene
        ld a,(STARTED)
        or a
        jp z,done
        call preload_hold_a_tick

        ld hl,(S_TICK)
        ld de,(NEXT_TICK)
        or a
        sbc hl,de
        jp c,done

        ld hl,(LAST_FRAME)
        ld de,900
        or a
        sbc hl,de
        jp nc,done
        ld hl,(LAST_FRAME)
        inc hl
        ld (LAST_FRAME),hl
        call load_frame
        call flip_hidden
        ld a,(HIDDEN)
        xor 1
        ld (HIDDEN),a

        ld hl,(NEXT_TICK)
        ; v0.84 two-anchor sync experiment. Keep frames 0..199 at the v0.83
        ; 17.50 fps cadence so the correctly synchronized early ship arrival
        ; is untouched. From frames 200..879, increase the short-interval
        ; ratio from 3% to 33% (about 19.5 fps). This advances frame 880 by
        ; exactly 204 music ticks ~= 3.92 s without dropping any frames.
        ; From frame 880 onward return to the original 17.50 fps cadence.
        ld de,200
        ld bc,(LAST_FRAME)
        ld a,b
        cp d
        jp c,cad_normal
        jp nz,cad_check_hi
        ld a,c
        cp e
        jp c,cad_normal
cad_check_hi:
        ld de,880
        ld a,b
        cp d
        jp c,cad_fast
        jp nz,cad_normal
        ld a,c
        cp e
        jp nc,cad_normal
cad_fast:
        ld a,(CAD_ERR)
        add a,33
        jp cadence_apply
cad_normal:
        ld a,(CAD_ERR)
        add a,3
cadence_apply:
        cp 100
        jp c,next_plus3
        sub 100
        ld (CAD_ERR),a
        ld de,2
        add hl,de
        ld (NEXT_TICK),hl
        jp done
next_plus3:
        ld (CAD_ERR),a
        ld de,3
        add hl,de
        ld (NEXT_TICK),hl
        jp done

preload_hold_a_tick:
        ld hl,(S_TICK)
        ld de,{HOLD_PRELOAD_TICK}
        or a
        sbc hl,de
        ret c
        ld a,(HOLD_A_CHUNK)
        cp {HOLD_ROWS}
        ret nc
        ld hl,(S_TICK)
        ld de,(HOLD_A_LAST_TICK)
        or a
        sbc hl,de
        ret z
        ld hl,(S_TICK)
        ld (HOLD_A_LAST_TICK),hl
        call RAM_HOLD_A_LOADER
        ret

preload_hold_b_tick:
        ld a,(HOLD_B_CHUNK)
        cp {HOLD_ROWS}
        ret nc
        ld hl,(S_TICK)
        ld de,(HOLD_B_LAST_TICK)
        or a
        sbc hl,de
        ret z
        ld hl,(S_TICK)
        ld (HOLD_B_LAST_TICK),hl
        call RAM_HOLD_B_LOADER
        ret

preload_credit01_tick:
        ld a,(CREDIT01_CHUNK)
        cp {HOLD_ROWS}
        ret nc
        ld hl,(S_TICK)
        ld de,(CREDIT01_LAST_TICK)
        or a
        sbc hl,de
        ret z
        ld hl,(S_TICK)
        ld (CREDIT01_LAST_TICK),hl
        call RAM_CREDIT01_LOADER
        ret

handle_finale:
        ld a,(HOLD_STATE)
        or a
        jp nz,finale_active
show_first_hold:
first_flush:
        ld a,(HOLD_A_CHUNK)
        cp {HOLD_ROWS}
        jp nc,first_ready
        call RAM_HOLD_A_LOADER
        jp first_flush
first_ready:
        call show_hold_a_screen
        ld a,1
        ld (HOLD_STATE),a
        jp done

finale_active:
        cp 2
        jp z,credit01_wait
        cp 3
        jp z,credit01_animate
        cp 4
        jp z,done
        call preload_hold_b_tick
        ld hl,(S_TICK)
        ld de,{BG_FADE_END_TICK}
        or a
        sbc hl,de
        jp nc,after_bgfade
        ; During the early hold, softly fade the blue background to black.
        ld hl,(S_TICK)
        ld de,{END_TICK}
        or a
        sbc hl,de
        srl h
        rr l
        ld a,l
        or a
        jp z,bgfade_step1
        cp 1
        jp z,bgfade_step2
        cp 2
        jp z,bgfade_step3
        cp 3
        jp z,bgfade_step4
        cp 4
        jp z,bgfade_step5
        cp 5
        jp z,bgfade_step6
        cp 6
        jp z,bgfade_step7
        cp 7
        jp z,bgfade_step8
        cp 8
        jp z,bgfade_step9
        cp 9
        jp z,bgfade_step10
        cp 10
        jp z,bgfade_step11
        ; any larger value before BG_FADE_END_TICK uses the darkest table.
bgfade_step12:
        ld hl,bg_fade_palettes+32*11
        jp apply_runtime_palette
bgfade_step1:
        ld hl,bg_fade_palettes+32*0
        jp apply_runtime_palette
bgfade_step2:
        ld hl,bg_fade_palettes+32*1
        jp apply_runtime_palette
bgfade_step3:
        ld hl,bg_fade_palettes+32*2
        jp apply_runtime_palette
bgfade_step4:
        ld hl,bg_fade_palettes+32*3
        jp apply_runtime_palette
bgfade_step5:
        ld hl,bg_fade_palettes+32*4
        jp apply_runtime_palette
bgfade_step6:
        ld hl,bg_fade_palettes+32*5
        jp apply_runtime_palette
bgfade_step7:
        ld hl,bg_fade_palettes+32*6
        jp apply_runtime_palette
bgfade_step8:
        ld hl,bg_fade_palettes+32*7
        jp apply_runtime_palette
bgfade_step9:
        ld hl,bg_fade_palettes+32*8
        jp apply_runtime_palette
bgfade_step10:
        ld hl,bg_fade_palettes+32*9
        jp apply_runtime_palette
bgfade_step11:
        ld hl,bg_fade_palettes+32*10
        jp apply_runtime_palette

after_bgfade:
        ld a,(HOLD_B_CHUNK)
        cp {HOLD_ROWS}
        jp c,done
        ld hl,(S_TICK)
        ld de,{FADE_START_TICK}
        or a
        sbc hl,de
        jp c,done
        ld hl,(S_TICK)
        ld de,{FINAL_SHOW_TICK}
        or a
        sbc hl,de
        jp nc,show_second_hold
        ; during the white fade, each step lasts FADE_TICK_STEP ticks
        ld hl,(S_TICK)
        ld de,{FADE_START_TICK}
        or a
        sbc hl,de
        srl h
        rr l
        ld a,l
        or a
        jp z,fade_step1
        cp 1
        jp z,fade_step2
        cp 2
        jp z,fade_step3
        cp 3
        jp z,fade_step4
        cp 4
        jp z,fade_step5
        cp 5
        jp z,fade_step6
        cp 6
        jp z,fade_step7
        cp 7
        jp z,fade_step8
        cp 8
        jp z,fade_step9
        cp 9
        jp z,fade_step10
        cp 10
        jp z,fade_step11
        cp 11
        jp z,fade_step12
        cp 12
        jp z,fade_step13
        cp 13
        jp z,fade_step14
        cp 14
        jp z,fade_step15
        ; any larger value before FINAL_SHOW_TICK uses the fully white palette.
fade_step16:
        ld hl,fade_palettes+32*15
        jp apply_runtime_palette
fade_step1:
        ld hl,fade_palettes+32*0
        jp apply_runtime_palette
fade_step2:
        ld hl,fade_palettes+32*1
        jp apply_runtime_palette
fade_step3:
        ld hl,fade_palettes+32*2
        jp apply_runtime_palette
fade_step4:
        ld hl,fade_palettes+32*3
        jp apply_runtime_palette
fade_step5:
        ld hl,fade_palettes+32*4
        jp apply_runtime_palette
fade_step6:
        ld hl,fade_palettes+32*5
        jp apply_runtime_palette
fade_step7:
        ld hl,fade_palettes+32*6
        jp apply_runtime_palette
fade_step8:
        ld hl,fade_palettes+32*7
        jp apply_runtime_palette
fade_step9:
        ld hl,fade_palettes+32*8
        jp apply_runtime_palette
fade_step10:
        ld hl,fade_palettes+32*9
        jp apply_runtime_palette
fade_step11:
        ld hl,fade_palettes+32*10
        jp apply_runtime_palette
fade_step12:
        ld hl,fade_palettes+32*11
        jp apply_runtime_palette
fade_step13:
        ld hl,fade_palettes+32*12
        jp apply_runtime_palette
fade_step14:
        ld hl,fade_palettes+32*13
        jp apply_runtime_palette
fade_step15:
        ld hl,fade_palettes+32*14
apply_runtime_palette:
        di
        xor a
        ld c,16
        call wrreg
        ld b,32
        ld c,0x9a
        db 0xed,0xb3
        jp done

show_second_hold:
        call show_hold_b_screen
        ; v2.88: this is the last point at which the legacy demo dispatcher is
        ; allowed to run. At the next historical tick it enters an unported
        ; ENDLOGO/CRED path and VBlank/music stop. Clear the ending signature and
        ; hand off through RAM while the ring/dice still is already visible.
        xor a
        ld (0x8756),a
        ld (0x8757),a
        jp RAM_END_GATE

credit01_wait:
        ; Legacy one-card POC state is no longer reached; the standalone ending
        ; gate takes ownership directly from show_second_hold.
        jp RAM_END_GATE
credit01_flush:
        ld a,(CREDIT01_CHUNK)
        cp {HOLD_ROWS}
        jp nc,credit01_ready
        call RAM_CREDIT01_LOADER
        jp credit01_flush
credit01_ready:
        call credit01_start_screen
        xor a
        ld (CREDIT01_FRAME),a
        ld hl,{CREDIT01_START_TICK}
        ld (CREDIT01_NEXT_TICK),hl
        ld a,3
        ld (HOLD_STATE),a
        jp done

credit01_animate:
        ld a,(CREDIT01_FRAME)
        cp {CREDIT01_STEPS}
        jp nc,credit01_finished
        ld hl,(S_TICK)
        ld de,(CREDIT01_NEXT_TICK)
        or a
        sbc hl,de
        jp c,done
        ld a,(CREDIT01_FRAME)
        call credit01_draw_frame
        ld a,(CREDIT01_FRAME)
        inc a
        ld (CREDIT01_FRAME),a
        ld hl,(CREDIT01_NEXT_TICK)
        ld de,{CREDIT01_FRAME_TICKS}
        add hl,de
        ld (CREDIT01_NEXT_TICK),hl
        jp done
credit01_finished:
        ld a,4
        ld (HOLD_STATE),a
        jp done

; A = frame index, 10 bytes per frame:
; img sy,dy,h,clear_y,clear_h, txt sy,dy,h,clear_y,clear_h
credit01_draw_frame:
        ld l,a
        ld h,0
        add hl,hl             ; *2
        ld d,h
        ld e,l
        add hl,hl             ; *4
        add hl,hl             ; *8
        add hl,de             ; *10
        ld de,credit01_motion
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
        call nz,credit01_clear_image
        pop hl
        ; image copy
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld e,(hl)
        ld a,e
        or a
        call nz,credit01_copy_image
        ; text entry starts at +5
        inc hl
        inc hl
        inc hl
        ; HL now points to txt sy
        push hl
        inc hl
        inc hl
        inc hl
        ld c,(hl)
        inc hl
        ld e,(hl)
        ld a,e
        or a
        call nz,credit01_clear_text
        pop hl
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld e,(hl)
        ld a,e
        or a
        call nz,credit01_copy_text
        call credit01_wait_ce
        ret

credit01_wait_ce:
        push bc
credit01_wait_ce_loop:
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
        jr z,credit01_wait_ce_done
        ei
        nop
        di
        jr credit01_wait_ce_loop
credit01_wait_ce_done:
        pop bc
        ret

; C=dest Y, E=height. SCREEN5 page1 destination.
credit01_clear_image:
        call credit01_wait_ce
        di
        ld a,36
        out (0x99),a
        ld a,0x91
        out (0x99),a
        ld a,{CREDIT01_IMG_X}
        out (0x9b),a
        xor a
        out (0x9b),a
        ld a,c
        out (0x9b),a
        ld a,1
        out (0x9b),a
        ld a,{CREDIT01_IMG_W}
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

credit01_clear_text:
        call credit01_wait_ce
        di
        ld a,36
        out (0x99),a
        ld a,0x91
        out (0x99),a
        ld a,{CREDIT01_TEXT_X}
        out (0x9b),a
        xor a
        out (0x9b),a
        ld a,c
        out (0x9b),a
        ld a,1
        out (0x9b),a
        ld a,{CREDIT01_TEXT_W}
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

; B=source Y, C=dest Y, E=height. page0 -> page1 HMMM.
credit01_copy_image:
        call credit01_wait_ce
        di
        ld a,32
        out (0x99),a
        ld a,0x91
        out (0x99),a
        ld a,{CREDIT01_IMG_X}
        out (0x9b),a
        xor a
        out (0x9b),a
        ld a,b
        out (0x9b),a
        xor a
        out (0x9b),a
        ld a,{CREDIT01_IMG_X}
        out (0x9b),a
        xor a
        out (0x9b),a
        ld a,c
        out (0x9b),a
        ld a,1
        out (0x9b),a
        ld a,{CREDIT01_IMG_W}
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

credit01_copy_text:
        call credit01_wait_ce
        di
        ld a,32
        out (0x99),a
        ld a,0x91
        out (0x99),a
        ld a,{CREDIT01_TEXT_X}
        out (0x9b),a
        xor a
        out (0x9b),a
        ld a,b
        out (0x9b),a
        xor a
        out (0x9b),a
        ld a,{CREDIT01_TEXT_X}
        out (0x9b),a
        xor a
        out (0x9b),a
        ld a,c
        out (0x9b),a
        ld a,1
        out (0x9b),a
        ld a,{CREDIT01_TEXT_W}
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

credit01_clear_page1:
        call credit01_wait_ce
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
        xor a                 ; NX=256 => low 0, high 1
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
        call credit01_wait_ce
        ret

credit01_start_screen:
        call credit01_clear_page1
        di
        xor a
        ld c,16
        call wrreg
        ld hl,credit01_palette
        ld b,32
        ld c,0x9a
        db 0xed,0xb3
        ld a,0x3f
        ld c,2
        call wrreg
        ld a,0x63
        ld c,1
        call wrreg
        ret

show_hold_a_screen:
        di
        ld a,0x23
        ld c,1
        call wrreg
        xor a
        ld c,15
        call wrreg
        ld a,6
        ld c,0
        call wrreg
        ld a,0x2a
        ld c,8
        call wrreg
        xor a
        ld c,9
        call wrreg
        xor a
        ld c,14
        call wrreg
        xor a
        ld c,18
        call wrreg
        xor a
        ld c,23
        call wrreg
        xor a
        ld c,7
        call wrreg
        ld a,0x3f
        ld c,2
        call wrreg
        xor a
        ld c,16
        call wrreg
        ld hl,hold_a_palette
        ld b,32
        ld c,0x9a
        db 0xed,0xb3
        ld a,0x63
        ld c,1
        call wrreg
        ret

show_hold_b_screen:
        di
        ld a,0x23
        ld c,1
        call wrreg
        xor a
        ld c,15
        call wrreg
        ld a,6
        ld c,0
        call wrreg
        ld a,0x2a
        ld c,8
        call wrreg
        xor a
        ld c,9
        call wrreg
        xor a
        ld c,14
        call wrreg
        xor a
        ld c,18
        call wrreg
        xor a
        ld c,23
        call wrreg
        xor a
        ld c,7
        call wrreg
        ld a,0x5f
        ld c,2
        call wrreg
        xor a
        ld c,16
        call wrreg
        ld hl,hold_b_palette
        ld b,32
        ld c,0x9a
        db 0xed,0xb3
        ld a,0x63
        ld c,1
        call wrreg
        ret

done:
        ; Shared VDP/music ISR may leave status-register selection R#15=2.
        ; Hand control back with R#15=0 so the next VBlank acknowledges S#0.
        di
        xor a
        ld c,15
        call wrreg
        ei
        ret

prestart:
        call install_loader
        ei
        ret

install_loader:
        ld hl,loader_blob
        ld de,RAM_LOADER
        ld bc,{len(loader)}
        ldir
        ld hl,music_switch_blob
        ld de,RAM_MUSIC_SWITCH
        ld bc,{len(music_switch)}
        ldir
        ld hl,hold_a_loader_blob
        ld de,RAM_HOLD_A_LOADER
        ld bc,{len(hold_a_loader)}
        ldir
        ld hl,hold_b_loader_blob
        ld de,RAM_HOLD_B_LOADER
        ld bc,{len(hold_b_loader)}
        ldir
        ld hl,credit01_loader_blob
        ld de,RAM_CREDIT01_LOADER
        ld bc,{len(credit01_loader)}
        ldir
        ld hl,end_gate_blob
        ld de,RAM_END_GATE
        ld bc,{len(end_gate)}
        ldir
        xor a
        ld (HOLD_A_CHUNK),a
        ld (HOLD_A_SRC),a
        ld (HOLD_A_SRC+1),a
        ld (HOLD_STATE),a
        ld (HOLD_B_CHUNK),a
        ld (HOLD_B_SRC),a
        ld (HOLD_B_SRC+1),a
        ld (CREDIT01_CHUNK),a
        ld (CREDIT01_SRC),a
        ld (CREDIT01_SRC+1),a
        ld (CREDIT01_FRAME),a
        ld hl,0xffff
        ld (HOLD_A_LAST_TICK),hl
        ld (HOLD_B_LAST_TICK),hl
        ld (CREDIT01_LAST_TICK),hl
        ld a,0x{MAGIC_VALUE:02X}
        ld (MAGIC),a
        xor a
        ld (STARTED),a
        ld (HIDDEN),a
        ld hl,0xffff
        ld (LAST_FRAME),hl
        ret

; A=value, C=VDP register
wrreg:
        out (0x99),a
        ld a,c
        or 0x80
        out (0x99),a
        ret

init_scene:
        ld a,(AUDIO_READY)
        or a
        ret z
        ld a,(MUSIC_SWITCHED)
        or a
        call z,RAM_MUSIC_SWITCH
        di
        ; Explicitly restore status-register selection before entering SCREEN1.
        xor a
        ld c,15
        call wrreg

        ; Blank first, then establish pure V9938 GRAPHIC1 / SCREEN1 state.
        ld a,0x23
        ld c,1
        call wrreg
        xor a
        ld c,0
        call wrreg
        ld a,6
        ld c,2
        call wrreg
        ld a,0x80
        ld c,3
        call wrreg
        xor a
        ld c,4
        call wrreg
        ld a,1
        ld c,7
        call wrreg
        ld a,0x2a
        ld c,8
        call wrreg
        xor a
        ld c,9
        call wrreg
        xor a
        ld c,10
        call wrreg
        xor a
        ld c,14
        call wrreg
        xor a
        ld c,18
        call wrreg
        xor a
        ld c,23
        call wrreg
        xor a
        ld c,16
        call wrreg
        ld hl,palette
        ld b,32
        ld c,0x9a
        db 0xED,0xB3       ; OTIR palette

        xor a
        ld (HIDDEN),a
        ld hl,0
        call load_frame

        ; Present page 0 only after the complete seed exists in VRAM.
        di
        xor a
        ld c,4
        call wrreg
        ld a,6
        ld c,2
        call wrreg
        ld a,0x80
        ld c,3
        call wrreg
        ld a,0x63
        ld c,1
        call wrreg
        ; Keep DI until the common done path restores R#15=0 and EI.
        ld hl,0
        ld (LAST_FRAME),hl
        ld hl,{START_TICK+3}
        ld (NEXT_TICK),hl
        ld a,3
        ld (CAD_ERR),a
        ld a,1
        ld (HIDDEN),a
        ld (STARTED),a
        ret

; HL=frame number. Pointer table entry is packed 23-bit [bank10,offset13].
load_frame:
        ld d,h
        ld e,l
        add hl,hl
        add hl,de              ; HL = frame * 3
        ld de,frame_ptrs
        add hl,de
        ld a,(hl)
        ld (DATA_BANK),a
        inc hl
        ld e,(hl)              ; offset low
        inc hl
        ld a,(hl)              ; bank high2 + offset high5
        ld b,a
        and 0x03
        ld (DATA_BANK+1),a
        ld a,b
        rrca
        rrca
        and 0x1f
        ld d,a
        ld (DATA_OFF),de
        call RAM_LOADER
        ret

flip_hidden:
        ld a,(HIDDEN)
        or a
        jp z,flip0
        di
        ld a,1
        ld c,4
        call wrreg
        ld a,7
        ld c,2
        call wrreg
        ld a,0x81
        ld c,3
        call wrreg
        ; Loader returned DI; common done path performs EI.
        ret
flip0:
        di
        xor a
        ld c,4
        call wrreg
        ld a,6
        ld c,2
        call wrreg
        ld a,0x80
        ld c,3
        call wrreg
        ret

palette:
{db_lines(palette,16)}
hold_a_palette:
{db_lines(hold_a_palette,16)}
hold_b_palette:
{db_lines(hold_b_palette,16)}
credit01_palette:
{db_lines(credit01_palette,16)}
bg_fade_palettes:
{db_lines(bg_fade_palettes,16)}
fade_palettes:
{db_lines(fade_palettes,16)}

loader_blob:
{db_lines(loader,24)}

music_switch_blob:
{db_lines(music_switch,24)}

hold_a_loader_blob:
{db_lines(hold_a_loader,24)}

hold_b_loader_blob:
{db_lines(hold_b_loader,24)}

credit01_loader_blob:
{db_lines(credit01_loader,24)}

end_gate_blob:
{db_lines(end_gate,24)}

credit01_motion:
{db_lines(credit01_motion_table,20)}

frame_ptrs:
{db_lines(ptrs,24)}
'''
controller_src=OUT/'controller_generated.asm'; controller_src.write_text(controller_asm)
controller_bin=OUT/'bank_0379.bin'
subprocess.run([sys.executable,str(ASM),str(controller_src),str(controller_bin)],check=True,cwd=ROOT)
controller=controller_bin.read_bytes()
if len(controller)>B: raise SystemExit(f'bank379 controller/table overflow: {len(controller)} > {B}')
controller_padded=controller+b'\xff'*(B-len(controller)); controller_bin.write_bytes(controller_padded)

stored=unique_stored; packed=len(DATA_BANKS)*B
vals=[r['stored_bytes'] for r in frame_report[2:]]
writes=[r['write_bytes'] for r in frame_report[2:]]
runs=[r['runs'] for r in frame_report[2:] if r['type']=='delta4']
manifest={
 'format':'Second Reality v2.99K SCREEN1 city compact delta4/audio-safe decoder manifest v1',
 'source_asset':'src/components/u2e_screen1_city/assets/stable_screen1_frames_901.bin',
 'source_asset_sha256':hashlib.sha256(raw).hexdigest(),
 'tunnel_occlusion_asset':'src/components/u2e_screen1_city/assets/tunnel_occlusion_frames_106_128.bin',
 'tunnel_occlusion_sha256':hashlib.sha256(_tunnel).hexdigest(),
 'tunnel_occlusion_frames':[106,128],
 'frames':FRAMES,'frame_size':FRAME_SIZE,'raw_frame_bytes':len(raw),
 'screen':'SCREEN 1 / GRAPHIC1','mapper':'NEO-8 integrated full demo',
 'controller_bank':CTRL_BANK,'controller_entry':'0x6000','ram_loader':'0x8200','ram_music_switch':'0x8400',
 'controller_used_bytes':len(controller),'controller_sha256':hashlib.sha256(controller_padded).hexdigest(),
 'data_banks':DATA_BANKS,'data_bank_count':len(DATA_BANKS),
 'delta_stream_bytes_without_bank_padding':stored,'delta_bank_aligned_bytes':packed,
 'logical_record_bytes_before_dedup':logical_stored,
 'deduplicated_record_bytes_saved':logical_stored-unique_stored,
 'unique_record_count':len(unique_records),'released_city_banks':RELEASED_CITY_BANKS,
 'frame_pointer_bytes':len(ptrs),'frame_pointer_format':'23-bit packed: bank10 + offset13 in 3 bytes',
 'delta_ratio_vs_raw_pct':100*packed/len(raw),'merge_gap_bytes':MERGE_GAP,
 'decoder':'delta4 nibble gap/length header + precomputed VRAM destinations; audio IRQ window every 32 spans',
 'full_records':sum(r['type']=='full' for r in frame_report),'delta_records':sum(r['type']=='delta4' for r in frame_report),
 'avg_delta_record_bytes':sum(vals)/len(vals),'median_delta_record_bytes':statistics.median(vals),'max_delta_record_bytes':max(vals),
 'avg_vram_write_bytes':sum(writes)/len(writes),'median_vram_write_bytes':statistics.median(writes),'max_vram_write_bytes':max(writes),
 'avg_runs':sum(runs)/len(runs),'max_runs':max(runs),
 'offline_reconstruction':f'{FRAMES}/{FRAMES} byte-exact',
 'scene_start_tick':START_TICK,'scene_end_tick':END_TICK,
 'music_transition':{'original_module':0,'original_order':18,'switch_tick':START_TICK,
                     'header_bank':ORDER18_HEADER_BANK,'stream_bank':ORDER18_STREAM_BANK,
                     'stream_low':ORDER18_STREAM_LOW,'tempo':125,'pcm_ready_flag':f'0x{AUDIO_READY:04X}',
                     'pcm_ram_base':'0x200600','tail_ram_start':f'0x{ORDER18_TAIL_RAM:06X}',
                     'tail_bytes':ORDER18_TAIL_BYTES,'standard_moonsound_ram_end_exclusive':'0x2A0000',
                     'policy':'mute PM, upload compact PCM tail + headers, then start order18 stream'},
 'presentation':'frame0 at 19318; retain original U2E source frames 0,2,...,1800; frames 0-199 stay at 17.5 fps, frames 200-879 use ~19.5 fps two-anchor sync cadence, then 17.5 fps again; frame880 is advanced by 204 ticks (~3.92 s)',
 'holds':[{
     'role':'filled_future_crew',
     'source':'src/components/u2e_screen1_city/assets/futurecrew_filled_msx_hold_screen5.png',
     'bank':HOLD_A_BANK,'preload_tick':HOLD_PRELOAD_TICK,'visible_tick':END_TICK,'rows':HOLD_ROWS,
     'compressed_bytes':len(_hold_a_stream),'bank_sha256':hashlib.sha256(_hold_a_bank).hexdigest(),
     'display_page':'page1 @ R#2=0x3F','palette':'hold_a_palette'},
    {
     'role':'ring_future_crew',
     'source':'src/components/u2e_screen1_city/assets/futurecrew_msx2_hold_screen5.png',
     'bank':HOLD_B_BANK,'preload_tick':END_TICK,'visible_tick':FINAL_SHOW_TICK,'rows':HOLD_ROWS,
     'compressed_bytes':len(_hold_b_stream),'bank_sha256':hashlib.sha256(_hold_b_bank).hexdigest(),
     'display_page':'page2 @ R#2=0x5F','palette':'hold_b_palette'}],
 'fade_to_white':{'start_tick':FADE_START_TICK,'final_tick':FINAL_SHOW_TICK,'step_ticks':FADE_TICK_STEP,'steps':FADE_STEPS},
 'credit01':{'role':'first_original_credit_card_vertical_poc',
             'source':'src/components/u2e_screen1_city/assets/credit01_source_screen5.png',
             'bank':CREDIT01_BANK,'preload_tick':CREDIT01_PRELOAD_TICK,'start_tick':CREDIT01_START_TICK,
             'steps':CREDIT01_STEPS,'frame_ticks':CREDIT01_FRAME_TICKS,
             'motion':'original PIC01 descends from top; original credit text rises from bottom; cubic ease-out',
             'text':['GRAPHICS - MARVEL','MUSIC - SKAVEN','CODE - WILDFIRE'],
             'compressed_bytes':len(_credit01_stream),'bank_sha256':hashlib.sha256(_credit01_bank).hexdigest()},
 'frame900_tick':END_TICK-3,'effective_fps_at_52hz':'17.5 normal / ~19.5 sync segment','source_sampling':'original U2E frames 0,2,...,1800',
 'v9958_registers_used':[],
 'palette_targets':{'1':'black','4':'dark blue (2,2,6)','5':'light blue (4,3,7)','7':'cyan (3,6,7)'},
 'data_bank_sha256':{str(b):hashlib.sha256(bank_images[b]).hexdigest() for b in DATA_BANKS},
 'locations':[{'bank':bank,'offset':ino} for bank,ino in locations],
 'frame_ptr_table_bank_offset':controller.find(bytes(ptrs)),
}
assert manifest['frame_ptr_table_bank_offset']>=0
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(OUT/'frame_report.json').write_text(json.dumps(frame_report,indent=2)+'\n')
print(json.dumps({k:manifest[k] for k in ('frames','raw_frame_bytes','data_bank_count','delta_stream_bytes_without_bank_padding','controller_used_bytes','offline_reconstruction','frame900_tick')},indent=2))
