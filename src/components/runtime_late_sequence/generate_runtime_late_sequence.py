#!/usr/bin/env python3
from pathlib import Path
import hashlib, json, subprocess, sys

ROOT=Path(__file__).resolve().parents[3]
TOOLS=ROOT/'tools/legacy'
CTRL=ROOT/'src/lineage/runtime_late_sequence_inputs/controllers'
BUILD=ROOT/'build/runtime_late_sequence'
BUILD.mkdir(parents=True,exist_ok=True)
def assemble(src, out):
    cp=subprocess.run([sys.executable,str(TOOLS/'z80asm.py'),str(src),str(out)],capture_output=True,text=True)
    if cp.returncode: raise RuntimeError(cp.stdout+'\n'+cp.stderr)
    return out.read_bytes()
BALL_PHASE_FIX=assemble(CTRL/'ball_phase_fix.asm',BUILD/'ball_phase_fix.bin')
TIMING_RECORDS=assemble(CTRL/'timing_patch_records.asm',BUILD/'timing_patch_records.bin')
LENS_PRELOAD_HELPER=assemble(CTRL/'lens_preload_helper.asm',BUILD/'lens_preload_helper.bin')
# v2.99J colour-wave preload records are generated from the canonical SCREEN8
# conversion. Build the data component on demand when this generator is invoked
# standalone; the main builder also tracks it as an explicit dependency.
S8DIR=ROOT/'src/components/screen8_colorwave'
S8REC=ROOT/'build/screen8_colorwave/chunk_records.bin'
if not S8REC.exists():
    subprocess.run([sys.executable,str(S8DIR/'generate.py')],check=True,cwd=ROOT)
SCREEN8_CHUNK_RECORDS=S8REC.read_bytes()
assert len(SCREEN8_CHUNK_RECORDS)==128*4

TAIL=ROOT/'src/lineage/runtime_late_sequence_inputs/input/phasei252_source_timing_deviltail'
LENS=ROOT/'src/lineage/runtime_late_sequence_inputs/input/phasel252_lens_g2'
LENS_BOUNCE=ROOT/'src/components/lens_bounce_palette_screen2'
B=0x2000
# Clean-source generator: no historical ROM is opened or required.

# Runtime state.
MODE=0xC005; DRAWP=0xC003; TIMER=0xC038
S_TICK=0xD3FA; S_PAM_READY=0xD3FF; D_HELP_RAM=0xC8F2
D_LAST=0xCA60; D_DES=0xCA62; D_RUNS=0xCA6B; D_FLAGS=0xCA6C
D_SRC_HI=0xCAF4; D_SRC_LO=0xCAF5; D_SRC_PTR=0xCAF6
G2_PRE_STATE=0xCA79; P_STATE=0xCA7A; P_PRE=0xCA7B; F_STATE=0xCA7C
TRANS_STATE=0xCA7D; PL_PRE=0xCA7E; P_TLAST=0xCA7F; PL_PRE_HI=0xCA81
PL_HELP_RAM=0xCA00
S8_HELP_RAM=0xA700  # v2.99J bounded SCREEN8 PackBits helper; after dead intro private RAM and clear of CA60..CA81 live state

# MUSIC1 cue clock, 52 Hz.
PANIC_START=6032
BALL_ENTRY=7852        # 154.300 s: return to the inherited v2.45-line bouncing face/lens
BALL_FREEZE=8698       # 171.185 s: ball has cleared; stage G2 above SCREEN5 VRAM without touching visible pages
DEVIL_START=8716       # 171.492 s: start accepted G2 devil/head tail at source frame 432
PLASMA_START=10288      # 201.146 s: inherited v2.45-line colour effect
CUBE_PRE=12228         # 238.462 s: black/G2 handoff and current cube preloader
MINV_PRE=13716; RAYS_PRE=15638; SIN_PRE=17177; JP_START=18694; CITY_PRE=19303

# Donor/current banks.
TRANS_BANK=42          # replaces obsolete current-G2-plasma pattern bank
DEV_CTRL_BANK=43       # replaces obsolete current-G2-plasma controller/colour bank
LENS_PATTERN_BANK=40; LENS_COLOR_BANK=41
TAIL_FIRST=953; TAIL_BANKS=55; TAIL_LAST=TAIL_FIRST+TAIL_BANKS-1
LEGACY_PLASMA_BANKS=list(range(140,148))
LEGACY_PLASMA_RENDER_BANK=220
DEV_PAL_ADDR=0x7F00; PLHELP_ADDR=0x7E00
CTRL_ADDR=0x6000; EXIT_ADDR=0x7000
DEV_FRAMES=782

# Exact tail sliced from the already-accepted current G2 face/devil sequence.
tail_delta=(TAIL/'delta_banks.bin').read_bytes(); trep=json.loads((TAIL/'report.json').read_text())
lpal=(LENS_BOUNCE/'screen2_palette.bin').read_bytes()
assert trep['source_start_frame']==432 and trep['frames']==DEV_FRAMES and trep['record_banks']==TAIL_BANKS
assert len(tail_delta)==TAIL_BANKS*B and len(lpal)==32

class A:
    def __init__(self,o): self.org=o; self.d=bytearray(); self.lab={}; self.fix=[]
    @property
    def pc(self): return self.org+len(self.d)
    def label(self,n): self.lab[n]=self.pc
    def e(self,*x): self.d+=bytes(int(v)&255 for v in x)
    def absfix(self,n): self.e(0,0); self.fix.append(('a',len(self.d)-2,n))
    def call(self,t): self.e(0xCD); self.absfix(t)
    def jr(self,t,c=None): self.e({None:0x18,'z':0x28,'nz':0x20,'c':0x38,'nc':0x30}[c],0); self.fix.append(('r',len(self.d)-1,t))
    def jp(self,t,c=None): self.e({None:0xC3,'z':0xCA,'nz':0xC2,'c':0xDA,'nc':0xD2}[c]); self.absfix(t)
    def ldma(self,n): self.e(0x32); self.absfix(n)
    def ldam(self,n): self.e(0x3A); self.absfix(n)
    def ldhm(self,n): self.e(0x2A); self.absfix(n)
    def ldmh(self,n): self.e(0x22); self.absfix(n)
    def done(self):
        for typ,p,t in self.fix:
            ad=self.lab[t] if isinstance(t,str) else t
            if typ=='a': self.d[p]=ad&255; self.d[p+1]=(ad>>8)&255
            else:
                z=ad-(self.org+p+1)
                if not -128<=z<=127: raise RuntimeError(('JR',hex(self.org+p),t,z))
                self.d[p]=z&255
        return bytes(self.d)

def setreg(E,v,r): E(0x3E,v&255,0xD3,0x99,0x3E,0x80|(r&0x3f),0xD3,0x99)

def phys(cpu):
    assert 0x4000<=cpu<0x6000
    return cpu-0x4000

# ---------------------------------------------------------------------------
# Tail G2 delta helper: same proven N-vs-N-2 path as v2.52A, but the stream now
# starts at original frame 432.  Present hook remains exactly D_HELP_RAM+3.
# ---------------------------------------------------------------------------
lh=A(D_HELP_RAM); E=lh.e
lh.jp('draw')
lh.label('present'); E(0xF3); lh.ldam(DRAWP); E(0xB7,0x3E,0x56); lh.jr('lpset','z'); E(0x3E,0x57)
lh.label('lpset'); E(0xD3,0x99,0x3E,0x82,0xD3,0x99,0xC9)
lh.label('setabs2'); E(0x3E,5,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
lh.label('map'); lh.ldam(D_SRC_HI); lh.ldma(0x6801); lh.ldam(D_SRC_LO); lh.ldma(0x6800); E(0xC9)
lh.label('restore'); E(0xAF); lh.ldma(0x6801); E(0x3E,DEV_CTRL_BANK); lh.ldma(0x6800); E(0xC9)
lh.label('apply'); E(0xF3); lh.call('map'); E(0x7E,0x23); lh.ldma(D_FLAGS); E(0xE6,1); lh.jp('raw','nz')
E(0x7E,0x23); lh.ldma(D_RUNS); E(0xB7); lh.jp('finish','z')
lh.label('span'); E(0x5E,0x23,0x56,0x23,0x7A,0xCB,0x3F,0xCB,0x3F,0x3C,0x47,0x7A,0xE6,3,0x4F)
E(0xE5); lh.ldam(DRAWP); E(0xB7,0x3E,0x18); lh.jr('spanbase','z'); E(0x3E,0x1C)
lh.label('spanbase'); E(0x81,0x67,0x6B); lh.call('setabs2'); E(0xE1,0x0E,0x98,0xED,0xB3); lh.ldam(D_RUNS); E(0x3D); lh.ldma(D_RUNS); lh.jr('span','nz'); lh.jp('finish')
lh.label('raw'); E(0xE5); lh.ldam(DRAWP); E(0xB7,0x21,0x00,0x18); lh.jr('rawbase','z'); E(0x21,0x00,0x1C)
lh.label('rawbase'); lh.call('setabs2'); E(0xE1,0x0E,0x98)
for _ in range(3): E(0x06,0,0xED,0xB3)
lh.label('finish'); lh.call('restore'); E(0xC9)
lh.label('draw'); lh.ldhm(D_SRC_PTR); lh.call('apply'); lh.ldmh(D_SRC_PTR); lh.ldam(D_FLAGS); E(0xE6,0x80); lh.jr('drawdone','z')
lh.ldam(P_PRE); E(0x3C); lh.ldma(P_PRE); E(0xC6,TAIL_FIRST&255); lh.ldma(D_SRC_LO); E(0x3E,(TAIL_FIRST>>8)&255); lh.ldma(D_SRC_HI); E(0x21,0,0x60); lh.ldmh(D_SRC_PTR)
lh.label('drawdone'); E(0xC9)
lhelper=bytearray(lh.done())
assert D_HELP_RAM+len(lhelper)<0xCA00, (len(lhelper),hex(D_HELP_RAM+len(lhelper)))
APPLY_ADDR=lh.lab['apply']

# ---------------------------------------------------------------------------
# v2.99J RAM PackBits->VDP helper. Each call expands exactly one independent
# 512-byte SCREEN8 physical chunk.  This bounds the DI window to a few ms rather
# than decoding a full 16 KiB physical page in one MUSIC1 tick.
# Inputs: A=chunk index 0..127, HL=16-bit mapper bank, DE=source CPU address.
# Destination is derived from the chunk index: pages 2,3,6,7, 32 chunks/page.
# ---------------------------------------------------------------------------
plhelper_asm=f'''\
        org 0x{S8_HELP_RAM:04X}
entry:
        ; v2.99K: DI must be the very first instruction.  With IRQs enabled in
        ; the prologue, MUSIC1 can re-enter the bank43 dispatcher while this
        ; helper is only half stacked, recursively entering $6000/$A700 and
        ; eventually destroying the return stack exactly at DEVIL_START.
        di
        push af
        push hl
        push de
        ld b,a
        and 0x1f
        add a,a
        ld d,a
        ld e,0
        ld a,b
        srl a
        srl a
        srl a
        srl a
        srl a
        cp 2
        jr nc,page_high
        add a,2
        jr page_ready
page_high:
        add a,4
page_ready:
        out (0x99),a
        ld a,0x8e
        out (0x99),a
        ld a,e
        out (0x99),a
        ld a,d
        and 0x3f
        or 0x40
        out (0x99),a
        pop de
        pop hl
        ld (0x6800),hl
        ex de,hl
        ld c,0x98
decode_next:
        ld a,(hl)
        inc hl
        cp 0xff
        jr z,decode_done
        bit 7,a
        jr nz,decode_run
        inc a
        ld b,a
decode_literal:
        db 0xed,0xa3
        jp nz,decode_literal
        jr decode_next
decode_run:
        and 0x7f
        inc a
        ld b,a
        ld a,(hl)
        inc hl
        ld e,a
decode_run_loop:
        ld a,e
        out (c),a
        djnz decode_run_loop
        jr decode_next
decode_done:
        xor a
        ld (0x6801),a
        ld a,43
        ld (0x6800),a
        ld a,5
        out (0x99),a
        ld a,0x8e
        out (0x99),a
        pop af
        ; Return with IRQs still disabled.  The caller restores its own pushed
        ; BC/DE/HL first and only then executes EI, preventing an interrupt from
        ; re-entering the dispatcher between RET and the caller's POPs.
        ret
'''
_plh_src=BUILD/'screen8_packbits_512_vdp.asm'; _plh_src.write_text(plhelper_asm)
_plh_bin=BUILD/'screen8_packbits_512_vdp.bin'
subprocess.run([sys.executable,str(TOOLS/'z80asm.py'),str(_plh_src),str(_plh_bin)],check=True,cwd=ROOT)
plhelper=_plh_bin.read_bytes()
assert len(plhelper)<=0xA0,len(plhelper)

# RAM seed handoff: draw tail frame0 with the RAM helper, leave bank43 mapped,
# then immediately enter its controller on the same MUSIC1 tick.
sd=A(PL_HELP_RAM); E=sd.e
E(0xF3,0xAF); sd.ldma(DRAWP); sd.ldma(P_PRE); sd.ldma(S_PAM_READY); E(0x3E,TAIL_FIRST&255); sd.ldma(D_SRC_LO); E(0x3E,(TAIL_FIRST>>8)&255); sd.ldma(D_SRC_HI); E(0x21,0,0x60,0xCD,APPLY_ADDR&255,APPLY_ADDR>>8); sd.ldmh(D_SRC_PTR)
E(0x21,0,0); sd.ldmh(D_LAST); sd.ldmh(D_DES); E(0x3E,1); sd.ldma(DRAWP); E(0x3E,2); sd.ldma(TRANS_STATE); E(0xAF); sd.ldma(PL_PRE); sd.ldma(PL_PRE_HI); sd.ldma(S_PAM_READY); sd.ldma(MODE); E(0x21,0xFF,0xFF); sd.ldmh(P_TLAST); E(0xC3,0x00,0x60)
seedblob=sd.done(); assert len(seedblob)<0x50,(len(seedblob),hex(PL_HELP_RAM+len(seedblob)))

# ---------------------------------------------------------------------------
# Bank42 transition controller: exact old mode6 entry, 16 bounded 768-byte G2
# preload chunks during the clean-face hold, and a dedicated G2 handoff.
# ---------------------------------------------------------------------------
# Static high-G2 preload helper installed temporarily at D_HELP_RAM.
ph=A(D_HELP_RAM); E=ph.e
ph.label('entry'); ph.ldam(P_PRE); E(0xFE,16,0xD0,0x47,0xFE,8); ph.jr('pat','c'); E(0xD6,8,0x47,0x3E,LENS_COLOR_BANK); ph.jr('src')
ph.label('pat'); E(0x3E,LENS_PATTERN_BANK); ph.label('src'); E(0x4F,0xAF); ph.ldma(0x6801); E(0x79); ph.ldma(0x6800)
# source pointer = 6000 + local_index*0300
E(0x78,0x87,0x80,0xC6,0x60,0x67,0x2E,0)
# destination = patterns 14000..157ff or colours 16000..177ff under R14=5
ph.ldam(P_PRE); E(0xFE,8); ph.jr('dpat','c'); E(0xD6,8,0x47,0x78,0x87,0x80,0xC6,0x20); ph.jr('dst')
ph.label('dpat'); E(0x47,0x78,0x87,0x80); ph.label('dst'); E(0x57,0x1E,0,0xEB,0x3E,5,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xEB,0x0E,0x98)
for _ in range(3): E(0x06,0,0xED,0xB3)
E(0xAF); ph.ldma(0x6801); E(0x3E,TRANS_BANK); ph.ldma(0x6800); ph.ldam(P_PRE); E(0x3C); ph.ldma(P_PRE); E(0xC9)
prehelper=ph.done(); assert D_HELP_RAM+len(prehelper)<0xCA00

# v0.73 phase-stable clean handoff. Keep the v0.72 black seed mask, but
# expose EI before the palette restore so the pending VBlank establishes the
# inherited v0.53 scheduler/page phase before the extra restore work. This keeps
# the pre-devil interval black without the end-of-bounce two-position flicker.
ball=A(PL_HELP_RAM); E=ball.e
E(0xF3,0xAF); ball.ldma(TRANS_STATE); ball.ldma(PL_PRE); ball.ldma(PL_PRE_HI); ball.ldma(P_PRE); ball.ldma(F_STATE); ball.ldma(S_PAM_READY)
E(0x3E,6); ball.ldma(MODE); E(0xAF); ball.ldma(0xC000); E(0xCD,0xBA,0x5D)
E(0x3E,2); ball.ldma(0xC020)
E(0xAF,0xD3,0x99,0x3E,0x90,0xD3,0x99,0xAF,0x06,32)
E(0xD3,0x9A,0x10,0xFC)
E(0xCD,0x53,0x4F)
E(*BALL_PHASE_FIX)
# EI takes effect after the following CALL instruction; a pending VBlank is
# therefore accepted at the sub_4e76 entry, before its first palette write.
E(0xFB,0xCD,0x76,0x4E,0xC9)
ballblob=ball.done(); assert len(ballblob)<0x60,(len(ballblob),hex(PL_HELP_RAM+len(ballblob)))

tr=A(CTRL_ADDR); E=tr.e
tr.label('entry'); tr.ldhm(S_TICK); E(0x11,BALL_FREEZE&255,BALL_FREEZE>>8,0xB7,0xED,0x52); tr.jr('transition','nc')
# First/only dispatcher visit at BALL_ENTRY: call the exact inherited mode6 initializer from RAM.
E(0x21); tr.absfix('ballblob'); E(0x11,PL_HELP_RAM&255,PL_HELP_RAM>>8,0x01,len(ballblob)&255,len(ballblob)>>8,0xED,0xB0,0xC3,PL_HELP_RAM&255,PL_HELP_RAM>>8)
tr.label('transition'); tr.ldam(TRANS_STATE); E(0xFE,1); tr.jr('run','z'); E(0xFE,2,0xC8)
# G2 staging now lives at physical 14000h..177ffh, completely outside both
# SCREEN5 display pages. Freeze the currently visible ball framebuffer before
# staging. The resident VBlank page-present routine has TWO flip paths here:
# C86D/D3FF gating, plus an unconditional path while C869==13. Put C869 in its
# special gated state 12 first, then clear both flip flags. Do NOT touch R#2 or
# DRAWP/C003; the page already visible at BALL_FREEZE therefore remains visible.
E(0xF3,0x3E,12); tr.ldma(0xC869); E(0xAF); tr.ldma(0xC86D); tr.ldma(S_PAM_READY)
E(0x21); tr.absfix('preblob'); E(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(prehelper)&255,len(prehelper)>>8,0xED,0xB0)
E(0xAF); tr.ldma(P_PRE); tr.ldma(S_PAM_READY); E(0x21,0xFF,0xFF); tr.ldmh(P_TLAST); E(0x3E,1); tr.ldma(TRANS_STATE); E(0xFB)
tr.label('run'); tr.ldhm(S_TICK); E(0xEB); tr.ldhm(P_TLAST); E(0xB7,0xED,0x52); tr.jr('same','z'); E(0xEB); tr.ldmh(P_TLAST); tr.call(D_HELP_RAM)
tr.label('same'); tr.ldhm(S_TICK); E(0x11,DEVIL_START&255,DEVIL_START>>8,0xB7,0xED,0x52,0xD8); tr.ldam(P_PRE); E(0xFE,16,0xD8)
# Install tail helper, copy the compact seed routine to CA00, and jump to RAM.
E(0xF3,0x21); tr.absfix('tailblob'); E(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(lhelper)&255,len(lhelper)>>8,0xED,0xB0)
E(0x21); tr.absfix('seedblob'); E(0x11,PL_HELP_RAM&255,PL_HELP_RAM>>8,0x01,len(seedblob)&255,len(seedblob)>>8,0xED,0xB0,0xC3,PL_HELP_RAM&255,PL_HELP_RAM>>8)
tr.label('ballblob'); E(*ballblob); tr.label('preblob'); E(*prehelper); tr.label('seedblob'); E(*seedblob); tr.label('tailblob'); E(*lhelper)
trans_code=bytearray(tr.done())
assert len(trans_code)<=0x1000,(len(trans_code),hex(CTRL_ADDR+len(trans_code)))

# SCREEN12 -> black high-G2 exit controller at bank42:$7000.
exi=A(EXIT_ADDR); E=exi.e
E(0xF3,0xAF); exi.ldma(S_PAM_READY); exi.ldma(F_STATE); exi.ldma(P_STATE); exi.ldma(P_PRE); exi.ldma(TRANS_STATE); exi.ldma(PL_PRE); exi.ldma(PL_PRE_HI); exi.ldma(DRAWP); exi.ldma(MODE)
# Display off, select G2 high tables, load black palette, display on.
setreg(E,0x02,0); setreg(E,0x23,1); setreg(E,0x26,2); setreg(E,0xFF,3); setreg(E,0x13,4); setreg(E,0x02,10)
for rr in (18,23): setreg(E,0,rr)
setreg(E,0x2A,8); setreg(E,0x00,9); setreg(E,0x00,14); setreg(E,0x00,15)
E(0xAF,0xD3,0x99,0x3E,0x90,0xD3,0x99,0x06,32,0x0E,0x9A); exi.label('bp'); E(*bytes(32))
# palette bytes are data, not output instructions: fix by replacing with runtime loop below through a bank-local table.
# Rebuild exit compactly from scratch with a proper table.
exitc=A(EXIT_ADDR); E=exitc.e
E(0xF3,0xAF); exitc.ldma(S_PAM_READY); exitc.ldma(F_STATE); exitc.ldma(P_STATE); exitc.ldma(P_PRE); exitc.ldma(TRANS_STATE); exitc.ldma(PL_PRE); exitc.ldma(PL_PRE_HI); exitc.ldma(DRAWP); exitc.ldma(MODE)
setreg(E,0x02,0); setreg(E,0x23,1); setreg(E,0x26,2); setreg(E,0xFF,3); setreg(E,0x13,4); setreg(E,0x02,10)
for rr in (18,23): setreg(E,0,rr)
setreg(E,0x2A,8); setreg(E,0x00,9); setreg(E,0x00,14); setreg(E,0x00,15)
E(0x21); exitc.absfix('blackpal'); E(0xAF,0xD3,0x99,0x3E,0x90,0xD3,0x99,0x06,32,0x0E,0x9A,0xED,0xB3); setreg(E,0x63,1); E(0xFB,0xC9)
exitc.label('blackpal'); E(*bytes(32))
exit_code=exitc.done(); assert len(exit_code)<0x1000

# ---------------------------------------------------------------------------
# Bank43 devil controller + SCREEN8 preload table and RAM scene entry.
# ---------------------------------------------------------------------------
# 128 records: little-endian mapper bank word + CPU source pointer.
# Destination is derived from record index inside the RAM helper.
ptab=SCREEN8_CHUNK_RECORDS
assert len(ptab)==512

# Internal MODE=9 is retained so the existing scene dispatcher and CUBE_PRE
# handoff stay byte-for-byte in the same logical route. The VDP itself is put
# directly into V9938 GRAPHIC7 / MSX SCREEN 8; sub_519e/l4284h is deliberately
# not called because that path initializes V9958 SCREEN12/YJK.
mode9=A(D_HELP_RAM); E=mode9.e
E(0xF3,0xAF); mode9.ldma(0x6801); mode9.ldma(F_STATE); mode9.ldma(P_STATE); mode9.ldma(P_PRE); mode9.ldma(TRANS_STATE); mode9.ldma(S_PAM_READY); mode9.ldma(PL_PRE); mode9.ldma(PL_PRE_HI); mode9.ldma(TIMER); mode9.ldma(TIMER+1); mode9.ldma(DRAWP); mode9.ldma(0xC000); mode9.ldma(0xC020)
E(0x21,0xFF,0xFF); mode9.ldmh(P_TLAST)
E(0x3E,9); mode9.ldma(MODE)
# Blank, select GRAPHIC7, bitmap page 1, 128K-VRAM organisation, sprites disabled,
# 212 lines, R#23 initially zero; the bank220 helper then applies the original
# V9938-compatible vertical scroll term from the v0.43 SCREEN12 effect.
setreg(E,0x23,1); setreg(E,0x0E,0); setreg(E,0x3F,2); setreg(E,0x00,7); setreg(E,0x0A,8); setreg(E,0x80,9); setreg(E,0x00,13); setreg(E,0x00,18); setreg(E,0x00,23); setreg(E,0x00,14); setreg(E,0x00,15); setreg(E,0x63,1)
E(0xFB,0xC9)
mode9blob=mode9.done(); assert D_HELP_RAM+len(mode9blob)<=PL_HELP_RAM,(len(mode9blob),hex(D_HELP_RAM+len(mode9blob)))

dv=A(CTRL_ADDR); E=dv.e
dv.label('entry'); dv.ldam(TRANS_STATE); E(0xFE,3); dv.jp('initialized','z')
# Seed frame0 is already resident in high G2 VRAM. Wait for vertical retrace with
# interrupts enabled, then perform the short SCREEN5->G2 register/palette switch
# while blanked. This prevents a mixed-mode scanline and does not stall MUSIC1.
setreg(E,2,15)
dv.label('wait_vr'); E(0xDB,0x99,0xCB,0x77); dv.jr('wait_vr','z')
E(0xF3); setreg(E,0,15); setreg(E,0x23,1)
E(0x21,PLHELP_ADDR&255,PLHELP_ADDR>>8,0x11,S8_HELP_RAM&255,S8_HELP_RAM>>8,0x01,len(plhelper)&255,len(plhelper)>>8,0xED,0xB0)
E(0x21,DEV_PAL_ADDR&255,DEV_PAL_ADDR>>8,0xAF,0xD3,0x99,0x3E,0x90,0xD3,0x99,0x06,32,0x0E,0x9A,0xED,0xB3)
# High GRAPHIC2 layout: patterns 14000h, name tables 15800/15c00h,
# colours 16000h.  All are disjoint from SCREEN5 pages and SCREEN8 preload.
#
# WebMSX legacy GRAPHIC2 uses the mode-1 sprite renderer even when V9938 R#8
# disables sprites.  The preceding SCREEN5 ball scene leaves R#5/R#11 with
# unrelated values, so WebMSX can interpret arbitrary VRAM as sprites exactly
# at this SCREEN5 -> head-only GRAPHIC2 handoff.
#
# v2.95 selected R#5=$3E/R#11=$02 but wrote the terminator to physical $15F00.
# WebMSX computes the G2 mode-1 SAT as (($02 << 15) | ($3E << 7)) = $11F00,
# so the terminator landed in the wrong place and only moved the stripe artifacts.
# Mirror the already-proven v2.94 G2 workaround: put Y=208 at the SAT WebMSX
# actually reads, $11F00. This byte is outside the active high-G2 tables and
# outside every SCREEN8 preload region.
setreg(E,0x3E,5); setreg(E,0x02,11); setreg(E,0x04,14)
E(0xAF,0xD3,0x99,0x3E,0x5F,0xD3,0x99,0x3E,0xD0,0xD3,0x98)
# Restore CPU VRAM page 5 used by the head-only G2 renderer/preload helpers.
setreg(E,0x05,14)
setreg(E,0x02,0); setreg(E,0x23,1); setreg(E,0x56,2); setreg(E,0xFF,3); setreg(E,0x2B,4); setreg(E,0x05,10)
setreg(E,0x2A,8); setreg(E,0x00,9)
for rr in (18,23): setreg(E,0,rr)
setreg(E,0x63,1); E(0x3E,3); dv.ldma(TRANS_STATE); E(0xFB)
dv.label('initialized'); dv.ldhm(S_TICK); E(0x11,PLASMA_START&255,PLASMA_START>>8,0xB7,0xED,0x52); dv.jr('play','c')
# Enter SCREEN8 only after the unchanged head-only zoom has reached PLASMA_START.
# The complete image is already staged in bitmap page 1 (physical pages 2,3,6,7),
# so the handoff is only a short mode/page switch; no VRAM copy happens here.
E(0x21); dv.absfix('mode9blob'); E(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(mode9blob)&255,len(mode9blob)>>8,0xED,0xB0,0xC3,D_HELP_RAM&255,D_HELP_RAM>>8)
dv.label('play'); dv.ldam(S_PAM_READY); E(0xB7,0xC0)
# One independent 512-byte compressed SCREEN8 chunk per new MUSIC1 tick.
# 128 chunks complete long before PLASMA_START while the head-only zoom runs.
dv.ldhm(S_TICK); E(0xEB); dv.ldhm(P_TLAST); E(0xB7,0xED,0x52); dv.jr('pre_done_tick','z'); E(0xEB); dv.ldmh(P_TLAST)
dv.ldam(PL_PRE_HI); E(0xB7); dv.jr('pre_done_tick','nz')
dv.ldam(PL_PRE); E(0xFE,128); dv.jr('mark_pre_done','nc')
# Preserve caller-visible registers across the RAM decompressor.  The legacy
# dispatcher/main loop is not a C ABI and some paths keep live BC/DE/HL state.
E(0xF3,0xC5,0xD5,0xE5)  # di; push bc,de,hl -- whole mapper/decode call is non-reentrant
# HL = ptable + index*4
E(0x6F,0x26,0,0x29,0x29,0x11); dv.absfix('ptable'); E(0x19)
# Load bank word -> BC temporarily, source pointer -> DE, then move bank to HL.
E(0x4E,0x23,0x46,0x23,0x5E,0x23,0x56,0x60,0x69)
dv.ldam(PL_PRE); E(0xCD,S8_HELP_RAM&255,S8_HELP_RAM>>8)
E(0xE1,0xD1,0xC1,0xFB)  # pop hl,de,bc; ei only after caller stack/registers are whole again
dv.ldam(PL_PRE); E(0x3C); dv.ldma(PL_PRE); E(0xFE,128); dv.jr('pre_done_tick','c')
dv.label('mark_pre_done'); E(0x3E,1); dv.ldma(PL_PRE_HI)
dv.label('pre_done_tick')
# desired = floor((tick-DEVIL_START)/2), sequential audio-locked renderer.
dv.ldhm(S_TICK); E(0x11,DEVIL_START&255,DEVIL_START>>8,0xB7,0xED,0x52,0xCB,0x3C,0xCB,0x1D,0xEB)
dv.ldhm(D_LAST); E(0x23); dv.ldmh(D_DES); E(0xEB,0xB7,0xED,0x52,0xD8); dv.ldhm(D_DES); E(0x11,DEV_FRAMES&255,DEV_FRAMES>>8,0xB7,0xED,0x52,0xD0)
dv.call(D_HELP_RAM); dv.ldhm(D_DES); dv.ldmh(D_LAST); E(0x3E,1); dv.ldma(S_PAM_READY); E(0xC9)
dv.label('mode9blob'); E(*mode9blob); dv.label('ptable'); E(*ptab)
dev_code=dv.done(); assert len(dev_code)<0x1E00,(len(dev_code),hex(CTRL_ADDR+len(dev_code)))

# Put fixed RAM helper/palette at known upper locations in bank43.
assert CTRL_ADDR+len(dev_code)<=PLHELP_ADDR


# ---------------------------------------------------------------------------
# Clean-source outputs used by v0.6.
# These are reconstructed directly from the source logic above, not sliced from
# any old ROM.
# ---------------------------------------------------------------------------
OUTDIR=Path(__file__).resolve().parent/'generated'
OUTDIR.mkdir(exist_ok=True)

# Complete bank42: generated transition controller + inherited post-colour-wave G2 exit.
b42=bytearray(b'\xff'*B)
b42[0:len(trans_code)]=trans_code
b42[EXIT_ADDR-0x6000:EXIT_ADDR-0x6000+len(exit_code)]=exit_code
(OUTDIR/'bank_0042.bin').write_bytes(b42)

# Complete bank43: generated head-zoom controller, assembled SCREEN8 preload helper,
# and source palette.
b43=bytearray(b'\xff'*B)
b43[0:len(dev_code)]=dev_code
b43[PLHELP_ADDR-0x6000:PLHELP_ADDR-0x6000+len(plhelper)]=plhelper
b43[DEV_PAL_ADDR-0x6000:DEV_PAL_ADDR-0x6000+32]=lpal
(OUTDIR/'bank_0043.bin').write_bytes(b43)

# Phase-J dispatcher generated in source. v0.53 enters bank695 already at RAYS_PRE;
# bank695 preloads order-18 MoonSound PCM and tail-calls the original RAYS controller
# until the proven 17177 SCREEN5 preload point, then owns Sinus/Jelly through 19302.
d=A(0x6A00); E=d.e
d.ldhm(S_TICK); E(0x11,PANIC_START&255,PANIC_START>>8,0xB7,0xED,0x52); d.jp('old','c'); d.ldam(G2_PRE_STATE); E(0xFE,6); d.jr('st','nc'); E(0xAF); d.ldma(P_STATE); d.ldma(P_PRE); d.ldma(F_STATE); d.ldma(TRANS_STATE); d.ldma(PL_PRE); E(0x3E,6); d.ldma(G2_PRE_STATE)
d.label('st')
for tick,label in [(BALL_ENTRY,'panic'),(DEVIL_START,'ball'),(CUBE_PRE,'devil'),(MINV_PRE,'cube'),(RAYS_PRE,'minv'),(CITY_PRE,'late')]:
    d.ldhm(S_TICK); E(0x11,tick&255,tick>>8,0xB7,0xED,0x52); d.jp(label,'c')
# >= CITY_PRE falls through to the shifted SCREEN1 city controller.  The bank695
# late controller owns RAYS audio-preload bridging plus 3D Sinus/Jelly from RAYS_PRE onward.
for label,blob in [('city','cityblob'),('late','lateblob'),('rays','raysblob'),('minv','minvblob'),('cube','cubeblob'),('devil','devblob'),('ball','ballmap'),('panic','panicblob')]:
    d.label(label); E(0x21); d.absfix(blob); E(0x11,0x50,0xCA,0x01,10,0,0xED,0xB0,0xC3,0x50,0xCA)
d.label('old'); d.ldam(P_STATE); E(0xC3,0x03,0x60)
for name,bank,addr in [('cityblob',379,0x6000),('lateblob',695,0x6000),('raysblob',61,0x7800),('minvblob',47,0x7800),('cubeblob',45,0x7800),('devblob',DEV_CTRL_BANK,CTRL_ADDR),('ballmap',TRANS_BANK,CTRL_ADDR),('panicblob',27,0x6000)]:
    d.label(name); E(0xF3,0x21,bank&255,bank>>8,0x22,0x00,0x68,0xC3,addr&255,addr>>8)
disp=bytearray(d.done()); assert len(disp)<0x200
disp += b'\xff'*(0x200-len(disp))
(OUTDIR/'bank20_dispatch_6A00_0200.bin').write_bytes(disp)

# SCREEN8 colour-wave gate at bank220:$7000. The V9938-only R#23 scroll helper lives
# at $7100; at CUBE_PRE the existing bank42 G2 exit/handoff remains unchanged.
mg=A(0x7000); E=mg.e
mg.ldhm(S_TICK); E(0x11,CUBE_PRE&255,CUBE_PRE>>8,0xB7,0xED,0x52); mg.jp(0x7100,'c')
E(0x21); mg.absfix('xb'); E(0x11,PL_HELP_RAM&255,PL_HELP_RAM>>8,0x01); mg.absfix('xsz'); E(0xED,0xB0,0xC3,PL_HELP_RAM&255,PL_HELP_RAM>>8)
mg.label('xb'); E(0xF3,0x3E,TRANS_BANK); mg.ldma(0x6800); E(0xAF); mg.ldma(0x6801); E(0xC3,EXIT_ADDR&255,EXIT_ADDR>>8)
mg.label('xsz')
mgcode=bytearray(mg.done()); xlen=mg.lab['xsz']-mg.lab['xb']
needle=bytes([0x11,PL_HELP_RAM&255,PL_HELP_RAM>>8,0x01]); q=mgcode.find(needle); assert q>=0
mgcode[q+4]=xlen&255; mgcode[q+5]=(xlen>>8)&255
assert len(mgcode)<0x4D
mgregion=bytes(mgcode)+b'\xff'*(0x4D-len(mgcode))
(OUTDIR/'bank220_gate_7000_004D.bin').write_bytes(mgregion)

# Small fixed-ROM/source patch regions from v2.52M. These are emitted as data
# records so build_clean can install them after the anonymous compatibility
# spans have been restored.
def phys0(cpu):
    assert 0x4000<=cpu<0x6000
    return cpu-0x4000
patches=[]
def patch(bank,off,data,owner):
    patches.append({'bank':bank,'start':off,'end':off+len(data),'length':len(data),'owner':owner,'data_hex':bytes(data).hex()})
patch(0,phys0(0x42B9),b'\0'*6,'v252m_skip_blocking_screen12_uploads')
patch(0,phys0(0x4E49),bytes([0x23]),'v252m_startup_display_gate')
# Rebuild fixed gate exactly from source.
g=A(0x50E4); E=g.e
g.ldhm(S_TICK); E(0x11,BALL_FREEZE&255,BALL_FREEZE>>8,0xB7,0xED,0x52); g.jp(0x502C,'c'); E(0x3E,TRANS_BANK); g.ldma(0x6800); E(0xAF); g.ldma(0x6801); E(0xC3,0x00,0x60)
gate=g.done(); assert len(gate)<=30
patch(0,phys0(0x50E4),gate+b'\0'*(30-len(gate)),'v252m_mode6_fixed_gate')
patch(0,phys0(0x518F),bytes([0xC3,0xE4,0x50]),'v252m_mode6_dispatch_jump')
patch(0,phys0(0x51DC),b'\0'*3,'v252m_skip_mode6_blocking_upload')
bootwrap=bytes.fromhex('CD9D5D3E63D3993E81D399C9')
patch(0,phys0(0x5AFD),bootwrap+b'\0'*(0x12-len(bootwrap)),'v252m_startup_display_wrapper')
patch(0,phys0(0x5DBD),bytes.fromhex('CDFD5A'),'v252m_startup_wrapper_call')

# Semantic timing records assembled from timing_patch_records.asm.
pos=0
while True:
    bank=TIMING_RECORDS[pos]; pos+=1
    if bank==0xFF: break
    addr=TIMING_RECORDS[pos] | TIMING_RECORDS[pos+1]<<8
    val=TIMING_RECORDS[pos+2] | TIMING_RECORDS[pos+3]<<8; pos+=4
    patch(bank,addr-0x6000,val.to_bytes(2,'little'),'v252m_timing_records')
# v2.52K lens preloader and completion threshold, both source-built.
patch(28,0x7A97-0x6000,LENS_PRELOAD_HELPER+b'\0'*(0x5E-len(LENS_PRELOAD_HELPER)),'v252k_lens_preload_helper')
patch(28,0x7988-0x6000,bytes([0x80]),'v252k_lens_preload_threshold')
# Delayed display-on tail generated into a known zero hole. The five-byte end
# redirection was later intentionally reverted, so it is not claimed here.
patch(245,0x64BC-0x6000,bytes.fromhex('AF326DC83E63D3993E81D399C9'),'v252m_delayed_display_on_tail')

(OUTDIR/'patches.json').write_text(json.dumps({'version':1,'patches':patches},indent=2)+'\n')
_runtime_report={
 'component':'runtime_late_sequence',
 'transition_bank42_code_bytes':len(trans_code),
 'head_colourwave_bank43_controller_bytes':len(dev_code),
 'screen8_packbits_ram_helper_bytes':len(plhelper),
 'head_palette_bytes':32,
 'dispatcher_meaningful_bytes':len(d.done()),
 'screen8_gate_meaningful_bytes':len(mgcode),
 'screen8_exit_blob_bytes':xlen,
 'bank42_physical_bytes':B,
 'bank43_physical_bytes':B,
}
(OUTDIR/'report.json').write_text(json.dumps(_runtime_report,indent=2)+'\n')
print(json.dumps({'bank42_sha256':hashlib.sha256(b42).hexdigest(),'bank43_sha256':hashlib.sha256(b43).hexdigest(),'dispatcher_sha256':hashlib.sha256(disp).hexdigest(),'patch_count':len(patches),'report':_runtime_report},indent=2))
