#!/usr/bin/env python3
"""Build the late RAYS -> SCREEN2 PC-sinus -> Jellypic bridge.

v2.99J makes every mapper-changing path RAM-safe and keeps the expensive setup
work out of the visible transition:
  * SCREEN2 plasma dictionaries are preloaded into the low G2 tables during RAYS;
  * frame 0 is ZX0-decoded into the hidden low name table before the handoff;
  * visible plasma frames are decoded/uploaded by a RAM helper using a RAM buffer;
  * Jellypic is split into 14 bounded PackBits chunks and preloaded gradually
    during the plasma scene into hidden SCREEN5 page 1.
"""
from pathlib import Path
import json, struct, subprocess, sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'build'/'late_screen5_restore'
OUT.mkdir(parents=True,exist_ok=True)
ASM=ROOT/'tools/legacy/z80asm.py'
ASSETS=HERE/'assets_plasma'
B=8192
CTRL_BANK=695
PLASMA_BANK_FRAGMENTS=[(144,0,8192),(145,0,8192),(146,0,8192),(147,0,8192),(765,0,8192),(766,2330,5862),(767,0,8192),(768,0,2561)]
JEL_BANKS=(769,770,771)
PLASMA_FRAME_COUNT=164
RAYS_VISIBLE=15638
PLASMA_TIMING={'prefetch_tick':17177,'visible_tick':17192}
JEL_TIMING={'prefetch_tick':18679,'visible_tick':18694}
CITY_TIMING={'music_start_tick':19126,'visible_tick':19318}

# Late bridge state. Addresses >=81EA are private to this scene lifetime; the
# subsequent SCREEN1 city deliberately reuses some of them after the handoff.
MUSIC_TICK=0xD3FA
MAGIC=0x81D0; STAGE=0x81D1; FRAME_NUM=0x81D2; JEL_CHUNK=0x81D3; LAST_TICK=0x81D4
UP_BANK=0x81D6; UP_SRC=0x81D8; UP_VRAM=0x81DA
AUDIO_BLOCK=0x81DE; AUDIO_LAST=0x81E0; AUDIO_READY=0x81E3; AUDIO_BANK=0x81E4; AUDIO_SRC=0x81E5
JEL_PAL_PHASE=0x81E8; MUSIC_SWITCHED=0x81E9
FR_BANK=0x81EA; FR_SRC=0x81EC; DICT_CHUNK=0x81EE; DICT_LAST=0x81EF; PLASMA_SEEDED=0x81F1
RAM_PB_HELPER=0x8580; RAM_AUDIO_HELPER=0x8600; RAM_DICT_HELPER=0x8680
RAM_MUSIC_SWITCH=0x8400
# Intro RAM $8800-$A34B is dead by this scene. Reuse a small part until the
# later ending overwrites it; never use resident $D000-$D3E7 as a framebuffer.
RAM_FRAME_HELPER=0x8A00; DECODER=0x8B00; FRAMEBUF=0x9000
AUDIO_TOTAL_BLOCKS=462


def db_block(data,w=16):
    return '\n'.join('        db '+','.join(f'0x{x:02X}' for x in data[i:i+w]) for i in range(0,len(data),w))


def packbits_stream(data: bytes) -> bytes:
    out=bytearray(); i=0; n=len(data)
    while i<n:
        j=i+1
        while j<n and data[j]==data[i] and (j-i)<127: j+=1
        run=j-i
        if run>=3:
            out += bytes([0x80|(run-1),data[i]]); i=j; continue
        st=i; i+=run
        while i<n:
            j=i+1
            while j<n and data[j]==data[i] and (j-i)<127: j+=1
            run=j-i
            if run>=3 or (i-st)>=128: break
            i+=run
        out.append(i-st-1); out.extend(data[st:i])
    out.append(0xFF)
    return bytes(out)


def unpackbits_stream(data: bytes) -> bytes:
    out=bytearray(); i=0
    while True:
        h=data[i]; i+=1
        if h==0xFF: break
        if h&0x80:
            n=(h&0x7F)+1; v=data[i]; i+=1; out.extend([v]*n)
        else:
            n=h+1; out.extend(data[i:i+n]); i+=n
    return bytes(out)


# Tiny byte assembler used only to relocate the proven 126-byte ZX0 turbo
# decoder. The decoder has absolute/self-modifying references, so copying the
# old $C800 binary to another address is invalid.
class BA:
    def __init__(self,org): self.org=org; self.b=bytearray(); self.labels={}; self.absfix=[]; self.relfix=[]
    @property
    def pc(self): return self.org+len(self.b)
    def label(self,n): self.labels[n]=self.pc
    def e(self,*x): self.b+=bytes(x)
    def w(self,v): self.b+=struct.pack('<H',v&0xFFFF)
    def abs(self,op,l): self.e(op); self.absfix.append((len(self.b),l,0)); self.w(0)
    def rel(self,op,l): self.e(op); self.relfix.append((len(self.b),l)); self.e(0)
    def ed43(self,l,add=0): self.e(0xED,0x43); self.absfix.append((len(self.b),l,add)); self.w(0)
    def resolve(self):
        for p,l,add in self.absfix: struct.pack_into('<H',self.b,p,(self.labels[l]+add)&0xFFFF)
        for p,l in self.relfix:
            d=self.labels[l]-(self.org+p+1); assert -128<=d<=127; self.b[p]=d&0xFF


def build_zx0_turbo(org):
    a=BA(org); a.label('start'); a.e(0x01); a.w(0xFFFF); a.ed43('last_offset',1); a.e(0x03,0x3E,0x80); a.rel(0x18,'literals')
    a.label('new_offset'); a.e(0x0E,0xFE,0x87); a.abs(0xC2,'new_offset_skip'); a.e(0x7E,0x23,0x17); a.label('new_offset_skip'); a.abs(0xD4,'elias')
    a.e(0x0C,0xC8,0x41,0x4E,0x23,0xCB,0x18,0xCB,0x19); a.ed43('last_offset',1); a.e(0x01); a.w(1); a.abs(0xD4,'elias'); a.e(0x03)
    a.label('copy'); a.e(0xE5); a.label('last_offset'); a.e(0x21); a.w(0); a.e(0x19,0xED,0xB0,0xE1,0x87); a.rel(0x38,'new_offset')
    a.label('literals'); a.e(0x0C,0x87); a.abs(0xC2,'literals_skip'); a.e(0x7E,0x23,0x17); a.label('literals_skip'); a.abs(0xD4,'elias'); a.e(0xED,0xB0,0x87); a.rel(0x38,'new_offset')
    a.e(0x0C,0x87); a.abs(0xC2,'last_offset_skip'); a.e(0x7E,0x23,0x17); a.label('last_offset_skip'); a.abs(0xD4,'elias'); a.abs(0xC3,'copy')
    a.label('elias'); a.e(0x87,0xCB,0x11,0x87); a.rel(0x30,'elias'); a.e(0xC0,0x7E,0x23,0x17,0xD8)
    for _ in range(3): a.e(0x87,0xCB,0x11,0x87,0xD8)
    a.label('elias_loop'); a.e(0x87,0xCB,0x11,0xCB,0x10,0x87); a.rel(0x30,'elias_loop'); a.e(0xC0,0x7E,0x23,0x17); a.rel(0x30,'elias_loop'); a.e(0xC9)
    a.resolve(); out=bytes(a.b); assert len(out)==126; return out


def assemble_helper(name, text, max_len):
    src=OUT/f'{name}.asm'; dst=OUT/f'{name}.bin'; src.write_text(text)
    subprocess.run([sys.executable,str(ASM),str(src),str(dst)],check=True,cwd=ROOT)
    x=dst.read_bytes(); assert 0<len(x)<=max_len,(name,len(x)); return x


def main():
    sys.path.insert(0,str(ASSETS)); import zx0_codec
    raw=(ASSETS/'frame_stream.bin').read_bytes(); pat=(ASSETS/'tile_patterns.bin').read_bytes(); col=(ASSETS/'tile_colors.bin').read_bytes(); pal=(ASSETS/'palette.bin').read_bytes()
    frame_ids=json.loads((ASSETS/'selected_frame_ids.json').read_text()); assert len(frame_ids)==PLASMA_FRAME_COUNT
    frames=[raw[i:i+768] for i in range(0,len(raw),768)]; assert len(frames)==280
    # Keep the already-validated v2.99I optimal ZX0 packets as a canonical
    # derived asset. Re-running the C optimizer under different hosts/timeouts
    # can choose larger parses and no longer fit the certified fragments. Every
    # packet is still round-trip verified against frame_stream.bin here.
    blob=(ASSETS/'frame_packets_v299i.bin').read_bytes()
    if blob[:6]!=b'ZP164\0': raise SystemExit('bad canonical plasma packet header')
    packed=[]; q=6
    for idx in frame_ids:
        n=int.from_bytes(blob[q:q+2],'little'); q+=2
        pc=blob[q:q+n]; q+=n
        if zx0_codec.decompress(pc,768)!=frames[idx]: raise SystemExit(f'ZX0 packet verify failed for plasma frame {idx}')
        packed.append(pc)
    if q!=len(blob): raise SystemExit('trailing canonical plasma packet bytes')

    # Frame streams keep the v2.99I certified fragments, including the forest
    # exclusions in bank766 and bank768.
    outbanks={b:bytearray([0xFF])*B for b,_,_ in PLASMA_BANK_FRAGMENTS}; placements=[]
    fi=0; bank,start,cap=PLASMA_BANK_FRAGMENTS[fi]; pos=start
    for pc in packed:
        if pos+len(pc)>start+cap:
            fi+=1
            if fi>=len(PLASMA_BANK_FRAGMENTS): raise SystemExit('plasma stream exceeds certified fragments')
            bank,start,cap=PLASMA_BANK_FRAGMENTS[fi]; pos=start
        outbanks[bank][pos:pos+len(pc)]=pc; placements.append((bank,0x6000+pos,len(pc))); pos+=len(pc)
    total_packed=sum(map(len,packed))

    # Recover the canonical Jellypic raw page from the v2.99I three-segment
    # source, then repack as 14 <=2 KiB raw units. This changes only storage and
    # bounded preload timing, never image pixels.
    old_segs=[(ASSETS/f'jelly_seg_{i}.bin').read_bytes() for i in range(3)]
    jelly_raw=b''.join(unpackbits_stream(x) for x in old_segs); assert len(jelly_raw)==27136
    jelly_raw_chunks=[jelly_raw[i:i+2048] for i in range(0,len(jelly_raw),2048)]; assert len(jelly_raw_chunks)==14
    jelly_packed=[packbits_stream(x) for x in jelly_raw_chunks]

    # Reserve 2 KiB tail space in banks769/770 for one copy of the SCREEN2 tile
    # patterns/colours. The RAM dictionary helper replicates each 2 KiB source
    # three times into the hidden low G2 tables during RAYS.
    jelly_banks={b:bytearray([0xFF])*B for b in JEL_BANKS}; used={b:0 for b in JEL_BANKS}; jrecords=[]; bi=0
    for idx,pc in enumerate(jelly_packed):
        while True:
            b=JEL_BANKS[bi]; limit=B-(2048 if b in (769,770) else 0); pos=used[b]
            if pos+len(pc)<=limit: break
            bi+=1
            if bi>=len(JEL_BANKS): raise SystemExit('14-chunk Jellypic no longer fits three banks')
        jelly_banks[b][pos:pos+len(pc)]=pc; used[b]=pos+len(pc)
        jrecords.append((b,0x6000+pos,0x8000+idx*2048,len(jelly_raw_chunks[idx]),len(pc)))
    pat_off=used[769]; col_off=used[770]
    assert pat_off+len(pat)<=B and col_off+len(col)<=B
    jelly_banks[769][pat_off:pat_off+len(pat)]=pat; jelly_banks[770][col_off:col_off+len(col)]=col
    patterns_meta={'bank':769,'offset':pat_off,'addr':0x6000+pat_off,'length':len(pat)}
    colors_meta={'bank':770,'offset':col_off,'addr':0x6000+col_off,'length':len(col)}

    for b,buf in outbanks.items(): (OUT/f'bank_{b:04d}.bin').write_bytes(bytes(buf))
    for b,buf in jelly_banks.items(): (OUT/f'bank_{b:04d}.bin').write_bytes(bytes(buf))

    # Mapper-safe Jellypic decoder with variable source pointer.
    pb_helper=assemble_helper('jelly_packbits_2k_helper',f'''        org 0x{RAM_PB_HELPER:04X}\nUP_BANK equ 0x{UP_BANK:04X}\nUP_SRC equ 0x{UP_SRC:04X}\nUP_VRAM equ 0x{UP_VRAM:04X}\nentry:\n        di\n        ld hl,(UP_VRAM)\n        ld a,h\n        rlca\n        rlca\n        and 3\n        out (0x99),a\n        ld a,0x8e\n        out (0x99),a\n        ld a,l\n        out (0x99),a\n        ld a,h\n        and 0x3f\n        or 0x40\n        out (0x99),a\n        ld hl,(UP_BANK)\n        ld (0x6800),hl\n        ld hl,(UP_SRC)\n        ld c,0x98\ndecode_next:\n        ld a,(hl)\n        inc hl\n        cp 0xff\n        jr z,decode_done\n        bit 7,a\n        jr nz,decode_run\n        inc a\n        ld b,a\ndecode_literal:\n        db 0xed,0xa3\n        jp nz,decode_literal\n        jr decode_next\ndecode_run:\n        and 0x7f\n        inc a\n        ld b,a\n        ld a,(hl)\n        inc hl\n        ld e,a\ndecode_run_loop:\n        ld a,e\n        out (c),a\n        djnz decode_run_loop\n        jr decode_next\ndecode_done:\n        xor a\n        ld (0x6801),a\n        ld a,{CTRL_BANK&255}\n        ld (0x6800),a\n        ld a,{(CTRL_BANK>>8)&255}\n        ld (0x6801),a\n        xor a\n        out (0x99),a\n        ld a,0x8f\n        out (0x99),a\n        ; nested RAM helper returns with interrupts disabled\n        ret\n''',0x100)

    # Hidden low-G2 dictionary preload helper. Input A=0..47. RAYS displays the
    # corresponding high tables at R14=2, so writing R14=0 is invisible.
    dict_helper=assemble_helper('plasma_dict_preload_helper',f'''        org 0x{RAM_DICT_HELPER:04X}\nentry:\n        di\n        cp 24\n        jr nc,color_chunk\n        ld b,a\n        ld hl,{patterns_meta['bank']}\n        ld (0x6800),hl\n        ld a,b\n        and 7\n        add a,{(patterns_meta['addr']>>8)&255}\n        ld h,a\n        ld l,{patterns_meta['addr']&255}\n        ld a,b\n        ld d,a\n        jr have_chunk\ncolor_chunk:\n        sub 24\n        ld b,a\n        ld hl,{colors_meta['bank']}\n        ld (0x6800),hl\n        ld a,b\n        and 7\n        add a,{(colors_meta['addr']>>8)&255}\n        ld h,a\n        ld l,{colors_meta['addr']&255}\n        ld a,b\n        add a,0x20\n        ld d,a\nhave_chunk:\n        xor a\n        out (0x99),a\n        ld a,0x8e\n        out (0x99),a\n        xor a\n        out (0x99),a\n        ld a,d\n        or 0x40\n        out (0x99),a\n        ld c,0x98\n        ld b,0\n        db 0xed,0xb3\n        xor a\n        ld (0x6801),a\n        ld a,{CTRL_BANK&255}\n        ld (0x6800),a\n        ld a,{(CTRL_BANK>>8)&255}\n        ld (0x6801),a\n        ld a,2\n        out (0x99),a\n        ld a,0x8e\n        out (0x99),a\n        ; nested RAM helper returns with interrupts disabled\n        ret\n''',0x100)

    decoder=build_zx0_turbo(DECODER)
    # RAM frame helper: map/decode with interrupts disabled, restore controller,
    # upload exactly 768 name bytes to hidden/visible low SCREEN2 table $1800,
    # restore R14=2 so RAYS remains safe when this is used for hidden frame0.
    frame_helper=assemble_helper('plasma_frame_helper',f'''        org 0x{RAM_FRAME_HELPER:04X}\nFR_BANK equ 0x{FR_BANK:04X}\nFR_SRC equ 0x{FR_SRC:04X}\nentry:\n        di\n        ld hl,(FR_BANK)\n        ld (0x6800),hl\n        ld hl,(FR_SRC)\n        ld de,0x{FRAMEBUF:04X}\n        call 0x{DECODER:04X}\n        xor a\n        ld (0x6801),a\n        ld a,{CTRL_BANK&255}\n        ld (0x6800),a\n        ld a,{(CTRL_BANK>>8)&255}\n        ld (0x6801),a\n        xor a\n        out (0x99),a\n        ld a,0x8e\n        out (0x99),a\n        xor a\n        out (0x99),a\n        ld a,0x58\n        out (0x99),a\n        ld hl,0x{FRAMEBUF:04X}\n        ld c,0x98\n        ld b,0\n        db 0xed,0xb3\n        ld b,0\n        db 0xed,0xb3\n        ld b,0\n        db 0xed,0xb3\n        ld a,2\n        out (0x99),a\n        ld a,0x8e\n        out (0x99),a\n        ; nested RAM helper returns with interrupts disabled\n        ret\n''',0x100)

    aud=(ASSETS/'audio_upload_helper.bin').read_bytes(); mus=(ASSETS/'music_switch.bin').read_bytes()
    jelly_fade=(ASSETS/'jelly_fade_palettes.bin').read_bytes(); jelly_r23=(ASSETS/'jelly_r23_table.bin').read_bytes()
    frame_index=bytearray()
    for bank,addr,_plen in placements: frame_index += int(bank).to_bytes(2,'little')+int(addr).to_bytes(2,'little')
    jel_records=bytearray()
    for bank,src,vram,_rawlen,_plen in jrecords: jel_records += int(bank).to_bytes(2,'little')+int(src).to_bytes(2,'little')+int(vram).to_bytes(2,'little')

    controller_asm=f'''        org 0x6000\nMUSIC_TICK equ 0x{MUSIC_TICK:04X}\nMAGIC equ 0x{MAGIC:04X}\nSTAGE equ 0x{STAGE:04X}\nFRAME_NUM equ 0x{FRAME_NUM:04X}\nJEL_CHUNK equ 0x{JEL_CHUNK:04X}\nLAST_TICK equ 0x{LAST_TICK:04X}\nUP_BANK equ 0x{UP_BANK:04X}\nUP_SRC equ 0x{UP_SRC:04X}\nUP_VRAM equ 0x{UP_VRAM:04X}\nAUDIO_BLOCK equ 0x{AUDIO_BLOCK:04X}\nAUDIO_LAST equ 0x{AUDIO_LAST:04X}\nAUDIO_READY equ 0x{AUDIO_READY:04X}\nAUDIO_BANK equ 0x{AUDIO_BANK:04X}\nAUDIO_SRC equ 0x{AUDIO_SRC:04X}\nJEL_PAL_PHASE equ 0x{JEL_PAL_PHASE:04X}\nMUSIC_SWITCHED equ 0x{MUSIC_SWITCHED:04X}\nFR_BANK equ 0x{FR_BANK:04X}\nFR_SRC equ 0x{FR_SRC:04X}\nDICT_CHUNK equ 0x{DICT_CHUNK:04X}\nDICT_LAST equ 0x{DICT_LAST:04X}\nPLASMA_SEEDED equ 0x{PLASMA_SEEDED:04X}\nRAM_PB_HELPER equ 0x{RAM_PB_HELPER:04X}\nRAM_AUDIO_HELPER equ 0x{RAM_AUDIO_HELPER:04X}\nRAM_DICT_HELPER equ 0x{RAM_DICT_HELPER:04X}\nRAM_MUSIC_SWITCH equ 0x{RAM_MUSIC_SWITCH:04X}\nRAM_FRAME_HELPER equ 0x{RAM_FRAME_HELPER:04X}\nDECODER equ 0x{DECODER:04X}\n\nentry:\n        ld a,(MAGIC)\n        cp 0x54\n        call nz,install\n        ld hl,(MUSIC_TICK)\n        ld de,{PLASMA_TIMING['prefetch_tick']}\n        or a\n        sbc hl,de\n        jp c,rays_audio_bridge\n        ld hl,(MUSIC_TICK)\n        ld de,{PLASMA_TIMING['visible_tick']}\n        or a\n        sbc hl,de\n        jp c,prefetch_sinus\n        ld hl,(MUSIC_TICK)\n        ld de,{JEL_TIMING['prefetch_tick']}\n        or a\n        sbc hl,de\n        jp c,show_sinus\n        ld hl,(MUSIC_TICK)\n        ld de,{JEL_TIMING['visible_tick']}\n        or a\n        sbc hl,de\n        jp c,prefetch_jelly\n        jp show_jelly\n\ninstall:\n        di\n        ld hl,pb_helper_blob\n        ld de,RAM_PB_HELPER\n        ld bc,{len(pb_helper)}\n        ldir\n        ld hl,audio_helper_blob\n        ld de,RAM_AUDIO_HELPER\n        ld bc,{len(aud)}\n        ldir\n        ld hl,dict_helper_blob\n        ld de,RAM_DICT_HELPER\n        ld bc,{len(dict_helper)}\n        ldir\n        ld hl,frame_helper_blob\n        ld de,RAM_FRAME_HELPER\n        ld bc,{len(frame_helper)}\n        ldir\n        ld hl,decoder_blob\n        ld de,DECODER\n        ld bc,{len(decoder)}\n        ldir\n        ld hl,music_switch_blob\n        ld de,RAM_MUSIC_SWITCH\n        ld bc,{len(mus)}\n        ldir\n        xor a\n        ld (FRAME_NUM),a\n        ld (JEL_CHUNK),a\n        ld (AUDIO_READY),a\n        ld (MUSIC_SWITCHED),a\n        ld (JEL_PAL_PHASE),a\n        ld (STAGE),a\n        ld (DICT_CHUNK),a\n        ld (PLASMA_SEEDED),a\n        ld hl,0\n        ld (AUDIO_BLOCK),hl\n        ld hl,{RAYS_VISIBLE-1}\n        ld (AUDIO_LAST),hl\n        ld hl,0xffff\n        ld (LAST_TICK),hl\n        ld (DICT_LAST),hl\n        ld a,0x54\n        ld (MAGIC),a\n        xor a\n        ld c,15\n        call wrreg\n        ei\n        ret\n\nrays_audio_bridge:\n        call audio_preload_catchup\n        call preload_dictionary_tick\n        call preload_frame0_once\n        ld hl,rays_trampoline\n        ld de,0xca50\n        ld bc,10\n        ldir\n        jp 0xca50\n\nprefetch_sinus:\n        call audio_preload_catchup\n        call preload_dictionary_tick\n        call preload_frame0_once\n        ret\n\nshow_sinus:\n        ld a,(STAGE)\n        or a\n        jr nz,plasma_live\n        call init_plasma\n        ld a,1\n        ld (STAGE),a\nplasma_live:\n        call audio_preload_catchup\n        call jelly_preload_progress\n        jr c,plasma_frame_done\n        call animate_plasma_tick\nplasma_frame_done:\n        ret\n\nprefetch_jelly:\n        call audio_preload_catchup\n        call animate_plasma_tick\n        ret\n\nshow_jelly:\n        call maybe_start_city_music\n        call audio_preload_catchup\n        ld a,(JEL_CHUNK)\n        cp 14\n        jr nc,jelly_ready\n        ; Safety catch-up only. Normally all 14 chunks finished >10 s earlier.\n        call upload_jelly_chunk\n        ret\njelly_ready:\n        ld a,(STAGE)\n        cp 2\n        jr nc,jelly_live\n        call screen5_jelly\n        ld a,2\n        ld (STAGE),a\njelly_live:\n        call animate_jelly_tick\n        ret\n\npreload_dictionary_tick:\n        ld a,(DICT_CHUNK)\n        cp 48\n        ret nc\n        ld hl,(MUSIC_TICK)\n        ex de,hl\n        ld hl,(DICT_LAST)\n        or a\n        sbc hl,de\n        ret z\n        ex de,hl\n        ld (DICT_LAST),hl\n        ld a,(DICT_CHUNK)\n        call RAM_DICT_HELPER\n        ld a,(DICT_CHUNK)\n        inc a\n        ld (DICT_CHUNK),a\n        ret\n\npreload_frame0_once:\n        ld a,(PLASMA_SEEDED)\n        or a\n        ret nz\n        ld a,(DICT_CHUNK)\n        cp 48\n        ret c\n        ld hl,frame_index\n        call load_frame_record\n        call RAM_FRAME_HELPER\n        ld a,1\n        ld (FRAME_NUM),a\n        ld (PLASMA_SEEDED),a\n        ret\n\nload_frame_record:\n        ld e,(hl)\n        inc hl\n        ld d,(hl)\n        inc hl\n        ex de,hl\n        ld (FR_BANK),hl\n        ex de,hl\n        ld e,(hl)\n        inc hl\n        ld d,(hl)\n        ex de,hl\n        ld (FR_SRC),hl\n        ret\n\ninit_plasma:\n        ; All 12 KiB dictionaries and frame0 are already hidden in low G2 VRAM.\n        ; Only switch register bases and palette here; no CHGMOD/BIOS or bulk copy.\n        di\n        ld a,0x02\n        ld c,0\n        call wrreg\n        ld a,0x23\n        ld c,1\n        call wrreg\n        ld a,0x06\n        ld c,2\n        call wrreg\n        ld a,0xff\n        ld c,3\n        call wrreg\n        ld a,0x03\n        ld c,4\n        call wrreg\n        xor a\n        ld c,10\n        call wrreg\n        ld a,0x2a\n        ld c,8\n        call wrreg\n        xor a\n        ld c,9\n        call wrreg\n        xor a\n        ld c,7\n        call wrreg\n        xor a\n        ld c,18\n        call wrreg\n        xor a\n        ld c,23\n        call wrreg\n        xor a\n        ld c,14\n        call wrreg\n        xor a\n        ld c,16\n        call wrreg\n        ld hl,plasma_palette\n        ld b,32\n        ld c,0x9a\n        db 0xed,0xb3\n        ld a,0x63\n        ld c,1\n        call wrreg\n        ld hl,(MUSIC_TICK)\n        ld (LAST_TICK),hl\n        ei\n        ret\n\nanimate_plasma_tick:\n        ld hl,(MUSIC_TICK)\n        ex de,hl\n        ld hl,(LAST_TICK)\n        or a\n        sbc hl,de\n        ret z\n        ex de,hl\n        ld (LAST_TICK),hl\n        ld a,(FRAME_NUM)\n        ld l,a\n        ld h,0\n        add hl,hl\n        add hl,hl\n        ld de,frame_index\n        add hl,de\n        call load_frame_record\n        call RAM_FRAME_HELPER\n        ld a,(FRAME_NUM)\n        inc a\n        cp {PLASMA_FRAME_COUNT}\n        jr c,store_frame_num\n        xor a\nstore_frame_num:\n        ld (FRAME_NUM),a\n        ret\n\njelly_preload_progress:\n        ld a,(JEL_CHUNK)\n        cp 14\n        jr nc,jpp_none\n        ; desired=floor((tick-plasma_visible)/64). One chunk is loaded only when\n        ; desired exceeds completed count; that frame is deliberately held.\n        ld hl,(MUSIC_TICK)\n        ld de,{PLASMA_TIMING['visible_tick']}\n        or a\n        sbc hl,de\n        ld b,6\njpp_shift:\n        srl h\n        rr l\n        djnz jpp_shift\n        ld a,l\n        ld e,a\n        ld a,(JEL_CHUNK)\n        cp e\n        jr nc,jpp_none\n        call upload_jelly_chunk\n        scf\n        ret\njpp_none:\n        or a\n        ret\n\nupload_jelly_chunk:\n        ld a,(JEL_CHUNK)\n        cp 14\n        ret nc\n        ld l,a\n        ld h,0\n        add hl,hl\n        push hl\n        add hl,hl\n        pop de\n        add hl,de\n        ld de,jel_records\n        add hl,de\n        ld e,(hl)\n        inc hl\n        ld d,(hl)\n        inc hl\n        ex de,hl\n        ld (UP_BANK),hl\n        ex de,hl\n        ld e,(hl)\n        inc hl\n        ld d,(hl)\n        inc hl\n        ex de,hl\n        ld (UP_SRC),hl\n        ex de,hl\n        ld e,(hl)\n        inc hl\n        ld d,(hl)\n        ex de,hl\n        ld (UP_VRAM),hl\n        call RAM_PB_HELPER\n        ld a,(JEL_CHUNK)\n        inc a\n        ld (JEL_CHUNK),a\n        ret\n\nmaybe_start_city_music:\n        ld a,(MUSIC_SWITCHED)\n        or a\n        ret nz\n        ld hl,(MUSIC_TICK)\n        ld de,{CITY_TIMING['music_start_tick']}\n        or a\n        sbc hl,de\n        ret c\n        ld a,(AUDIO_READY)\n        or a\n        ret z\n        call RAM_MUSIC_SWITCH\n        di\n        xor a\n        ld c,15\n        call wrreg\n        ei\n        ret\n\naudio_preload_catchup:\n        ld a,(AUDIO_READY)\n        or a\n        ret nz\naudio_catch_loop:\n        ld hl,(MUSIC_TICK)\n        ex de,hl\n        ld hl,(AUDIO_LAST)\n        or a\n        sbc hl,de\n        ret z\n        ld hl,(AUDIO_LAST)\n        inc hl\n        ld (AUDIO_LAST),hl\n        call audio_upload_one\n        ld a,(AUDIO_READY)\n        or a\n        ret nz\n        jp audio_catch_loop\naudio_upload_one:\n        ld hl,(AUDIO_BLOCK)\n        ld de,{AUDIO_TOTAL_BLOCKS}\n        or a\n        sbc hl,de\n        jr c,audio_have_block\n        ld a,1\n        ld (AUDIO_READY),a\n        ret\naudio_have_block:\n        ld hl,(AUDIO_BLOCK)\n        ld a,l\n        and 31\n        add a,0x60\n        ld (AUDIO_SRC+1),a\n        xor a\n        ld (AUDIO_SRC),a\n        ld hl,(AUDIO_BLOCK)\n        ld b,5\naudio_bank_shift:\n        srl h\n        rr l\n        djnz audio_bank_shift\n        ld de,audio_bank_table\n        add hl,de\n        ld a,(hl)\n        ld (AUDIO_BANK),a\n        call RAM_AUDIO_HELPER\n        ld hl,(AUDIO_BLOCK)\n        inc hl\n        ld (AUDIO_BLOCK),hl\n        ld de,{AUDIO_TOTAL_BLOCKS}\n        or a\n        sbc hl,de\n        ret nz\n        ld a,1\n        ld (AUDIO_READY),a\n        ret\n\nanimate_jelly_tick:\n        ld hl,(MUSIC_TICK)\n        ld de,{JEL_TIMING['visible_tick']}\n        or a\n        sbc hl,de\n        ld a,h\n        or a\n        jr nz,jelly_anim_31\n        ld a,l\n        cp 32\n        jr c,jelly_anim_have\njelly_anim_31:\n        ld a,31\njelly_anim_have:\n        push af\n        ld l,a\n        ld h,0\n        ld de,jelly_r23_table\n        add hl,de\n        ld a,(hl)\n        ld c,23\n        call wrreg\n        pop af\n        srl a\n        cp 8\n        jr c,jelly_palette_target\n        ld a,7\njelly_palette_target:\n        ld e,a\n        ld a,(JEL_PAL_PHASE)\n        cp e\n        ret z\n        ld a,e\n        ld (JEL_PAL_PHASE),a\n        ld l,a\n        ld h,0\n        add hl,hl\n        add hl,hl\n        add hl,hl\n        add hl,hl\n        add hl,hl\n        ld de,jelly_fade_palettes\n        add hl,de\n        di\n        xor a\n        ld c,16\n        call wrreg\n        ld b,32\n        ld c,0x9a\n        db 0xed,0xb3\n        ei\n        ret\n\nwait_ce:\nwait_ce_loop:\n        di\n        ld a,2\n        out (0x99),a\n        ld a,0x8f\n        out (0x99),a\n        in a,(0x99)\n        and 1\n        jr z,wait_ce_done\n        ei\n        nop\n        di\n        jr wait_ce_loop\nwait_ce_done:\n        xor a\n        out (0x99),a\n        ld a,0x8f\n        out (0x99),a\n        ret\n\nclear_jelly_wrap_rows:\n        call wait_ce\n        di\n        ld a,32\n        out (0x99),a\n        ld a,0x91\n        out (0x99),a\n        xor a\n        out (0x9b),a\n        out (0x9b),a\n        out (0x9b),a\n        out (0x9b),a\n        out (0x9b),a\n        out (0x9b),a\n        ld a,212\n        out (0x9b),a\n        ld a,1\n        out (0x9b),a\n        out (0x9b),a\n        ld a,1\n        out (0x9b),a\n        ld a,44\n        out (0x9b),a\n        xor a\n        out (0x9b),a\n        out (0x9b),a\n        out (0x9b),a\n        ld a,0xc0\n        out (0x9b),a\n        call wait_ce\n        ret\n\nwrreg:\n        out (0x99),a\n        ld a,c\n        or 0x80\n        out (0x99),a\n        ret\n\nscreen5_common:\n        di\n        ld a,0x23\n        ld c,1\n        call wrreg\n        xor a\n        ld c,15\n        call wrreg\n        ld a,0x06\n        ld c,0\n        call wrreg\n        ld a,0x2a\n        ld c,8\n        call wrreg\n        xor a\n        ld c,9\n        call wrreg\n        xor a\n        ld c,14\n        call wrreg\n        xor a\n        ld c,18\n        call wrreg\n        xor a\n        ld c,23\n        call wrreg\n        xor a\n        ld c,7\n        call wrreg\n        ret\n\nscreen5_jelly:\n        call screen5_common\n        ld a,0x3f\n        ld c,2\n        call wrreg\n        call clear_jelly_wrap_rows\n        ld a,0xe2\n        ld c,23\n        call wrreg\n        xor a\n        ld c,16\n        call wrreg\n        ld hl,jelly_fade_palettes\n        ld b,32\n        ld c,0x9a\n        db 0xed,0xb3\n        xor a\n        ld (JEL_PAL_PHASE),a\n        ld a,0x63\n        ld c,1\n        call wrreg\n        ei\n        ret\n\nrays_trampoline:\n        db 0xf3,0x21,61,0,0x22,0x00,0x68,0xc3,0x00,0x78\n\npb_helper_blob:\n{db_block(pb_helper)}\naudio_helper_blob:\n{db_block(aud)}\ndict_helper_blob:\n{db_block(dict_helper)}\nframe_helper_blob:\n{db_block(frame_helper)}\ndecoder_blob:\n{db_block(decoder)}\nmusic_switch_blob:\n{db_block(mus)}\nplasma_palette:\n{db_block(pal)}\nframe_index:\n{db_block(frame_index)}\njel_records:\n{db_block(jel_records)}\njelly_fade_palettes:\n{db_block(jelly_fade)}\njelly_r23_table:\n{db_block(jelly_r23)}\naudio_bank_table:\n        db {','.join(str(394+i) for i in range(17))}\n        ds 0x8000-$,0xff\n'''

    controller_src=OUT/'controller.asm'; controller_src.write_text(controller_asm)
    controller_bin=OUT/f'bank_{CTRL_BANK:04d}.bin'; controller_map=OUT/'controller.map'; controller_lst=OUT/'controller.lst'
    subprocess.run([sys.executable,str(ASM),str(controller_src),str(controller_bin),str(controller_map),str(controller_lst)],check=True,cwd=ROOT)
    cb=controller_bin.read_bytes(); last=max(i for i,v in enumerate(cb) if v!=0xFF)
    if last>=0x15DC: raise SystemExit(('bank695 controller collides with forest overlay',last))

    manifest={'component':'late_screen5_restore','controller_bank':CTRL_BANK,'sinus_data_banks':[b for b,_,_ in PLASMA_BANK_FRAGMENTS],'jelly_data_banks':list(JEL_BANKS)}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report={
      'component':'late_screen5_restore','version':'v2.99J mapper-safe plasma bridge',
      'plasma_screen2':{'selected_frames':len(frame_ids),'source_frames_total':len(frames),'compressed_total_bytes':total_packed,'static_source_bytes':len(pat)+len(col)+len(pal),'frame_index_bytes':len(frame_index),'decoder_bytes':len(decoder),'ram_frame_helper_bytes':len(frame_helper),'ram_dict_helper_bytes':len(dict_helper),'frame_buffer':hex(FRAMEBUF),'decoder_ram':hex(DECODER),'bank_fragments':[{'bank':b,'offset':off,'capacity':cap} for b,off,cap in PLASMA_BANK_FRAGMENTS],'patterns_source':patterns_meta,'colors_source':colors_meta,'preload':'48x256-byte dictionary copies + hidden frame0 during RAYS; instant low-G2 register handoff'},
      'jelly_packbits':{'banks':list(JEL_BANKS),'chunks':14,'raw_chunk_bytes':[len(x) for x in jelly_raw_chunks],'packed_chunk_bytes':[len(x) for x in jelly_packed],'packed_total_bytes':sum(map(len,jelly_packed)),'record_bytes':len(jel_records),'ram_helper_bytes':len(pb_helper),'preload':'one 2KiB-or-smaller raw chunk every 64 plasma ticks; visible plasma frame held on those 14 ticks','vram_page':'SCREEN5 page1 / physical 08000h+'},
      'audio':{'preload_blocks':AUDIO_TOTAL_BLOCKS,'audio_last_initial':RAYS_VISIBLE-1,'note':'fixed v2.99I regression that initialized AUDIO_LAST in the future'},
      'controller':{'bank':CTRL_BANK,'meaningful_bytes':last+1,'forest_overlay_starts':0x15DC},
      'timing':{'rays_visible':RAYS_VISIBLE,'plasma':PLASMA_TIMING,'jelly':JEL_TIMING,'city':CITY_TIMING}
    }
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
