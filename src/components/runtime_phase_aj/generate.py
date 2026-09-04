#!/usr/bin/env python3
"""Regenerate the preserved v2.50F runtime/controller source without a base ROM.

The Z80 emitter below is retained from build_v250f_troll_color_timing.py.
Historical scene payloads are supplied by the later semantic recovery modules.
Eight small palette/table assets whose original intermediate files were absent
were recovered by their named labels from the accepted v2.50F controller once;
future builds read only those source assets, never a ROM.
"""
from pathlib import Path
import json,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
B=8192
pa=ROOT/'src/components/phase_a_records'
_pam=json.loads((pa/'manifest.json').read_text())
TICKMAP=(pa/'tick_map.bin').read_bytes(); FRAMEBANKS=bytes(_pam['frame_start_bank_lows']); COLPALS=(pa/'collapse_palettes.bin').read_bytes(); BOARDPAL=(pa/'board_palette.bin').read_bytes(); BEGPAL=(pa/'beg_palette.bin').read_bytes()
AUX=HERE/'assets'
ABPAL=(AUX/'phase_ab_palette.bin').read_bytes(); ABFADES=(AUX/'phase_ab_fade_palettes.bin').read_bytes(); CPAL=(AUX/'phase_c_palette.bin').read_bytes(); DPAL=(AUX/'phase_d_palette.bin').read_bytes(); DCOLORS=(AUX/'phase_d_color_table.bin').read_bytes(); FPAL=(AUX/'phase_f_palette.bin').read_bytes(); FWHITE=(AUX/'phase_f_white_palette.bin').read_bytes(); GPALS=(AUX/'phase_g_flash_palettes.bin').read_bytes()
troll=ROOT/'src/components/troll250f/inputs'; TPAL=(troll/'screen2_palette.bin').read_bytes(); TFLASH=(troll/'impact_flash_palettes.bin').read_bytes(); TREP={'ripple_frames':37}
ABN=908; CN=976; DN=761; EN=191; FN=728; GN=312; HN=624; JN=520; TN=77
AB_STATIC_FIRST=7; AB_DATA_FIRST=9; C_STATIC_FIRST=512; C_DATA_FIRST=514; C_REC1_BANK=514; C_REC1_PTR=0x6301; D_DATA_FIRST=699; D_PATTERN_BANK=776; E_IMAGE_FIRST=777; E_IMAGE_BANKS=3; E_PAL_BANK=780; F_STATIC_FIRST=781; F_FRAME_FIRST=783; G_STATIC_FIRST=856; G_FRAME_FIRST=858; H_FRAME_FIRST=890; J_FRAME_FIRST=582; T_STATIC_FIRST=634; T_FRAME_FIRST=636
S_TRACK=0xD3F1; S_TICK=0xD3FA; S_PAM_BANK=0xD3FE; S_PAM_READY=0xD3FF
G_LAST=0xCAF0; G_PRELOAD=0xCAF1
C_LAST=0xCAF2; C_DESIRED=0xCAF3; C_SRC_HI=0xCAF4; C_SRC_LO=0xCAF5; C_SRC_PTR=0xCAF6; C_COUNT=0xCAF8; C_ROW_Y=0xCAFA; C_ROW_X=0xCAFB; C_ROW_LEN=0xCAFC; C_HELP_RAM=0xC8F2
PRESENT_SLOT=C_HELP_RAM+3; D_LAST=0xCA60; D_DES=0xCA62; D_SRC_HI=C_SRC_HI; D_SRC_LO=C_SRC_LO; D_SRC_PTR=C_SRC_PTR; D_OFF=C_ROW_Y; D_LEN=C_ROW_LEN; D_PRESENT_COUNT=0xCA6D; D_REC_LO=0xCA64; D_REC_PTR=0xCA65; D_SYNC=0xCA67; D_ACTIVE_LO=0xCA68; D_WORK_PTR=0xCA69; D_RUNS=0xCA6B; D_FLAGS=0xCA6C
C2_START=0xCA70; C2_BLOCK=0xCA72; AB_STATE=C2_START; AB_BLOCK=C2_BLOCK; D_HELP_RAM=C_HELP_RAM; E_HELP_RAM=D_HELP_RAM; F_COPY_RAM=0xC9D0; D_E_COPY_RAM=0xCA00; PHASEJ_MAP_RAM=0xCA40
E_PRE_BANK=0xCA70; E_SRC_LO=0xCA71; E_SRC_PTR=0xCA72; E_VR14=0xCA74; E_VRADDR=0xCA75; E_DONE=0xCA77; E_LASTPAL=0xCA78
BR_BAR=E_PRE_BANK; BR_Y=E_SRC_LO; BR_STATE=E_DONE; G2_PRE_STATE=0xCA79; G2_SRC_LO=E_SRC_LO; G2_SRC_PTR=E_SRC_PTR; G2_VRADDR=E_VRADDR; G2_PRE_BANK=E_DONE; G2_LASTPAL=E_LASTPAL
J_STATE=0xCA7A; J_PRE=0xCA7B; J_LASTPAL=0xCA7C; J_VRADDR=0xCA7D; J_TLAST=0xCA7F
F_PRE_STATE=0xCA67; F_PRE_BANK=0xCA68; F_SRC_LO=0xCA69; F_SRC_PTR=0xCA6A; F_VRADDR=0xCA6C; C_PRE_BLOCK=F_PRE_STATE
# v0.63 temporary phase-AB/phase-C preload scratch. These bytes are reused only
# by much later phases, after the checkerboard preloads have completed.
C_PRE_SRC_PTR=0xCA75; C_PRE_DST_PTR=0xCA77; C_PRE_SUB=0xCA79
MUS_COMMAND=0xC03D; MODE=0xC005; DRAWP=0xC003; ORIG_MODE_INIT=0x46D2; ORIG_PRESENT=0xD3BA; SHOWPAGE=0x40A9; STREAM_CONT=0xD2A8; STREAM_DONE=0xD3E2
PHASEA_SCHEDULE=346; AB_PRELOAD_START=328; PHASEAB_START=390; C_PRELOAD_START=521; PHASEC_START=1298; PHASED_START=2304; PHASEE_PRELOAD=3076; PHASEE_START=3085; PHASEF_PREP=3120; PHASEF_START=3276; BAR0_START=4029; BAR1_START=4053; BAR2_START=4077; BAR3_START=4101; BARS_HANDOFF=4125; PHASEG_START=4125; PHASEH_START=4437; PHASEJ_START=5061; TROLL_START=5647
CTRL_LOW=198; J_CTRL_LOW=20

class A:
    def __init__(self,org): self.org=org; self.d=bytearray(); self.lab={}; self.fix=[]
    @property
    def pc(self): return self.org+len(self.d)
    def label(self,n): self.lab[n]=self.pc
    def e(self,*xs): self.d += bytes(int(x)&255 for x in xs)
    def abs(self,x): self.e(x&255,(x>>8)&255)
    def absfix(self,t): self.e(0,0); self.fix.append(('a',len(self.d)-2,t))
    def call(self,t): self.e(0xCD); self.absfix(t)
    def jp(self,t,c=None): self.e({None:0xC3,'z':0xCA,'nz':0xC2,'c':0xDA,'nc':0xD2}[c]); self.absfix(t)
    def jr(self,t,c=None): self.e({None:0x18,'z':0x28,'nz':0x20,'c':0x38,'nc':0x30}[c],0); self.fix.append(('r',len(self.d)-1,t))
    def ldam(self,x): self.e(0x3A); self.abs(x)
    def ldma(self,x): self.e(0x32); self.abs(x)
    def ldhm(self,x): self.e(0x2A); self.abs(x)
    def ldmh(self,x): self.e(0x22); self.abs(x)
    def done(self):
        for typ,p,t in self.fix:
            ad=self.lab[t] if isinstance(t,str) else t
            if typ=='a': self.d[p]=ad&255; self.d[p+1]=(ad>>8)&255
            else:
                dd=ad-(self.org+p+1)
                if not -128<=dd<=127: raise RuntimeError(('JR range',hex(self.org+p),t,dd))
                self.d[p]=dd&255
        return bytes(self.d)

# Resident gate: hold the final monster while MUSIC1 runs. At tick320 switch only
# software state; do NOT invoke the inherited GLENZ initializer (which caused the
# black/vector/monster flash in v2.43).
lo=A(0xC71F); E=lo.e
lo.label('gate')
lo.ldam(S_TRACK); E(0xB7); lo.jr('track1','nz')
E(0x3E,1); lo.ldma(MUS_COMMAND); E(0xC9)
lo.label('track1')
lo.ldhm(S_TICK); E(0x11,AB_PRELOAD_START&255,AB_PRELOAD_START>>8,0xB7,0xED,0x52,0xD8) # RET C
E(0xAF); lo.ldma(MODE); lo.ldma(S_PAM_READY); lo.ldma(0xC038); lo.ldma(0xC039)
E(0x3E,0xFF); lo.ldma(G_LAST); E(0x3E,0x02); lo.ldma(G_PRELOAD); E(0xC9)  # v0.67 start late AB preload after scene-13 high-VRAM ownership ends
lowhooks=lo.done()
if len(lowhooks)>0x30: raise RuntimeError(('C71F hook overflow',len(lowhooks)))
eng=245*B+(0xC71F-0xC000)

# Resident high hooks. stream_start is now generic: caller supplies HL = stream
# pointer and A = NEO-8 high bank selector (0 lower banks, 1 banks256+). Keeping
# it exactly 16 bytes preserves the tiny tested CAA0 tail allocation.
hi=A(0xCAA0); E=hi.e
hi.label('restore_init')
E(0xAF,0x32,0x01,0x68,0x3E,245,0x32,0x00,0x68); hi.jp(ORIG_MODE_INIT)

hi.label('present')
hi.ldam(MODE); E(0xB7); hi.jp(ORIG_PRESENT,'nz')
hi.ldam(S_PAM_READY); E(0xB7,0xC8)
E(0xAF); hi.ldma(S_PAM_READY); hi.call(PRESENT_SLOT)
hi.ldam(DRAWP); E(0xEE,1); hi.ldma(DRAWP); E(0xC9)

hi.label('render_tramp')
E(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68); hi.jp(0x6000)

hi.label('stream_start')
# A -> mapper high selector, HL -> first stream byte.
E(0x32,0x01,0x68)
hi.ldam(S_PAM_BANK); E(0x32,0x00,0x68,0x11,STREAM_DONE&255,STREAM_DONE>>8,0xD5); hi.jp(STREAM_CONT)

hi.label('render_dispatch')
hi.ldam(MODE); E(0xB7); hi.jp('render_tramp','z'); hi.jp(0x516D)
highhooks=hi.done()
if len(highhooks)>0x52: raise RuntimeError(('CAA0 hook overflow',len(highhooks)))
hisrc=256*B+0x82E

# Phase-AB static uploader into VDP addresses $10000-$137ff.  Eighteen
# 768-byte chunks = 6 KiB patterns + 6 KiB colours + two name tables.
# v0.67: this runs only in the held white-monster interval (from tick 328).
# Each 768-byte block is split into six 128-byte runs.  The mapper and exact
# VDP address are recomputed for every subrun because H.TIMI may run after EI.
# Only AB_BLOCK and AB_SUB persist; no live source/destination pointers are
# kept in shared $CA75/$CA77 scratch.
AB_SUB=0xCA71
ai=A(C_HELP_RAM); Y=ai.e
ai.jp('step')
assert ai.pc==PRESENT_SLOT
ai.jp(SHOWPAGE)
ai.label('step')
ai.ldam(AB_BLOCK); Y(0xFE,18,0xD0)
Y(0xAF); ai.ldma(AB_SUB)
ai.label('subrun')
# Recompute the 3-byte table entry from AB_BLOCK every time after an IRQ gap.
ai.ldam(AB_BLOCK); Y(0x5F,0x16,0,0x62,0x6B,0x29,0x19,0x11); ai.absfix('utab'); Y(0x19)
# Table: bank, source base high, destination base high. Read the full table
# entry before changing H: H is still the table-pointer high byte here.  v0.68
# loaded source-high directly into H and then used INC HL, so the destination
# byte was fetched from a bogus address. Keep source-high temporarily in B,
# fetch destination-high through the intact table pointer, then move B -> H.
Y(0x4E,0x23,0x46,0x23,0x56,0x60)
# q=sub/2 in B; low byte E=$00/$80.
ai.ldam(AB_SUB); Y(0x5F,0xCB,0x3F,0x47)  # E=sub, SRL A, B=q
Y(0x7B,0xE6,1); ai.jr('low_zero','z'); Y(0x1E,0x80); ai.jr('low_ready')
ai.label('low_zero'); Y(0x1E,0)
ai.label('low_ready')
# Advance source/destination high bytes by q.
Y(0x78,0x84,0x67,0x78,0x82,0x57)
# Atomic 128-byte transfer.
Y(0xF3,0xAF,0x32,0x01,0x68,0x79,0x32,0x00,0x68)
# R#14=4 and exact destination D:E.
Y(0x3E,4,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7B,0xD3,0x99,0x7A,0xE6,0x3F,0xF6,0x40,0xD3,0x99)
# H already source high, L uses the same $00/$80 half-page offset.
Y(0x6B,0x06,128,0x0E,0x98,0xED,0xB3)
# Restore current controller mapping before allowing H.TIMI/MoonSound.
Y(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0xFB,0x00)
ai.ldam(AB_SUB); Y(0x3C); ai.ldma(AB_SUB); Y(0xFE,6); ai.jr('subrun','c')
# One full 768-byte block complete. Preserve the inherited render caller's DI state
# after giving the final pending music IRQ an EI/NOP window.
Y(0xF3); ai.ldam(AB_BLOCK); Y(0x3C); ai.ldma(AB_BLOCK); Y(0xC9)
ai.label('utab')
for _i in range(18):
    _bk=AB_STATIC_FIRST+(_i//10); _sl=_i%10; _src_hi=0x60+3*_sl
    if _i<8: _dest_hi=0x00+3*_i
    elif _i<16: _dest_hi=0x20+3*(_i-8)
    elif _i==16: _dest_hi=0x18
    else: _dest_hi=0x1C
    Y(_bk&0xFF,_src_hi,_dest_hi)
ab_init_helper=ai.done()
assert len(ab_init_helper)<=0x1AE

# Phase-AB synchronized delta renderer.  Display tables live in the upper 64 KiB
# (R#14=4 for CPU access, R#2=$46/$47 for the two name pages).
ad=A(D_HELP_RAM); Z=ad.e
ad.jp('draw')
assert ad.pc==PRESENT_SLOT
ad.label('presentab')
Z(0xF3); ad.ldam(DRAWP); Z(0xB7,0x3E,0x46); ad.jr('p_set','z'); Z(0x3E,0x47)
ad.label('p_set'); Z(0xD3,0x99,0x3E,0x82,0xD3,0x99)
ad.ldhm(D_PRESENT_COUNT); Z(0x23); ad.ldmh(D_PRESENT_COUNT)
ad.ldam(DRAWP); Z(0xEE,1); ad.ldma(DRAWP); ad.call('sync'); ad.ldam(DRAWP); Z(0xEE,1); ad.ldma(DRAWP); Z(0xC9)
ad.label('setabs4'); Z(0x3E,4,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
ad.label('map'); Z(0xAF,0x32,0x01,0x68); ad.ldam(D_ACTIVE_LO); Z(0x32,0x00,0x68,0xC9)
ad.label('restore'); Z(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0xC9)
ad.label('apply')
Z(0xF3); ad.call('map'); Z(0x7E,0x23); ad.ldma(D_FLAGS); Z(0xE6,1); ad.jp('raw','nz')
Z(0x7E,0x23); ad.ldma(D_RUNS); Z(0xB7); ad.jp('apply_finish','z')
ad.label('span')
Z(0x5E,0x23,0x56,0x23,0x7A,0xCB,0x3F,0xCB,0x3F,0x3C,0x47,0x7A,0xE6,3,0x4F)
Z(0xE5); ad.ldam(DRAWP); Z(0xB7,0x3E,0x18); ad.jr('span_base','z'); Z(0x3E,0x1C)
ad.label('span_base'); Z(0x81,0x67,0x6B); ad.call('setabs4'); Z(0xE1,0x0E,0x98,0xED,0xB3)
ad.ldam(D_RUNS); Z(0x3D); ad.ldma(D_RUNS); ad.jr('span','nz'); ad.jp('apply_finish')
ad.label('raw')
ad.ldam(DRAWP); Z(0xB7,0x3E,0x18); ad.jr('raw_base','z'); Z(0x3E,0x1C)
ad.label('raw_base'); ad.ldma(D_RUNS); Z(0x06,3)
ad.label('raw_loop')
Z(0xC5,0xE5); ad.ldam(D_RUNS); Z(0x67,0x2E,0); ad.call('setabs4'); Z(0xE1,0x06,0,0x0E,0x98,0xED,0xB3,0xC1,0x05); ad.jr('raw_done','z')
ad.ldam(D_RUNS); Z(0x3C); ad.ldma(D_RUNS); ad.jr('raw_loop')
ad.label('raw_done'); ad.label('apply_finish'); ad.call('restore'); Z(0xC9)
ad.label('draw')
ad.ldam(D_SRC_LO); ad.ldma(D_REC_LO); ad.ldma(D_ACTIVE_LO); ad.ldhm(D_SRC_PTR); ad.ldmh(D_REC_PTR); ad.call('apply'); ad.ldmh(D_SRC_PTR)
ad.ldam(D_FLAGS); Z(0xE6,0x80); ad.jr('draw_done','z'); ad.ldam(D_SRC_LO); Z(0x3C); ad.ldma(D_SRC_LO); Z(0x21,0x00,0x60); ad.ldmh(D_SRC_PTR)
ad.label('draw_done'); Z(0xC9)
ad.label('sync'); ad.ldam(D_REC_LO); ad.ldma(D_ACTIVE_LO); ad.ldhm(D_REC_PTR); ad.call('apply'); Z(0xC9)
ab_delta_helper=ad.done()
assert D_HELP_RAM+len(ab_delta_helper)<=D_E_COPY_RAM, (len(ab_delta_helper),hex(D_HELP_RAM+len(ab_delta_helper)),hex(D_E_COPY_RAM))

# v0.63 IRQ-friendly Phase-C preload primitive used while Phase-AB/diamonds
# are visible.  The old helper held DI for a complete 768-byte burst, which
# audibly slowed MUSIC1.  Split each block into six 128-byte atomic runs and
# reopen interrupts between runs. Source/destination pointers live in scratch
# RAM because H.TIMI may change both the mapper window and VDP address state.
cp=A(D_E_COPY_RAM); W=cp.e
W(0xAF); cp.ldma(C_PRE_SUB)
cp.label('loop')
W(0xF3,0x3E,2,0x32,0x01,0x68); cp.ldam(F_SRC_LO); W(0x32,0x00,0x68)
# Program R#14=2 and the exact 14-bit destination for this 128-byte run.
W(0x3E,2,0xD3,0x99,0x3E,0x8E,0xD3,0x99); cp.ldhm(C_PRE_DST_PTR)
W(0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99)
cp.ldhm(C_PRE_SRC_PTR); W(0x06,128,0x0E,0x98,0xED,0xB3); cp.ldmh(C_PRE_SRC_PTR)
cp.ldhm(C_PRE_DST_PTR); W(0x11,0x80,0x00,0x19); cp.ldmh(C_PRE_DST_PTR)
# Restore controller mapping before allowing the pending music interrupt.
W(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0xFB,0x00)
cp.ldam(C_PRE_SUB); W(0x3C); cp.ldma(C_PRE_SUB); W(0xFE,6); cp.jr('loop','c')
W(0xF3,0xC9)  # caller entered with DI and still expects DI on return
c_pre_copy_helper=cp.done()
assert D_E_COPY_RAM+len(c_pre_copy_helper)<=D_LAST, (len(c_pre_copy_helper),hex(D_E_COPY_RAM+len(c_pre_copy_helper)),hex(D_LAST))

# Phase-C staged GRAPHIC2 static uploader.  One call transfers exactly 768
# bytes: the same upper bound already proven by the 52-Hz name-table renderers.
# Sixteen calls upload 6 KiB patterns + 6 KiB colours while the display is black.
# The ROM-side chunks are packed 10+6 per mapper bank and never cross 8 KiB.
ci=A(C_HELP_RAM); Y=ci.e
ci.jp('step')
assert ci.pc==PRESENT_SLOT
ci.jp(SHOWPAGE)
ci.label('setabs2')
Y(0x3E,2,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
ci.label('step')
ci.ldam(C2_BLOCK); Y(0xFE,18,0xD0)  # RET NC
# index*3 -> local table entry: mapper-low, source-high, destination-high.
Y(0x5F,0x16,0,0x62,0x6B,0x29,0x19,0x11); ci.absfix('utab'); Y(0x19)
Y(0x56,0x23,0x5E,0x23,0x66,0x2E,0); ci.call('setabs2')
# Atomic 768-byte source->VRAM burst, then restore controller mapper; caller keeps IRQs disabled.
Y(0xF3,0x3E,(C_STATIC_FIRST>>8)&0x0F,0x32,0x01,0x68,0x7A,0x32,0x00,0x68,0x63,0x2E,0,0x0E,0x98)
for _ in range(3): Y(0x06,0,0xED,0xB3)
Y(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68)
ci.ldam(C2_BLOCK); Y(0x3C); ci.ldma(C2_BLOCK); Y(0x00,0xC9)  # preserve caller DI
ci.label('utab')
for _i in range(18):
    _bk=C_STATIC_FIRST+(_i//10); _sl=_i%10
    _src_hi=0x60+3*_sl
    if _i<8: _dest_hi=0x00+3*_i
    elif _i<16: _dest_hi=0x20+3*(_i-8)
    elif _i==16: _dest_hi=0x18
    else: _dest_hi=0x1C
    Y(_bk&0xFF,_src_hi,_dest_hi)
c_init_helper=ci.done()
assert len(c_init_helper)<=0x1AE, (len(c_init_helper),'Phase-C static step helper no longer fits old ALKU RAM area')

# Phase-C synchronized N-1 delta renderer in the same high-VRAM GRAPHIC2 layout
# later proven by TECHNO doit1/doit2.  Each record is applied to the hidden name
# table, R#2 flips, then the same record is replayed to the old table.  Both pages
# therefore hold N before frame N+1 is accepted.
cd=A(D_HELP_RAM); Z=cd.e
cd.jp('draw')
assert cd.pc==PRESENT_SLOT
cd.label('presentc')
Z(0xF3); cd.ldam(DRAWP); Z(0xB7,0x3E,0x26); cd.jr('pc_set','z'); Z(0x3E,0x27)
cd.label('pc_set'); Z(0xD3,0x99,0x3E,0x82,0xD3,0x99)
cd.ldhm(D_PRESENT_COUNT); Z(0x23); cd.ldmh(D_PRESENT_COUNT)
cd.ldam(DRAWP); Z(0xEE,1); cd.ldma(DRAWP); cd.call('sync')
cd.ldam(DRAWP); Z(0xEE,1); cd.ldma(DRAWP); Z(0xC9)
cd.label('setabs2'); Z(0x3E,2,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
cd.label('map'); Z(0x3E,(C_DATA_FIRST>>8)&0x0F,0x32,0x01,0x68); cd.ldam(D_ACTIVE_LO); Z(0x32,0x00,0x68,0xC9)
cd.label('restore'); Z(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0xC9)
cd.label('apply')
Z(0xF3); cd.call('map'); Z(0x7E,0x23); cd.ldma(D_FLAGS); Z(0xE6,1); cd.jp('raw','nz')
Z(0x7E,0x23); cd.ldma(D_RUNS); Z(0xB7); cd.jp('apply_finish','z')
cd.label('span')
Z(0x5E,0x23,0x56,0x23,0x7A,0xCB,0x3F,0xCB,0x3F,0x3C,0x47,0x7A,0xE6,3,0x4F)
Z(0xE5); cd.ldam(DRAWP); Z(0xB7,0x3E,0x18); cd.jr('span_base','z'); Z(0x3E,0x1C)
cd.label('span_base'); Z(0x81,0x67,0x6B); cd.call('setabs2'); Z(0xE1,0x0E,0x98,0xED,0xB3)
cd.ldam(D_RUNS); Z(0x3D); cd.ldma(D_RUNS); cd.jr('span','nz'); cd.jp('apply_finish')
cd.label('raw')
cd.ldam(DRAWP); Z(0xB7,0x3E,0x18); cd.jr('raw_base','z'); Z(0x3E,0x1C)
cd.label('raw_base'); cd.ldma(D_RUNS); Z(0x06,3)
cd.label('raw_loop')
Z(0xC5,0xE5); cd.ldam(D_RUNS); Z(0x67,0x2E,0); cd.call('setabs2'); Z(0xE1,0x06,0,0x0E,0x98,0xED,0xB3,0xC1,0x05); cd.jr('raw_done','z')
cd.ldam(D_RUNS); Z(0x3C); cd.ldma(D_RUNS); cd.jr('raw_loop')
cd.label('raw_done')
cd.label('apply_finish'); cd.call('restore'); Z(0xC9)
cd.label('draw')
cd.ldam(D_SRC_LO); cd.ldma(D_REC_LO); cd.ldma(D_ACTIVE_LO); cd.ldhm(D_SRC_PTR); cd.ldmh(D_REC_PTR); cd.call('apply'); cd.ldmh(D_SRC_PTR)
cd.ldam(D_FLAGS); Z(0xE6,0x80); cd.jr('draw_done','z'); cd.ldam(D_SRC_LO); Z(0x3C); cd.ldma(D_SRC_LO); Z(0x21,0x00,0x60); cd.ldmh(D_SRC_PTR)
cd.label('draw_done'); Z(0xC9)
cd.label('sync'); cd.ldam(D_REC_LO); cd.ldma(D_ACTIVE_LO); cd.ldhm(D_REC_PTR); cd.call('apply'); Z(0xC9)
c_delta_helper=cd.done()
assert D_HELP_RAM+len(c_delta_helper)<=D_LAST, (len(c_delta_helper),hex(D_HELP_RAM+len(c_delta_helper)),hex(D_LAST),'Phase-C delta helper/state overlap')

# Phase-D GRAPHIC1 setup + steady-state name-table renderer.
#
# Static patterns live in the controller ROM bank itself.  Initialisation is one
# short DI section: 2048 pattern bytes + 768 blank-name bytes + 32 colour bytes.
# No mapper switch and no interrupt window occurs inside it.  The whole section
# is shorter than one 52 Hz music tick on a standard Z80, so the pending audio
# interrupt is serviced immediately after normal execution resumes.

di=A(D_HELP_RAM); Q=di.e
di.jp('init')
assert di.pc==PRESENT_SLOT
di.jp(SHOWPAGE)
# A=value, C=VDP register.
di.label('wrreg'); Q(0xD3,0x99,0x79,0xF6,0x80,0xD3,0x99,0xC9)
# HL=lower-16K VRAM address, write mode.
di.label('setabs0'); Q(0xAF,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)

di.label('init')
Q(0xF3)
# Hide old SCREEN5 picture first; IE0 remains enabled, only BL is cleared.
Q(0x3E,0x23,0x0E,1); di.call('wrreg')
# Pattern generator $0000: map the dedicated static dictionary bank and copy
# eight 256-byte blocks under the same short DI section.
Q(0x21,0,0); di.call('setabs0')
Q(0x3E,(D_PATTERN_BANK>>8)&0x0F,0x32,0x01,0x68,0x3E,D_PATTERN_BANK&0xFF,0x32,0x00,0x68)
Q(0x21,0x00,0x60,0x0E,0x98)
for _ in range(8): Q(0x06,0,0xED,0xB3)
# Restore controller before reading the embedded zero/color helpers.
Q(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68)
# Initial visible name table $1C00: three copies of the same 256-byte zero block.
Q(0x21,0x00,0x1C); di.call('setabs0'); di.ldhm(D_OFF); Q(0x0E,0x98)
for _ in range(3):
    di.ldhm(D_OFF); Q(0x06,0,0xED,0xB3)
# GRAPHIC1 colour table $2000: 32 bytes of $F0.
Q(0x21,0x00,0x20); di.call('setabs0'); di.ldhm(D_LEN); Q(0x06,32,0x0E,0x98,0xED,0xB3)
# GRAPHIC1 / SCREEN1 mode. R0=0, M1=M2=0 in R1.  Pattern base $0000,
# colour table $2000, initial name table $1C00.
Q(0xAF,0x0E,0); di.call('wrreg')
Q(0x3E,0x23,0x0E,1); di.call('wrreg')
Q(0x3E,0x07,0x0E,2); di.call('wrreg')
Q(0x3E,0x80,0x0E,3); di.call('wrreg')
Q(0xAF,0x0E,4); di.call('wrreg')
Q(0xAF,0x0E,7); di.call('wrreg')
Q(0x3E,0x2A,0x0E,8); di.call('wrreg')
Q(0xAF,0x0E,9); di.call('wrreg')
Q(0xAF,0x0E,10); di.call('wrreg')
Q(0xAF,0x0E,14); di.call('wrreg')
Q(0xAF,0x0E,25); di.call('wrreg')
Q(0xAF); di.ldma(DRAWP); di.ldma(D_PRESENT_COUNT); di.ldma(D_PRESENT_COUNT+1)
Q(0x3E,0x63,0x0E,1); di.call('wrreg')
Q(0xC9)
d_init_helper=di.done()
assert len(d_init_helper)<=0x1AE, (len(d_init_helper),'Phase-D init helper too large')

# Steady-state HARD tunnel renderer: synchronized N-1 delta transport.
#
# Each compressed record is applied once to the hidden name table by the normal
# renderer. At presentation the RAM hook flips R#2, then immediately replays the
# same record into the now-hidden old page before returning. The two applications
# are separated by the actual display flip, not by another main-loop/tick pass.
# Both tables hold frame N before N+1 is rendered, so ROM stores N-1->N once.
# Each individual application is atomic and bounded by the accepted 768-byte
# full-table upload; there is no contiguous doubled ~9 ms DI block.
dh=A(D_HELP_RAM); Z=dh.e
dh.jp('draw')
assert dh.pc==PRESENT_SLOT
dh.label('present1')
# Present freshly rendered DRAWP. The resident high hook toggles DRAWP only
# after this routine returns.
Z(0xF3); dh.ldam(DRAWP); Z(0xB7,0x3E,0x06); dh.jr('p1_set','z'); Z(0x3E,0x07)
dh.label('p1_set'); Z(0xD3,0x99,0x3E,0x82,0xD3,0x99)
dh.ldhm(D_PRESENT_COUNT); Z(0x23); dh.ldmh(D_PRESENT_COUNT)
# R#2 has flipped, so the other table is now hidden. Temporarily invert DRAWP,
# replay the same record there, then restore DRAWP. The resident XOR afterward
# selects that synchronized hidden page as the target for frame N+1.
dh.ldam(DRAWP); Z(0xEE,1); dh.ldma(DRAWP)
dh.call('sync')
dh.ldam(DRAWP); Z(0xEE,1); dh.ldma(DRAWP)
Z(0xC9)

# Lower-16K VRAM absolute write address.
dh.label('setabs0'); Z(0xAF,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
# Map/restore helpers.  The decoder itself executes from RAM.  We intentionally
# keep each *single page application* atomic like the accepted v2.47 renderer;
# the replay happens only on a later render pass after the actual R#2 flip, so
# there is never one doubled ~9 ms DI block.
dh.label('map'); Z(0x3E,(D_DATA_FIRST>>8)&0x0F,0x32,0x01,0x68); dh.ldam(D_ACTIVE_LO); Z(0x32,0x00,0x68,0xC9)
dh.label('restore'); Z(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0xC9)

# Apply one record. Entry: HL=record pointer, D_ACTIVE_LO=physical low bank.
# Exit: controller mapped, DI, HL=end-of-record, D_FLAGS=record flags.
dh.label('apply')
Z(0xF3); dh.call('map')
Z(0x7E,0x23); dh.ldma(D_FLAGS); Z(0xE6,1); dh.jp('raw','nz')
Z(0x7E,0x23); dh.ldma(D_RUNS); Z(0xB7); dh.jp('apply_finish','z')
dh.label('span')
# DE=packed header. B=len=(D>>2)+1, C=offset high two bits.
Z(0x5E,0x23,0x56,0x23,0x7A,0xCB,0x3F,0xCB,0x3F,0x3C,0x47,0x7A,0xE6,3,0x4F)
# Source pointer is stacked while we program VRAM base + offset.
Z(0xE5); dh.ldam(DRAWP); Z(0xB7,0x3E,0x18); dh.jr('span_base','z'); Z(0x3E,0x1C)
dh.label('span_base'); Z(0x81,0x67,0x6B); dh.call('setabs0'); Z(0xE1,0x0E,0x98,0xED,0xB3)
dh.ldam(D_RUNS); Z(0x3D); dh.ldma(D_RUNS); dh.jr('span','nz'); dh.jp('apply_finish')

# Raw fallback: exactly the old 768-byte traffic volume, split only logically
# into three 256-byte OTIRs.  Interrupts remain disabled across this one page
# application, matching the proven maximum IRQ latency of v2.47/v2.49C.
dh.label('raw')
dh.ldam(DRAWP); Z(0xB7,0x3E,0x18); dh.jr('raw_base','z'); Z(0x3E,0x1C)
dh.label('raw_base'); dh.ldma(D_RUNS); Z(0x06,3)
dh.label('raw_loop')
Z(0xC5,0xE5); dh.ldam(D_RUNS); Z(0x67,0x2E,0); dh.call('setabs0'); Z(0xE1,0x06,0,0x0E,0x98,0xED,0xB3,0xC1,0x05); dh.jr('raw_done','z')
dh.ldam(D_RUNS); Z(0x3C); dh.ldma(D_RUNS); dh.jr('raw_loop')
dh.label('raw_done')

dh.label('apply_finish'); dh.call('restore'); Z(0xC9)

# New source record: save start for replay, apply to hidden page, and advance the
# variable-length sequential stream according to bit7 of the record flags.
dh.label('draw')
dh.ldam(D_SRC_LO); dh.ldma(D_REC_LO); dh.ldma(D_ACTIVE_LO)
dh.ldhm(D_SRC_PTR); dh.ldmh(D_REC_PTR); dh.call('apply'); dh.ldmh(D_SRC_PTR)
dh.ldam(D_FLAGS); Z(0xE6,0x80); dh.jr('draw_done','z')
dh.ldam(D_SRC_LO); Z(0x3C); dh.ldma(D_SRC_LO); Z(0x21,0x00,0x60); dh.ldmh(D_SRC_PTR)
dh.label('draw_done'); Z(0xC9)

# Replay the last record into the page made hidden by the R#2 flip above.
dh.label('sync')
dh.ldam(D_REC_LO); dh.ldma(D_ACTIVE_LO); dh.ldhm(D_REC_PTR); dh.call('apply'); Z(0xC9)
d_helper=dh.done()
D_SYNC_ENTRY=dh.lab['sync']
assert D_HELP_RAM+len(d_helper)<=D_LAST, (len(d_helper),hex(D_HELP_RAM+len(d_helper)),hex(D_LAST),'Phase-D delta helper/state overlap')

# Phase-F v0.42 continuous exact-frame transport.  Logical frames remain the
# exact original 768-byte name tables.  Unlike the preload copier, this helper
# keeps the complete frame copy atomic (DI across all 768 bytes), exactly like
# v0.41.  The only extra work is a mapper-low update when one 256-byte OTIR lands
# exactly on $8000; 768-byte frame starts are always 256-byte aligned.
fh=A(D_HELP_RAM); U=fh.e
fh.jp('draw')
assert fh.pc==PRESENT_SLOT
fh.label('present1')
U(0xF3); fh.ldam(DRAWP); U(0xB7,0x3E,0x06); fh.jr('p1_set','z'); U(0x3E,0x07)
fh.label('p1_set'); U(0xD3,0x99,0x3E,0x82,0xD3,0x99)
fh.ldhm(D_PRESENT_COUNT); U(0x23); fh.ldmh(D_PRESENT_COUNT); U(0xC9)
fh.label('setabs0'); U(0xAF,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
# After each 256-byte OTIR, advance to the next physical bank only at $8000.
# The mapper high selector remains 3 for all Phase-F frame banks.
fh.label('bump256')
U(0x7C,0xFE,0x80,0xC0,0x26,0x60)
fh.ldam(D_SRC_LO); U(0x3C); fh.ldma(D_SRC_LO); U(0x32,0x00,0x68,0xC9)
fh.label('draw')
U(0xF3)
# Program hidden SCREEN2 name table while controller ROM is still visible.
fh.ldam(DRAWP); U(0xB7,0x21,0x00,0x18); fh.jr('draw_addr','z'); U(0x21,0x00,0x1C)
fh.label('draw_addr'); fh.call('setabs0')
# Map continuous source stream and copy exactly 3 x 256 bytes.
U(0x3E,3,0x32,0x01,0x68); fh.ldam(D_SRC_LO); U(0x32,0x00,0x68); fh.ldhm(D_SRC_PTR); U(0x0E,0x98)
for _ in range(3): U(0x06,0,0xED,0xB3); fh.call('bump256')
fh.ldmh(D_SRC_PTR)
# Restore controller mapper; leave interrupt state identical to the historical
# atomic helper (no EI here).
U(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0xC9)
f_name_helper=fh.done()
assert D_HELP_RAM+len(f_name_helper)<=F_COPY_RAM, (len(f_name_helper),hex(D_HELP_RAM+len(f_name_helper)),hex(F_COPY_RAM))

# Phase-E RAM helper.  Entry 0 copies one <=96-byte chunk of the static SCREEN5
# page; entry +3 uploads one 32-byte palette state.  The helper always restores
# the controller mapper and preserves the caller's DI state. The fixed main loop
# restores R#15 before it re-enables IRQs, preventing MSX2 VBlank/status storms.
eh=A(E_HELP_RAM); R=eh.e
eh.jp('copy')
eh.jp('palette')

# Copy one source chunk.  Source banks are exactly 8 KiB each; 85x96+32 bytes
# per bank avoids crossing the mapper boundary inside OTIR.
eh.label('copy')
eh.ldam(E_DONE); R(0xB7,0xC0)  # RET NZ
# B = min(96, $8000-source_ptr).
eh.ldhm(E_SRC_PTR); R(0x7C,0xFE,0x7F); eh.jr('len96','nz')
R(0x7D,0xFE,0xE0); eh.jr('len96','c'); R(0x06,32); eh.jr('len_ready')
eh.label('len96'); R(0x06,96)
eh.label('len_ready')
# Keep chunk length in DE while interrupts are disabled.
R(0x58,0x16,0,0xF3)  # LD E,B / LD D,0 / DI
# Map static-image source bank.
R(0x3E,(E_IMAGE_FIRST>>8)&0x0F,0x32,0x01,0x68)
eh.ldam(E_SRC_LO); R(0x32,0x00,0x68)
# Program R#14 and CPU VRAM write address.
eh.ldam(E_VR14); R(0xD3,0x99,0x3E,0x8E,0xD3,0x99)
eh.ldhm(E_VRADDR); R(0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99)
# Stream source bytes.
eh.ldhm(E_SRC_PTR); R(0x0E,0x98,0xED,0xB3); eh.ldmh(E_SRC_PTR)
# Advance VRAM address by chunk length; carry at $4000 increments R#14.
eh.ldhm(E_VRADDR); R(0x19,0x7C,0xFE,0x40); eh.jr('dest_ok','nz')
R(0x21,0,0); eh.ldam(E_VR14); R(0x3C); eh.ldma(E_VR14)
eh.label('dest_ok'); eh.ldmh(E_VRADDR)
# Mapper bank boundary: $8000 -> next 8 KiB source bank, reset pointer $6000.
eh.ldhm(E_SRC_PTR); R(0x7C,0xFE,0x80); eh.jr('src_ok','nz')
R(0x21,0x00,0x60); eh.ldmh(E_SRC_PTR)
eh.ldam(E_SRC_LO); R(0x3C); eh.ldma(E_SRC_LO)
eh.ldam(E_PRE_BANK); R(0x3C); eh.ldma(E_PRE_BANK); R(0xFE,E_IMAGE_BANKS); eh.jr('src_ok','c')
R(0x3E,1); eh.ldma(E_DONE)
eh.label('src_ok')
# Restore controller mapping; do not re-open IRQs inside the scene helper.
R(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0x00,0x00,0xC9)

# A = palette frame index (0..190).  32-byte table entries fit in one bank.
eh.label('palette')
R(0x6F,0x26,0)  # L=A,H=0
for _ in range(5): R(0x29)  # *32
R(0x11,0x00,0x60,0x19,0xF3)
R(0x3E,(E_PAL_BANK>>8)&0x0F,0x32,0x01,0x68,0x3E,E_PAL_BANK&0xFF,0x32,0x00,0x68)
# R#16 = palette index 0, then write all 16 colours.
R(0xAF,0xD3,0x99,0x3E,0x90,0xD3,0x99,0x06,32,0x0E,0x9A,0xED,0xB3)
R(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0x00,0x00,0xC9)
e_helper=eh.done()
assert E_HELP_RAM+len(e_helper)<=F_COPY_RAM, (len(e_helper),hex(E_HELP_RAM+len(e_helper)),hex(F_COPY_RAM),'Phase-E helper overlaps Phase-F copier')

# Phase-F static-table copier primitive.  All state/VRAM-address arithmetic stays
# in the resident controller.  This tiny RAM routine only switches the NEO-8
# mapper, performs one <=96-byte OTIR, restores the controller bank and preserves the caller's DI state. It is installed after the tunnel, beside the Phase-E helper.
fc=A(F_COPY_RAM); W=fc.e
fc.label('copy')
W(0xF3)  # DI
W(0x3E,(F_STATIC_FIRST>>8)&0x0F,0x32,0x01,0x68)
fc.ldam(F_SRC_LO); W(0x32,0x00,0x68)
W(0x0E,0x98,0xED,0xB3)  # C=98h / OTIR, HL advances, B->0
W(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0x00,0xC9)  # preserve caller DI
f_copy_helper=fc.done()
assert F_COPY_RAM+len(f_copy_helper)<=D_LAST, (len(f_copy_helper),hex(F_COPY_RAM+len(f_copy_helper)),hex(D_LAST))
assert D_HELP_RAM+len(d_helper)<=D_E_COPY_RAM, (hex(D_HELP_RAM+len(d_helper)),hex(D_E_COPY_RAM))
assert D_E_COPY_RAM+len(f_copy_helper)<=D_LAST, (hex(D_E_COPY_RAM+len(f_copy_helper)),hex(D_LAST))

# Phase-G high-VRAM GRAPHIC2 renderer.  It is copied over the Phase-F helper
# only when the four-bar bridge hands off.  Pattern/color tables were preloaded
# invisibly at VRAM $8000-$B7FF; each frame is still only one 768-byte name table.
gh=A(D_HELP_RAM); V=gh.e
gh.jp('draw')
assert gh.pc==PRESENT_SLOT
gh.label('presentg')
V(0xF3); gh.ldam(DRAWP); V(0xB7,0x3E,0x26); gh.jr('pg_set','z'); V(0x3E,0x27)
gh.label('pg_set'); V(0xD3,0x99,0x3E,0x82,0xD3,0x99)
gh.ldhm(D_PRESENT_COUNT); V(0x23); gh.ldmh(D_PRESENT_COUNT); V(0xC9)
# HL = address inside the selected 16K high-VRAM window; R#14=2 selects $8000+.
gh.label('setabs2'); V(0x3E,2,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
gh.label('draw')
V(0xF3)
gh.ldam(D_SRC_HI); V(0x32,0x01,0x68); gh.ldam(D_SRC_LO); V(0x32,0x00,0x68); gh.ldhm(D_SRC_PTR)
V(0xE5); gh.ldam(DRAWP); V(0xB7,0x21,0x00,0x18); gh.jr('gdraw_addr','z'); V(0x21,0x00,0x1C)
gh.label('gdraw_addr'); gh.call('setabs2'); V(0xE1,0x0E,0x98)
for _ in range(3): V(0x06,0,0xED,0xB3)
V(0x3E,1,0x32,0x01,0x68,0x3E,CTRL_LOW,0x32,0x00,0x68,0xC9)
g_helper=gh.done()
assert D_HELP_RAM+len(g_helper)<=D_LAST, (len(g_helper),hex(D_HELP_RAM+len(g_helper)),hex(D_LAST),'Phase-G helper/state overlap')

# Phase-J helpers. doit3 continues using the established high GRAPHIC2 tables.
# During its first 18 ticks a second dictionary + frame0 is preloaded into the
# low GRAPHIC2 tables, completely invisible. At TROLL_START the draw/present
# helper is atomically replaced by the low-table variant; no SCREEN5 mode switch
# or two-page V9958 scroll is needed.
jh=A(D_HELP_RAM); K=jh.e
jh.jp('draw')
assert jh.pc==PRESENT_SLOT
jh.label('presentj')
K(0xF3); jh.ldam(DRAWP); K(0xB7,0x3E,0x26); jh.jr('pj_set','z'); K(0x3E,0x27)
jh.label('pj_set'); K(0xD3,0x99,0x3E,0x82,0xD3,0x99)
jh.ldhm(D_PRESENT_COUNT); K(0x23); jh.ldmh(D_PRESENT_COUNT); K(0xC9)
jh.label('setabs2'); K(0x3E,2,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
jh.label('draw')
K(0xF3); jh.ldam(D_SRC_HI); K(0x32,0x01,0x68); jh.ldam(D_SRC_LO); K(0x32,0x00,0x68); jh.ldhm(D_SRC_PTR)
K(0xE5); jh.ldam(DRAWP); K(0xB7,0x21,0x00,0x18); jh.jr('jd_addr','z'); K(0x21,0x00,0x1C)
jh.label('jd_addr'); jh.call('setabs2'); K(0xE1,0x0E,0x98)
for _ in range(3): K(0x06,0,0xED,0xB3)
K(0xAF,0x32,0x01,0x68,0x3E,J_CTRL_LOW,0x32,0x00,0x68,0xC9)
j_helper=jh.done(); assert D_HELP_RAM+len(j_helper)<=D_LAST

# Low-GRAPHIC2 TROLL helper, installed over j_helper at the handoff.
th=A(D_HELP_RAM); K=th.e
th.jp('draw')
assert th.pc==PRESENT_SLOT
th.label('presentt')
K(0xF3); th.ldam(DRAWP); K(0xB7,0x3E,0x26); th.jr('pt_set','z'); K(0x3E,0x27)
th.label('pt_set'); K(0xD3,0x99,0x3E,0x82,0xD3,0x99)
th.ldhm(D_PRESENT_COUNT); K(0x23); th.ldmh(D_PRESENT_COUNT); K(0xC9)
th.label('setabs2'); K(0x3E,2,0xD3,0x99,0x3E,0x8E,0xD3,0x99,0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xC9)
th.label('draw')
K(0xF3); th.ldam(D_SRC_HI); K(0x32,0x01,0x68); th.ldam(D_SRC_LO); K(0x32,0x00,0x68); th.ldhm(D_SRC_PTR)
K(0xE5); th.ldam(DRAWP); K(0xB7,0x21,0x00,0x18); th.jr('td_addr','z'); K(0x21,0x00,0x1C)
th.label('td_addr'); th.call('setabs2'); K(0xE1,0x0E,0x98)
for _ in range(3): K(0x06,0,0xED,0xB3)
K(0xAF,0x32,0x01,0x68,0x3E,J_CTRL_LOW,0x32,0x00,0x68,0xC9)
t_helper=th.done(); assert D_HELP_RAM+len(t_helper)<=D_LAST

# Atomic 768-byte generic ROM->low-VRAM copier for the 18 TROLL preload chunks.
# The controller opens an IRQ window before calling it, so the two 768-byte
# transfers in a doit3 tick are never one contiguous interrupt blackout.
jc=A(D_E_COPY_RAM); K=jc.e
K(0xF3); jc.ldam(D_SRC_HI); K(0x32,0x01,0x68); jc.ldam(D_SRC_LO); K(0x32,0x00,0x68); jc.ldhm(D_SRC_PTR)
K(0xE5,0x3E,2,0xD3,0x99,0x3E,0x8E,0xD3,0x99); jc.ldhm(J_VRADDR)
K(0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xE1,0x0E,0x98)
for _ in range(3): K(0x06,0,0xED,0xB3)
K(0xAF,0x32,0x01,0x68,0x3E,J_CTRL_LOW,0x32,0x00,0x68,0xC9)
j_copy_helper=jc.done(); assert D_E_COPY_RAM+len(j_copy_helper)<=D_LAST

# Secondary Phase-J controller in free NEO-8 bank 20.
j=A(0x6000); K=j.e
j.label('entry')
j.ldam(J_STATE); K(0xB7); j.jr('running','nz')
# Install doit3 present/draw helper and preload copier. Keep current high-G2 mode.
K(0xF3,0x21); j.absfix('jhelper_blob'); K(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(j_helper)&255,len(j_helper)>>8,0xED,0xB0)
K(0x21); j.absfix('copy_blob'); K(0x11,D_E_COPY_RAM&255,D_E_COPY_RAM>>8,0x01,len(j_copy_helper)&255,len(j_copy_helper)>>8,0xED,0xB0)
K(0x21,0xFF,0xFF); j.ldmh(D_LAST); j.ldmh(J_TLAST); K(0xAF); j.ldma(J_PRE); j.ldma(D_PRESENT_COUNT); j.ldma(D_PRESENT_COUNT+1)
K(0x3E,15); j.ldma(J_LASTPAL); K(0x3E,1); j.ldma(J_STATE); K(0x00)  # preserve caller DI
j.label('running')
# Handoff is driven only by the MUSIC1 absolute tick.
j.ldhm(S_TICK); K(0x11,TROLL_START&255,TROLL_START>>8,0xB7,0xED,0x52); j.jp('troll','nc')
# Strict sequential doit3: one source-derived 768-byte name table per MUSIC1 tick.
j.ldam(S_PAM_READY); K(0xB7,0xC0)
j.ldhm(D_LAST); K(0x23); j.ldmh(D_DES); K(0x11,JN&255,JN>>8,0xB7,0xED,0x52); j.jr('hold','nc')
j.ldhm(D_DES); K(0x11,PHASEJ_START&255,PHASEJ_START>>8,0x19,0xEB); j.ldhm(S_TICK); K(0xB7,0xED,0x52,0xD8)
# Continue the source TECHNO palette cadence.
j.ldhm(D_DES); K(0x11); j.absfix('palmap'); K(0x19,0x7E,0x47); j.ldam(J_LASTPAL); K(0xB8); j.jr('jpal_done','z')
K(0x78); j.ldma(J_LASTPAL); K(0x6F,0x26,0)
for _ in range(5): K(0x29)
K(0x11); j.absfix('flash_pals'); K(0x19); j.call('setpal')
j.label('jpal_done')
# frame10 transport in reclaimed selector-2 banks 582..633.
j.ldhm(D_DES); K(0x4F,0x06,0,0x11,10,0)
j.label('jf10_loop'); K(0xAF,0xED,0x52); j.jr('jf10_done','c'); K(0x04); j.jr('jf10_loop')
j.label('jf10_done'); K(0x19,0x78,0xC6,J_FRAME_FIRST&255); j.ldma(D_SRC_LO); K(0x3E,(J_FRAME_FIRST>>8)&15); j.ldma(D_SRC_HI)
K(0x7D,0x87,0x85,0xC6,0x60,0x67,0x2E,0); j.ldmh(D_SRC_PTR)
j.call(D_HELP_RAM); j.ldhm(D_DES); j.ldmh(D_LAST); K(0x3E,1); j.ldma(S_PAM_READY)
# Do not overwrite the shared high-G2 dictionary while doit3 is visible.
# TROLL is preloaded into the same proven high-VRAM tables only after the final
# doit3 frame has left the screen.
j.label('jret'); K(0xC9)
j.label('hold')
# First hold pass: blank the display before replacing the high dictionary.
j.ldam(J_PRE); K(0xB7); j.jr('hold_preload','nz')
K(0x3E,0x23,0x0E,1); j.call('wrreg')
# Also force the current palette black so no host/VDP transition can expose
# partially replaced pattern data.
K(0x21); j.absfix('blackpal'); j.call('setpal')
j.label('hold_preload')
# The main render dispatcher may run more than once within one MUSIC1 tick.
# Gate the expensive 768-byte preload by the absolute music tick so at most one
# chunk is copied per tick and MoonSound never sees an 18-chunk blackout.
j.ldhm(S_TICK); K(0xEB); j.ldhm(J_TLAST); K(0xB7,0xED,0x52); j.jr('hold_done','z')
K(0xEB); j.ldmh(J_TLAST)
j.ldam(J_PRE); K(0xFE,18); j.jr('hold_done','nc')
j.call('preload')
j.label('hold_done'); K(0xC9)

# J_PRE chunks: 0..7 patterns $8000, 8..15 colours $A000, 16/17 frame0
# into high name pages $9800/$9C00 (R14=2 during CPU upload). Source is packed ten chunks per mapper bank.
j.label('preload'); j.ldam(J_PRE); K(0x47)
# source quotient/remainder by ten
K(0x6F,0x26,0,0x06,0,0x11,10,0)
j.label('pf10_loop'); K(0xAF,0xED,0x52); j.jr('pf10_done','c'); K(0x04); j.jr('pf10_loop')
j.label('pf10_done'); K(0x19,0x78,0xC6,T_STATIC_FIRST&255); j.ldma(D_SRC_LO); K(0x3E,(T_STATIC_FIRST>>8)&15); j.ldma(D_SRC_HI)
K(0x7D,0x87,0x85,0xC6,0x60,0x67,0x2E,0); j.ldmh(D_SRC_PTR)
# Reload original chunk index; B was reused as the /10 quotient above.
j.ldam(J_PRE); K(0x47,0xFE,8); j.jr('pre_col','nc')
# pattern: H = 3*index, L=0
K(0x87,0x80,0x67,0x2E,0); j.jr('pre_dst')
j.label('pre_col'); K(0xFE,16); j.jr('pre_names','nc')
K(0xD6,8,0x47,0x87,0x80,0xC6,0x20,0x67,0x2E,0); j.jr('pre_dst')
j.label('pre_names'); K(0xFE,16,0x21,0x00,0x18); j.jr('pre_dst','z'); K(0x21,0x00,0x1C)
j.label('pre_dst'); j.ldmh(J_VRADDR); j.call(D_E_COPY_RAM)
j.ldam(J_PRE); K(0x3C); j.ldma(J_PRE); K(0x00,0xC9)  # preserve caller DI

j.label('troll')
# One-time high-GRAPHIC2 TROLL handoff. The same proven VRAM region used by
# doit1/2/3 has been replaced while the display was off; both name tables already
# hold TROLL frame0, so the display can be enabled without a mode/page glitch.
j.ldam(J_STATE); K(0xFE,2); j.jr('troll_run','z')
# If an abnormal entry skipped preload, hold until all 18 chunks are resident.
j.ldam(J_PRE); K(0xFE,18); j.jp('troll_wait','c')
K(0xF3,0x21); j.absfix('thelper_blob'); K(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(t_helper)&255,len(t_helper)>>8,0xED,0xB0)
K(0xAF); j.ldma(S_PAM_READY); j.ldma(DRAWP); K(0x21,0xFF,0xFF); j.ldmh(D_LAST)
# Keep the already-proven upper GRAPHIC2 layout: names $9800/$9C00,
# patterns $8000-$97FF, colours $A000-$B7FF. Begin on name1 while DRAWP=0
# means name0 is the first hidden draw target.
K(0x3E,0x23,0x0E,1); j.call('wrreg'); K(0x3E,0x02,0x0E,0); j.call('wrreg')
K(0x3E,0x27,0x0E,2); j.call('wrreg'); K(0x3E,0xFF,0x0E,3); j.call('wrreg'); K(0x3E,0x13,0x0E,4); j.call('wrreg')
K(0xAF,0x0E,7); j.call('wrreg'); K(0x3E,0x2A,0x0E,8); j.call('wrreg'); K(0xAF,0x0E,9); j.call('wrreg'); K(0x3E,0x02,0x0E,10); j.call('wrreg'); K(0xAF,0x0E,14); j.call('wrreg')
K(0x21); j.absfix('tpal'); j.call('setpal'); K(0x3E,0x63,0x0E,1); j.call('wrreg'); K(0x3E,2); j.ldma(J_STATE); K(0x00)  # preserve caller DI
j.label('troll_run')
j.ldam(S_PAM_READY); K(0xB7,0xC0)
# Sequential frame index and absolute MUSIC1 gate preserve the exact handoff.
j.ldhm(D_LAST); K(0x23); j.ldmh(D_DES); K(0x11,TN&255,TN>>8,0xB7,0xED,0x52); j.jr('troll_hold','nc')
j.ldhm(D_DES); K(0x11,TROLL_START&255,TROLL_START>>8,0x19,0xEB); j.ldhm(S_TICK); K(0xB7,0xED,0x52,0xD8)
# Impact starts at frame40. Apply the original bright->base palette decay.
j.ldhm(D_DES); K(0x11,40,0,0xB7,0xED,0x52); j.jr('tpal_done','c')
# HL = ripple index; cap palette state through a 37-byte map.
K(0x11); j.absfix('ripple_palmap'); K(0x19,0x7E,0x6F,0x26,0)
for _ in range(5): K(0x29)
K(0x11); j.absfix('tflash'); K(0x19); j.call('setpal')
j.label('tpal_done')
# TROLL frame10 transport in banks636..643, selector2.
j.ldhm(D_DES); K(0x4F,0x06,0,0x11,10,0)
j.label('tf10_loop'); K(0xAF,0xED,0x52); j.jr('tf10_done','c'); K(0x04); j.jr('tf10_loop')
j.label('tf10_done'); K(0x19,0x78,0xC6,T_FRAME_FIRST&255); j.ldma(D_SRC_LO); K(0x3E,(T_FRAME_FIRST>>8)&15); j.ldma(D_SRC_HI)
K(0x7D,0x87,0x85,0xC6,0x60,0x67,0x2E,0); j.ldmh(D_SRC_PTR)
j.call(D_HELP_RAM); j.ldhm(D_DES); j.ldmh(D_LAST); K(0x3E,1); j.ldma(S_PAM_READY); K(0xC9)
j.label('troll_hold'); K(0x21); j.absfix('tpal'); j.call('setpal'); K(0xC9)
j.label('troll_wait'); K(0xC9)

j.label('wrreg'); K(0xD3,0x99,0x79,0xF6,0x80,0xD3,0x99,0xC9)
j.label('setpal'); K(0xAF,0xD3,0x99,0x3E,0x90,0xD3,0x99,0x06,32,0x0E,0x9A,0xED,0xB3,0xC9)
j.label('jhelper_blob'); K(*j_helper)
j.label('thelper_blob'); K(*t_helper)
j.label('copy_blob'); K(*j_copy_helper)
j.label('flash_pals'); K(*GPALS)
j.label('palmap'); K(*bytes(([15-i if i<16 else 0 for i in range(24)]*((JN+23)//24))[:JN]))
j.label('ripple_palmap'); K(*bytes(min(15,int(i*70/52)) for i in range(TREP['ripple_frames'])))
j.label('blackpal'); K(*bytes(32))
j.label('tpal'); K(*TPAL)
j.label('tflash'); K(*TFLASH)
j_control=j.done(); assert len(j_control)<B, len(j_control)

# High-ROM controller, resident only while executing; final jumps enter RAM
# streamer before mapper windows are changed to data banks.
h=A(0x6000); X=h.e
h.label('render')
# The resident present hook CALLs a RAM slot. Until Phase D that slot is a tiny
# JP SHOWPAGE trampoline; the GRAPHIC1 draw helper replaces it with an R#2 flip.
# v0.64: $83 means the Phase-AB static dictionary was preloaded before the
# monster, but $C8F2 still contains the temporary preload helper.  Therefore
# $83 must initialise PRESENT_SLOT just like pre-stage values <3; otherwise
# CALL $C8F5 executes stale helper bytes as code at the first collapse frame.
h.ldam(G_PRELOAD); X(0xFE,0x83); h.jr('present_slot_install','z')
X(0xFE,3); h.jr('present_slot_ready','nc')
h.label('present_slot_install')
X(0x3E,0xC3); h.ldma(PRESENT_SLOT); X(0x21,SHOWPAGE&255,SHOWPAGE>>8); h.ldmh(PRESENT_SLOT+1)
h.label('present_slot_ready')
# v2.50A owns the timeline after doit2. Dispatch through free bank 20.
h.ldhm(S_TICK); X(0x11,PHASEJ_START&255,PHASEJ_START>>8,0xB7,0xED,0x52); h.jp('phasej_tramp','nc')
# v2.49B owns doit2, then v2.49A doit1. These checks must precede Phase F.
h.ldhm(S_TICK); X(0x11,PHASEH_START&255,PHASEH_START>>8,0xB7,0xED,0x52); h.jp('phaseh','nc')
h.ldhm(S_TICK); X(0x11,PHASEG_START&255,PHASEG_START>>8,0xB7,0xED,0x52); h.jp('phaseg','nc')
# Phase F takes over immediately after the source-correct final white frame of
# dointerference2.  Phase E remains active before that.
h.ldhm(S_TICK); X(0x11,PHASEF_START&255,PHASEF_START>>8,0xB7,0xED,0x52); h.jp('phasef','nc')
# Phase E/TECHNO owns the display after the completed HARD tunnel.
h.ldhm(S_TICK); X(0x11,PHASEE_PRELOAD&255,PHASEE_PRELOAD>>8,0xB7,0xED,0x52); h.jp('phasee','nc')
# Phase D/HARD starts after the red GLENZ has reached its black handoff.
h.ldhm(S_TICK); X(0x11,PHASED_START&255,PHASED_START>>8,0xB7,0xED,0x52); h.jp('phased','nc')
# Phase C starts immediately after the first diamond; its static dictionary was
# preloaded invisibly while the settled checkerboard was displayed.
h.ldhm(S_TICK); X(0x11,PHASEC_START&255,PHASEC_START>>8,0xB7,0xED,0x52); h.jp('phasec','nc')
# Unified GRAPHIC2 checkerboard + first diamond.
h.ldhm(S_TICK); X(0x11,PHASEAB_START&255,PHASEAB_START>>8,0xB7,0xED,0x52); h.jp('phaseab','nc')
# Before the existing collapse starts, use the held monster interval only to
# preload the Phase-AB dictionary into the unused upper 64 KiB of VRAM.
h.ldhm(S_TICK); X(0x11,PHASEA_SCHEDULE&255,PHASEA_SCHEDULE>>8,0xB7,0xED,0x52); h.jp('abpre','c')

# ---------------- Phase A collapse only ----------------
h.ldhm(S_TICK); X(0x11,PHASEA_SCHEDULE&255,PHASEA_SCHEDULE>>8,0xB7,0xED,0x52,0xD8)
X(0x7C,0xB7); h.jr('a_hold','nz')
X(0x5D,0x16,0,0x21); h.absfix('tickmap'); X(0x19,0x46); h.jr('a_have')
h.label('a_hold'); X(0x06,9)
h.label('a_have')
h.ldam(G_LAST); X(0xB8,0xC8)
X(0xFE,0xFF); h.jr('a_first','z'); X(0x3C,0xB8); h.jr('a_use','c'); h.jr('a_use','z'); X(0x78); h.jr('a_use')
h.label('a_first'); X(0xAF)
h.label('a_use'); h.ldma(G_LAST)
X(0x6F,0x26,0)
for _ in range(5): X(0x29)
X(0x11); h.absfix('collapse_pals'); X(0x19); h.call('setpal')
h.ldam(G_LAST); X(0x5F,0x16,0,0x21); h.absfix('frame_banks'); X(0x19,0x7E); h.ldma(S_PAM_BANK)
X(0x21,0x00,0x60,0x3E,1); h.jp(hi.lab['stream_start'])

# Static preload before Phase A: visually leaves the held SCREEN5 monster alone.
h.label('abpre')
h.ldam(G_PRELOAD); X(0xFE,0x83,0xC8)
X(0xFE,2); h.jr('abpre_run','nz')
# R#9 is already normalized at pam_done, before MUSIC1/white-monster entry.
# Keep this late AB stage strictly about dictionary transport.
X(0x21); h.absfix('ab_init_blob'); X(0x11,C_HELP_RAM&255,C_HELP_RAM>>8,0x01,len(ab_init_helper)&255,len(ab_init_helper)>>8,0xED,0xB0)
X(0xAF); h.ldma(AB_BLOCK); X(0x3E,0x82); h.ldma(G_PRELOAD)
h.label('abpre_run')
h.ldam(AB_BLOCK); X(0xFE,18); h.jr('abpre_done','nc'); h.call(C_HELP_RAM); X(0xC9)
h.label('abpre_done'); X(0x3E,0x83); h.ldma(G_PRELOAD); X(0xC9)

# ---------------- Phase AB: checkerboard + first diamond ----------------
h.label('phaseab')
h.ldam(G_PRELOAD); X(0xFE,3); h.jr('ab_running','z')
# Defensive: complete static upload if an unusually slow prelude did not finish.
X(0xFE,0x83); h.jr('ab_static_ok','z'); h.call('abpre'); X(0xC9)
h.label('ab_static_ok')
# v0.59: reveal the already-preloaded checkerboard directly with its normal palette.
# The previous 27-frame full-white -> board ramp produced the unwanted full-screen grey interval.
X(0x21); h.absfix('ab_pal'); h.call('setpal'); h.call('screen2_ab')
X(0x21); h.absfix('ab_delta_blob'); X(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(ab_delta_helper)&255,len(ab_delta_helper)>>8,0xED,0xB0)
X(0x21); h.absfix('c_pre_copy_blob'); X(0x11,D_E_COPY_RAM&255,D_E_COPY_RAM>>8,0x01,len(c_pre_copy_helper)&255,len(c_pre_copy_helper)>>8,0xED,0xB0)
X(0x3E,AB_DATA_FIRST&0xFF); h.ldma(D_SRC_LO); X(0x21,0x00,0x60); h.ldmh(D_SRC_PTR)
X(0x21,0xFF,0xFF); h.ldmh(D_LAST); X(0xAF); h.ldma(DRAWP); h.ldma(S_PAM_READY); h.ldma(D_PRESENT_COUNT); h.ldma(D_PRESENT_COUNT+1); h.ldma(C_PRE_BLOCK)
X(0xAF); h.ldma(AB_STATE); X(0x3E,3); h.ldma(G_PRELOAD)
h.label('ab_running')
h.ldam(S_PAM_READY); X(0xB7,0xC0)
h.ldhm(D_LAST); X(0x23); h.ldmh(D_DES); X(0x11,ABN&255,ABN>>8,0xB7,0xED,0x52,0xD0)
h.ldhm(D_DES); X(0x11,PHASEAB_START&255,PHASEAB_START>>8,0x19,0xEB); h.ldhm(S_TICK); X(0xB7,0xED,0x52,0xD8)
# v0.59: no full-screen white/grey palette ramp.  The board is already valid in
# VRAM, so keep its normal palette from the first displayed GRAPHIC2 frame.
h.call(D_HELP_RAM); h.ldhm(D_DES); h.ldmh(D_LAST); X(0x3E,1); h.ldma(S_PAM_READY)
# During the settled board/early diamond, preload one 768-byte red dictionary
# chunk per tick into the lower 64 KiB.  AB itself displays entirely above 64 KiB.
h.ldhm(S_TICK); X(0x11,C_PRELOAD_START&255,C_PRELOAD_START>>8,0xB7,0xED,0x52); h.jr('ab_no_cpre','c'); h.call('cpre_step')
h.label('ab_no_cpre'); X(0xC9)

# 27-tick white -> normal AB palette ramp. D_DES is the frame index.
h.label('ab_fade_step')
h.ldam(D_DES+1); X(0xB7,0xC0)       # RET NZ once frame index exceeds 255
h.ldam(D_DES); X(0xFE,27,0xD0)      # RET NC after the fade is complete
X(0x6F,0x26,0)                       # L=A, H=0
for _ in range(5): X(0x29)           # HL = frame * 32
X(0x11); h.absfix('ab_fade_pals'); X(0x19)
h.call('setpal'); X(0xC9)

# Controller side of the 18-chunk Phase-C preload.
h.label('cpre_step')
h.ldam(C_PRE_BLOCK); X(0xFE,18,0xD0)
X(0x5F,0x16,0,0x62,0x6B,0x29,0x19,0x11); h.absfix('cpre_table'); X(0x19)
X(0x7E); h.ldma(F_SRC_LO); X(0x23,0x4E,0x23,0x66,0x2E,0)
h.ldmh(C_PRE_DST_PTR)       # destination high byte from table, low=0
X(0x61,0x2E,0); h.ldmh(C_PRE_SRC_PTR)  # source high byte preserved in C
h.call(D_E_COPY_RAM)
h.ldam(C_PRE_BLOCK); X(0x3C); h.ldma(C_PRE_BLOCK); X(0xC9)

# ---------------- Phase C: red GLENZ, immediate boundary ----------------
h.label('phasec')
h.ldam(AB_STATE); X(0xFE,1); h.jr('c_running','z')
# C static/name pages must already be complete; if not, hold the final AB frame
# rather than showing an uninitialised page.
h.ldam(C_PRE_BLOCK); X(0xFE,18,0xD8)
X(0x21); h.absfix('c_pal'); h.call('setpal'); h.call('screen2_doit1')
X(0x21); h.absfix('c_delta_blob'); X(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(c_delta_helper)&255,len(c_delta_helper)>>8,0xED,0xB0)
X(0x3E,C_REC1_BANK&0xFF); h.ldma(D_SRC_LO); X(0x21,C_REC1_PTR&0xFF,C_REC1_PTR>>8); h.ldmh(D_SRC_PTR)
X(0x21,0x00,0x00); h.ldmh(D_LAST); X(0xAF); h.ldma(DRAWP); h.ldma(S_PAM_READY); h.ldma(D_PRESENT_COUNT); h.ldma(D_PRESENT_COUNT+1)
X(0x3E,1); h.ldma(AB_STATE)
h.label('c_running')
h.ldam(S_PAM_READY); X(0xB7,0xC0)
h.ldhm(D_LAST); X(0x23); h.ldmh(D_DES); X(0x11,CN&255,CN>>8,0xB7,0xED,0x52,0xD0)
h.ldhm(D_DES); X(0x11,PHASEC_START&255,PHASEC_START>>8,0x19,0xEB); h.ldhm(S_TICK); X(0xB7,0xED,0x52,0xD8)
h.call(D_HELP_RAM); h.ldhm(D_DES); h.ldmh(D_LAST); X(0x3E,1); h.ldma(S_PAM_READY); X(0xC9)

# ---------------- Phase D / HARD dot tunnel ----------------
h.label('phased')
# First entry: install palette, execute the IRQ-friendly GRAPHIC1 initializer,
# then replace it with the much smaller steady-state delta/present helper.
h.ldam(G_PRELOAD); X(0xFE,3); h.jr('d_init_done','nz')
X(0x21); h.absfix('d_pal'); h.call('setpal')
X(0x21); h.absfix('d_init_blob'); X(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(d_init_helper)&255,len(d_init_helper)>>8,0xED,0xB0)
# Zero/color helper blocks are embedded in this controller bank.
X(0x21); h.absfix('d_zero256'); h.ldmh(D_OFF)
X(0x21); h.absfix('d_colors'); h.ldmh(D_LEN)
h.call(di.lab['init'])
X(0x21); h.absfix('d_helper_blob'); X(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(d_helper)&255,len(d_helper)>>8,0xED,0xB0)
# Initialize the compressed stream and the tiny tunnel-time Phase-E preloader.
X(0x21); h.absfix('f_copy_blob'); X(0x11,D_E_COPY_RAM&255,D_E_COPY_RAM>>8,0x01,len(f_copy_helper)&255,len(f_copy_helper)>>8,0xED,0xB0)
X(0x3E,D_DATA_FIRST&0xFF); h.ldma(D_SRC_LO)
X(0x21,0x00,0x60); h.ldmh(D_SRC_PTR)
X(0xAF); h.ldma(E_PRE_BANK); h.ldma(E_DONE); h.ldma(F_PRE_STATE)
X(0x3E,E_IMAGE_FIRST&0xFF); h.ldma(E_SRC_LO)
X(0x21,0x00,0x60); h.ldmh(E_SRC_PTR)
X(0x3E,4); h.ldma(E_VR14); X(0x21,0,0); h.ldmh(E_VRADDR)
X(0x3E,0xFF); h.ldma(E_LASTPAL)
X(0x21,0xFF,0xFF); h.ldmh(D_LAST); X(0x3E,4); h.ldma(G_PRELOAD)
X(0xAF); h.ldma(S_PAM_READY); h.ldma(D_SYNC)
h.label('d_init_done')
# The presentation hook synchronizes the old page immediately after every R#2 flip.
# Do not touch the hidden name table until the previous completed frame was shown.
h.ldam(S_PAM_READY); X(0xB7,0xC0)
# Strict sequential scheduler: candidate = last+1. Every source frame is shown;
# the source pointer is advanced by the variable-length record header itself.
h.ldhm(D_LAST); X(0x23); h.ldmh(D_DES)
X(0x11,DN&255,DN>>8,0xB7,0xED,0x52,0xD0) # RET NC
h.ldhm(D_DES); X(0x11,PHASED_START&255,PHASED_START>>8,0x19,0xEB)
h.ldhm(S_TICK); X(0xB7,0xED,0x52,0xD8) # RET C if not due yet
h.call(D_HELP_RAM)
# Preload one <=96-byte SCREEN5 chunk during each of the final 258 tunnel frames.
h.ldhm(D_DES); X(0x11,503&255,503>>8,0xB7,0xED,0x52); h.jr('d_no_epreload','c')
h.call('d_epre_step')
h.label('d_no_epreload')
h.ldhm(D_DES); h.ldmh(D_LAST); X(0x3E,1); h.ldma(S_PAM_READY); X(0xC9)

# Tunnel-time Phase-E preload step. The 28-byte RAM primitive performs only the
# mapper switch + OTIR; all source/destination state remains here in controller.
h.label('d_epre_step')
h.ldam(E_DONE); X(0xB7,0xC0)
h.ldhm(E_SRC_PTR); X(0x06,96,0x7C,0xFE,0x7F); h.jr('de_len96','nz'); X(0x7D,0xFE,0xE0); h.jr('de_len96','c'); X(0x06,32); h.jr('de_lenready')
h.label('de_len96'); X(0x06,96)
h.label('de_lenready'); X(0x58,0x16,0)
h.ldam(E_VR14); X(0xD3,0x99,0x3E,0x8E,0xD3,0x99)
h.ldhm(E_VRADDR); X(0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99)
h.ldam(E_SRC_LO); h.ldma(F_SRC_LO); h.ldhm(E_SRC_PTR); h.call(D_E_COPY_RAM); h.ldmh(E_SRC_PTR)
h.ldhm(E_VRADDR); X(0x19,0x7C,0xFE,0x40); h.jr('de_destok','nz'); X(0x21,0,0); h.ldam(E_VR14); X(0x3C); h.ldma(E_VR14)
h.label('de_destok'); h.ldmh(E_VRADDR)
h.ldhm(E_SRC_PTR); X(0x7C,0xFE,0x80); h.jr('de_srcok','nz')
X(0x21,0x00,0x60); h.ldmh(E_SRC_PTR); h.ldam(E_SRC_LO); X(0x3C); h.ldma(E_SRC_LO); h.ldam(E_PRE_BANK); X(0x3C); h.ldma(E_PRE_BANK); X(0xFE,E_IMAGE_BANKS); h.jr('de_srcok','c'); X(0x3E,1); h.ldma(E_DONE)
h.label('de_srcok'); X(0xC9)

# ---------------- Phase E / TECHNO dointerference2 ----------------
h.label('phasee')
# The 24 KiB field is already preloaded. Replace the finished tunnel decoder with
# the full Phase-E helper and the later Phase-F copy primitive at the black handoff.
h.ldam(G_PRELOAD); X(0xFE,4); h.jr('e_not_first','nz')
X(0x3E,0x23,0x0E,1); h.call('wrreg')
X(0x21); h.absfix('d_zero256'); h.call('setpal')
X(0xAF); h.ldma(S_PAM_READY)
X(0x21); h.absfix('e_helper_blob'); X(0x11,E_HELP_RAM&255,E_HELP_RAM>>8,0x01,len(e_helper)&255,len(e_helper)>>8,0xED,0xB0)
X(0x21); h.absfix('f_copy_blob'); X(0x11,F_COPY_RAM&255,F_COPY_RAM>>8,0x01,len(f_copy_helper)&255,len(f_copy_helper)>>8,0xED,0xB0)
h.ldam(E_DONE); X(0xB7); h.jr('e_show','nz')
X(0x3E,5); h.ldma(G_PRELOAD); X(0xC9)
h.label('e_show'); h.call('screen5_ring'); X(0x3E,6); h.ldma(G_PRELOAD); X(0xC9)

h.label('e_not_first')
X(0xFE,5); h.jr('e_active','nz')
h.call(E_HELP_RAM); h.ldam(E_DONE); X(0xB7,0xC8)
h.call('screen5_ring'); X(0x3E,6); h.ldma(G_PRELOAD); X(0xC9)

h.label('e_active')
# During the latter half of the simple rings, preload 2.48B's complete GRAPHIC2
# pattern/colour dictionary into invisible lower VRAM.  The star helper is no
# longer needed, so D_HELP_RAM can safely host this temporary copier.
h.ldhm(S_TICK); X(0x11,PHASEF_PREP&255,PHASEF_PREP>>8,0xB7,0xED,0x52); h.jr('e_no_fprep','c')
h.ldam(F_PRE_STATE); X(0xB7); h.jr('e_fprep_active','nz')
X(0x3E,1); h.ldma(F_PRE_STATE); X(0xAF); h.ldma(F_PRE_BANK)
X(0x3E,F_STATIC_FIRST&0xFF); h.ldma(F_SRC_LO); X(0x21,0x00,0x60); h.ldmh(F_SRC_PTR); X(0x21,0,0); h.ldmh(F_VRADDR)
h.label('e_fprep_active'); h.ldam(F_PRE_STATE); X(0xFE,1); h.jr('e_no_fprep','nz'); h.call('fpre_step')
h.label('e_no_fprep')
# Palette cycle is anchored to absolute MUSIC1 time.  The static field never
# moves in VRAM: this is how the original PC routine works too.
h.ldhm(S_TICK); X(0x11,PHASEE_START&255,PHASEE_START>>8,0xB7,0xED,0x52,0xD8)  # RET C
# HL = tick-start; clamp to the final (all-white) palette state.
X(0x7C,0xB7); h.jr('e_last','nz')
X(0x7D,0xFE,EN); h.jr('e_have','c')
h.label('e_last'); X(0x3E,EN-1); h.jr('e_index')
h.label('e_have'); X(0x7D)
h.label('e_index')
X(0x47); h.ldam(E_LASTPAL); X(0xB8,0xC8); X(0x78); h.ldma(E_LASTPAL)
# Palette helper entry is the second 3-byte JP at E_HELP_RAM+3.
X(0x78); h.call(E_HELP_RAM+3); X(0xC9)

# One Phase-F static-table preload step.  The source mapper switch itself must
# execute from RAM because this controller occupies the same $6000 window.
h.label('fpre_step')
h.ldam(F_PRE_STATE); X(0xFE,1,0xC0)  # RET unless active
# B=96, except the final 32 bytes before the first 8KiB source-bank edge.
h.ldhm(F_SRC_PTR); X(0x06,96,0x7C,0xFE,0x7F); h.jr('fpre_lenready','nz'); X(0x7D,0xFE,0xE0); h.jr('fpre_lenready','nz'); X(0x06,32)
h.label('fpre_lenready'); X(0x58,0x16,0)  # DE=chunk length; B remains OTIR count
# Program lower-16KiB VRAM address while the controller bank is still visible.
X(0xAF,0xD3,0x99,0x3E,0x8E,0xD3,0x99)
h.ldhm(F_VRADDR); X(0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99)
# RAM primitive maps the source, OTIRs B bytes, restores this controller, EI/RET.
h.ldhm(F_SRC_PTR); h.call(F_COPY_RAM); h.ldmh(F_SRC_PTR)
# Advance destination by the preserved chunk length.
h.ldhm(F_VRADDR); X(0x19); h.ldmh(F_VRADDR)
# Source-bank edge: $8000 -> next physical 8KiB bank and pointer $6000.
h.ldhm(F_SRC_PTR); X(0x7C,0xFE,0x80); h.jr('fpre_notbank','nz')
X(0x21,0x00,0x60); h.ldmh(F_SRC_PTR); h.ldam(F_PRE_BANK); X(0x3C); h.ldma(F_PRE_BANK); h.ldam(F_SRC_LO); X(0x3C); h.ldma(F_SRC_LO)
h.label('fpre_notbank')
# Second source bank contributes exactly 6144 bytes: finish at $7800.
h.ldam(F_PRE_BANK); X(0xFE,1,0xC0); h.ldhm(F_SRC_PTR); X(0x7C,0xFE,0x78,0xC0,0x7D,0xB7,0xC0); X(0x3E,2); h.ldma(F_PRE_STATE); X(0xC9)

# One v2.49A static-dictionary preload step.  The asset is 14 KiB and lives in
# two upper NEO-8 banks.  It is copied to VRAM $8000-$B7FF while 2.48B remains
# visible in lower VRAM.  F_COPY_RAM is safe because G and F both reside in
# mapper-high selector 3; only the low physical-bank byte changes.
h.label('gpre_step')
h.ldam(G2_PRE_STATE); X(0xFE,1,0xC0)  # RET unless active
h.ldhm(G2_SRC_PTR); X(0x06,96,0x7C,0xFE,0x7F); h.jr('gpre_lenready','nz'); X(0x7D,0xFE,0xE0); h.jr('gpre_lenready','nz'); X(0x06,32)
h.label('gpre_lenready'); X(0x58,0x16,0)  # DE=chunk length
# High VRAM: R#14=2, local 14-bit address G2_VRADDR.
X(0x3E,2,0xD3,0x99,0x3E,0x8E,0xD3,0x99)
h.ldhm(G2_VRADDR); X(0x7D,0xD3,0x99,0x7C,0xE6,0x3F,0xF6,0x40,0xD3,0x99)
# Reuse the tested 96-byte mapper/OTIR primitive.  It reads F_SRC_LO, so mirror
# the independent G source-bank byte immediately before the call.
h.ldam(G2_SRC_LO); h.ldma(F_SRC_LO); h.ldhm(G2_SRC_PTR); h.call(F_COPY_RAM); h.ldmh(G2_SRC_PTR)
h.ldhm(G2_VRADDR); X(0x19); h.ldmh(G2_VRADDR)
# Source 8 KiB bank edge.
h.ldhm(G2_SRC_PTR); X(0x7C,0xFE,0x80); h.jr('gpre_notbank','nz')
X(0x21,0x00,0x60); h.ldmh(G2_SRC_PTR); h.ldam(G2_PRE_BANK); X(0x3C); h.ldma(G2_PRE_BANK); h.ldam(G2_SRC_LO); X(0x3C); h.ldma(G2_SRC_LO)
h.label('gpre_notbank')
# The second static bank contributes 6144 bytes, ending exactly at $7800.
h.ldam(G2_PRE_BANK); X(0xFE,1,0xC0); h.ldhm(G2_SRC_PTR); X(0x7C,0xFE,0x78,0xC0,0x7D,0xB7,0xC0); X(0x3E,2); h.ldma(G2_PRE_STATE); X(0xC9)

# ---------------- Phase F / TECHNO do_interference ----------------
h.label('phasef')
# If the background preload somehow has not finished, keep the already-white
# Phase-E screen visible and continue IRQ-safe chunks until it has.
h.ldam(F_PRE_STATE); X(0xFE,2); h.jr('f_init','nc')
X(0xFE,1); h.jr('f_wait','z')
# Defensive late start of the preloader.
X(0x3E,1); h.ldma(F_PRE_STATE); X(0xAF); h.ldma(F_PRE_BANK); X(0x3E,F_STATIC_FIRST&0xFF); h.ldma(F_SRC_LO); X(0x21,0x00,0x60); h.ldmh(F_SRC_PTR); X(0x21,0,0); h.ldmh(F_VRADDR)
h.label('f_wait'); h.call('fpre_step'); X(0xC9)

h.label('f_init')
# State 2 means static dictionary loaded but steady-state name renderer not yet
# restored.  Reinstall the proven 768-byte draw/present helper from v2.47.
X(0xFE,2); h.jr('f_running','nz')
X(0x21); h.absfix('f_name_helper_blob'); X(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(f_name_helper)&255,len(f_name_helper)>>8,0xED,0xB0)
X(0x21); h.absfix('f_pal'); h.call('setpal')
h.call('screen2_interf')
X(0x21,0xFF,0xFF); h.ldmh(D_LAST); X(0xAF); h.ldma(DRAWP); h.ldma(S_PAM_READY); h.ldma(D_PRESENT_COUNT); h.ldma(D_PRESENT_COUNT+1)
# v0.42 exact-frame stream starts at bank 783:$6000.  Keep it independent of
# the completed static-preload cursor so late/defensive preload paths remain clean.
X(0x3E,F_FRAME_FIRST&0xFF); h.ldma(D_SRC_LO); X(0x3E,3); h.ldma(D_SRC_HI); X(0x21,0x00,0x60); h.ldmh(D_SRC_PTR)
# Keep the resident present hook from replacing d_helper+3 with the old SHOWPAGE.
X(0x3E,4); h.ldma(G_PRELOAD)
X(0x3E,3); h.ldma(F_PRE_STATE)
# Start v2.49A's high-VRAM static-dictionary preload.  It runs one <=96-byte
# chunk per actually rendered 2.48B frame and is complete >10 seconds before use.
X(0x3E,1); h.ldma(G2_PRE_STATE); X(0xAF); h.ldma(G2_PRE_BANK)
X(0x3E,G_STATIC_FIRST&0xFF); h.ldma(G2_SRC_LO); X(0x21,0x00,0x60); h.ldmh(G2_SRC_PTR); X(0x21,0,0); h.ldmh(G2_VRADDR)
h.label('f_running')
# Strict sequential one-frame-per-MUSIC1-tick scheduler.  Like v2.47, it never
# jumps to the absolute-time frame, so a benchmark counts real presentations.
h.ldam(S_PAM_READY); X(0xB7,0xC0)
h.ldhm(D_LAST); X(0x23); h.ldmh(D_DES)
X(0x11,FN&255,FN>>8,0xB7,0xED,0x52); h.jr('f_done','nc')
# due tick = PHASEF_START + candidate
h.ldhm(D_DES); X(0x11,PHASEF_START&255,PHASEF_START>>8,0x19,0xEB); h.ldhm(S_TICK); X(0xB7,0xED,0x52,0xD8)
# Preload one high-VRAM v2.49A static-table chunk per real presented frame.
h.call('gpre_step')
# v0.42: the RAM helper owns the sequential source cursor.  The absolute
# MUSIC1 scheduler above is unchanged; only source addressing moved into RAM.
h.call(D_HELP_RAM); h.ldhm(D_DES); h.ldmh(D_LAST); X(0x3E,1); h.ldma(S_PAM_READY); X(0xC9)

h.label('f_done')
# First pass after the last interference frame: reproduce the source white flash.
h.ldam(F_PRE_STATE); X(0xFE,4); h.jr('bars','nc')
X(0x21); h.absfix('f_white'); h.call('setpal'); X(0x3E,4); h.ldma(F_PRE_STATE); X(0xAF); h.ldma(BR_STATE); h.ldma(BR_Y); X(0x3E,0xFF); h.ldma(BR_BAR); X(0xC9)

# ---------------- Phase G / TECHNO four white quarters ----------------
h.label('bars')
# One-time bridge init.  Palette is still all-white, so switching from SCREEN2 to
# SCREEN5 cannot expose stale VRAM.  Fill page0 with colour1 via HMMV, wait for CE,
# then reveal a strict black/white palette.
h.ldam(BR_STATE); X(0xB7); h.jr('bars_running','nz')
h.call('screen5_ring'); X(0x3E,0x1F,0x0E,2); h.call('wrreg')
h.call('bars_fullwhite'); h.call(0x4071)
X(0x21); h.absfix('bars_pal'); h.call('setpal')
X(0x3E,0xFF); h.ldma(BR_BAR); X(0xAF); h.ldma(BR_Y); X(0x3E,1); h.ldma(BR_STATE); X(0xC9)

h.label('bars_running')
# The fifth row-7 beat starts source-correct TECHNO doit1.
h.ldhm(S_TICK); X(0x11,BARS_HANDOFF&255,BARS_HANDOFF>>8,0xB7,0xED,0x52); h.jr('bars_notdone','c')
h.call(0x4071); h.jp('phaseg')
h.label('bars_notdone')
# Before the first beat there is only the full white screen.
h.ldhm(S_TICK); X(0x11,BAR0_START&255,BAR0_START>>8,0xB7,0xED,0x52,0xD8)
# Select current quarter and its beat start.  C=bar, DE=start tick.
h.ldhm(S_TICK); X(0x11,BAR3_START&255,BAR3_START>>8,0xB7,0xED,0x52); h.jr('bar2test','c'); X(0x0E,3,0x11,BAR3_START&255,BAR3_START>>8); h.jr('bar_have')
h.label('bar2test'); h.ldhm(S_TICK); X(0x11,BAR2_START&255,BAR2_START>>8,0xB7,0xED,0x52); h.jr('bar1test','c'); X(0x0E,2,0x11,BAR2_START&255,BAR2_START>>8); h.jr('bar_have')
h.label('bar1test'); h.ldhm(S_TICK); X(0x11,BAR1_START&255,BAR1_START>>8,0xB7,0xED,0x52); h.jr('bar0sel','c'); X(0x0E,1,0x11,BAR1_START&255,BAR1_START>>8); h.jr('bar_have')
h.label('bar0sel'); X(0x0E,0,0x11,BAR0_START&255,BAR0_START>>8)
h.label('bar_have')
# New quarter: reset local cleared-Y extent.
h.ldam(BR_BAR); X(0xB9); h.jr('bar_same','z'); X(0x79); h.ldma(BR_BAR); X(0xAF); h.ldma(BR_Y)
h.label('bar_same')
# step = current_tick - start_tick.  The source has 21 accelerated iterations;
# the final three ticks of each 24-tick beat interval simply hold the cleared bar.
h.ldhm(S_TICK); X(0xB7,0xED,0x52,0x7D,0xFE,21,0xD0)
# targetY = triangular source trajectory, capped to 192.
X(0x5F,0x16,0,0x21); h.absfix('bars_y'); X(0x19,0x7E,0x47)  # B=targetY
h.ldam(BR_Y); X(0xB8,0xC8,0x5F)  # E=oldY
X(0x78,0x93,0x47)                 # B=height=target-old
X(0x78); h.ldma(BR_Y)             # wrong value corrected immediately below
# Store targetY, not height. Reload table through step retained nowhere: target was
# in B before subtraction, so recover target = oldY + height.
X(0x7B,0x80); h.ldma(BR_Y)
# D=oldY; E=x = bar*64.  Current C still bar.
X(0x53,0x79)
for _ in range(6): X(0x87)
X(0x5F)
h.call('bars_clear'); X(0xC9)

# Start a 256x192 page0 HMMV with colour1.
# ---------------- Phase H / TECHNO doit1 (v2.49A) ----------------
h.label('phaseg')
# Static high-VRAM dictionary should have completed during 2.48B.  Defensive
# fallback keeps the final black/white bridge frame visible while finishing it.
h.ldam(G2_PRE_STATE); X(0xFE,2); h.jr('g_init','nc'); h.call('gpre_step'); X(0xC9)
h.label('g_init')
X(0xFE,2); h.jr('g_running','nz')
# Replace the lower-name helper with the high-VRAM variant and select the source
# flash palette at frame 0 before enabling the new display mode.
X(0x21); h.absfix('g_helper_blob'); X(0x11,D_HELP_RAM&255,D_HELP_RAM>>8,0x01,len(g_helper)&255,len(g_helper)>>8,0xED,0xB0)
X(0x21); h.absfix('g_pals'); X(0x11,15*32,0,0x19); h.call('setpal')
h.call('screen2_doit1')
X(0x21,0xFF,0xFF); h.ldmh(D_LAST); X(0xAF); h.ldma(DRAWP); h.ldma(S_PAM_READY); h.ldma(D_PRESENT_COUNT); h.ldma(D_PRESENT_COUNT+1)
X(0x3E,15); h.ldma(G2_LASTPAL); X(0x3E,3); h.ldma(G2_PRE_STATE)
h.label('g_running')
# Strict sequential scheduler: one and only one source state per MUSIC1 tick.
h.ldam(S_PAM_READY); X(0xB7,0xC0)
h.ldhm(D_LAST); X(0x23); h.ldmh(D_DES)
X(0x11,GN&255,GN>>8,0xB7,0xED,0x52); h.jr('g_done','nc')
h.ldhm(D_DES); X(0x11,PHASEG_START&255,PHASEG_START>>8,0x19,0xEB); h.ldhm(S_TICK); X(0xB7,0xED,0x52,0xD8)
# Palette-state map is precomputed from the original waitborder()/curpal logic.
h.ldhm(D_DES); X(0x11); h.absfix('g_palmap'); X(0x19,0x7E,0x47); h.ldam(G2_LASTPAL); X(0xB8); h.jr('g_pal_done','z')
X(0x78); h.ldma(G2_LASTPAL); X(0x6F,0x26,0)
for _ in range(5): X(0x29)
X(0x11); h.absfix('g_pals'); X(0x19); h.call('setpal')
h.label('g_pal_done')
h.ldhm(D_DES); X(0x3E,G_FRAME_FIRST&0xFF); h.call('frame10')
h.call(D_HELP_RAM); h.ldhm(D_DES); h.ldmh(D_LAST); X(0x3E,1); h.ldma(S_PAM_READY); X(0xC9)
h.label('g_done')
# Tick dispatch enters phaseh at the exact next MUSIC1 tick.  Retain this hold as
# a defensive path if phaseg is called early/manually.
X(0xC9)

# Secondary controller trampoline.  NEO-8 selector writes remap the same $6000
# window we are executing from, so changing selector high/low in-place would
# fetch the rest of this trampoline from the wrong physical bank.  Copy a tiny
# mapper switch to RAM first, then enter the Phase-J controller from there.
_PHASEJ_MAP_RAM = bytes([0xF3,0xAF,0x32,0x01,0x68,0x3E,J_CTRL_LOW,0x32,0x00,0x68,0xC3,0x00,0x60])
assert D_E_COPY_RAM+len(j_copy_helper) <= PHASEJ_MAP_RAM and PHASEJ_MAP_RAM+len(_PHASEJ_MAP_RAM) <= D_LAST
h.label('phasej_tramp')
# v2.50B integration fix: $CA70/$CA71 are deliberately reused scratch bytes.
# After Phase-E they are NOT zero (E_PRE_BANK/E_SRC_LO), so the v2.50A
# Phase-J controller could mistake stale values for J_STATE/J_PRE and skip its
# one-time init/preload.  G2_PRE_STATE is authoritative here: doit2 leaves it
# at state 4.  On the first real Phase-J dispatch only, clear the reused J
# scratch and advance G2_PRE_STATE to 5.  Synthetic tests must not pre-clear
# J_STATE/J_PRE; this is now part of the actual integration path.
h.ldam(G2_PRE_STATE); X(0xFE,5); h.jr('phasej_state_ready','nc')
X(0xAF); h.ldma(J_STATE); h.ldma(J_PRE); h.ldma(J_LASTPAL)
X(0x3E,5); h.ldma(G2_PRE_STATE)
h.label('phasej_state_ready')
X(0x21); h.absfix('phasej_map_blob'); X(0x11,PHASEJ_MAP_RAM&255,PHASEJ_MAP_RAM>>8,0x01,len(_PHASEJ_MAP_RAM)&255,len(_PHASEJ_MAP_RAM)>>8,0xED,0xB0,0xC3,PHASEJ_MAP_RAM&255,PHASEJ_MAP_RAM>>8)

h.label('phasej_map_blob'); X(*_PHASEJ_MAP_RAM)

# ---------------- Phase I / TECHNO doit2 (v2.49B) ----------------
h.label('phaseh')
# First entry resets only the MSX stream index.  The high-VRAM dictionary, name
# table flip state and visible temporal history remain live across the boundary.
h.ldam(G2_PRE_STATE); X(0xFE,4); h.jr('h_running','z')
X(0x21,0xFF,0xFF); h.ldmh(D_LAST); X(0x3E,4); h.ldma(G2_PRE_STATE)
h.label('h_running')
h.ldam(S_PAM_READY); X(0xB7,0xC0)
h.ldhm(D_LAST); X(0x23); h.ldmh(D_DES)
X(0x11,HN&255,HN>>8,0xB7,0xED,0x52); h.jr('h_done','nc')
h.ldhm(D_DES); X(0x11,PHASEH_START&255,PHASEH_START>>8,0x19,0xEB); h.ldhm(S_TICK); X(0xB7,0xED,0x52,0xD8)
# The beat flash sequence restarts on this boundary because 312 MUSIC1 ticks is
# exactly thirteen 24-tick rows; this continues the original waitborder palette.
h.ldhm(D_DES); X(0x11); h.absfix('h_palmap'); X(0x19,0x7E,0x47); h.ldam(G2_LASTPAL); X(0xB8); h.jr('h_pal_done','z')
X(0x78); h.ldma(G2_LASTPAL); X(0x6F,0x26,0)
for _ in range(5): X(0x29)
X(0x11); h.absfix('g_pals'); X(0x19); h.call('setpal')
h.label('h_pal_done')
h.ldhm(D_DES); X(0x3E,H_FRAME_FIRST&0xFF); h.call('frame10')
h.call(D_HELP_RAM); h.ldhm(D_DES); h.ldmh(D_LAST); X(0x3E,1); h.ldma(S_PAM_READY); X(0xC9)
h.label('h_done')
# Exact 12-second doit2 boundary. Hold frame 623 pending the separately designed
# doit3/TROLL phase; no fallback to the obsolete inherited renderer.
X(0xC9)

# Compact 10-frame bank address calculation. Input HL=frame index, A=base bank
# low byte. Output D_SRC_LO/D_SRC_HI and D_SRC_PTR for one 768-byte frame.
# All three compacted streams remain in physical banks 768..1023, so selector=3.
h.label('frame10'); X(0x4F,0x06,0,0x11,10,0)
h.label('frame10_loop'); X(0xAF,0xED,0x52); h.jr('frame10_done','c'); X(0x04); h.jr('frame10_loop')
h.label('frame10_done'); X(0x19,0x78,0x81); h.ldma(D_SRC_LO); X(0x3E,3); h.ldma(D_SRC_HI)
X(0x7D,0x87,0x85,0xC6,0x60,0x67,0x2E,0); h.ldmh(D_SRC_PTR); X(0xC9)

# 24-tick beat palette schedule: 15..0 over 16 ticks, then base state until the
# next row-7 beat.  Frame zero begins on the 2.48C handoff beat.
h.label('bars_fullwhite'); h.call(0x4071); h.call(0x4078)
X(0xAF,0xD3,0x9B,0xD3,0x9B,0xD3,0x9B,0xD3,0x9B,0xD3,0x9B,0x3C,0xD3,0x9B,0x3E,192,0xD3,0x9B,0xAF,0xD3,0x9B,0x3E,0x11,0xD3,0x9B,0xAF,0xD3,0x9B,0x3E,0xC0,0xD3,0x9B,0xC9)
# E=x, D=y, B=height.  Width is always 64; colour0 clears to black.
h.label('bars_clear'); h.call(0x4071); h.call(0x4078)
X(0x7B,0xD3,0x9B,0xAF,0xD3,0x9B,0x7A,0xD3,0x9B,0xAF,0xD3,0x9B,0x3E,64,0xD3,0x9B,0xAF,0xD3,0x9B,0x78,0xD3,0x9B,0xAF,0xD3,0x9B,0xD3,0x9B,0xD3,0x9B,0x3E,0xC0,0xD3,0x9B,0xC9)

# GRAPHIC2 / SCREEN2-compatible 256x192 mode.  We deliberately use the classic
# pattern mode rather than V9958 scrolling: the static 768-pattern dictionary and
# alternating 768-byte name tables are valid on V9938 as well.
# WebMSX 6.x workaround for legacy GRAPHIC2 sprite-disable handling.
# Its mode-1 sprite renderer does not consult V9938 R#8 SPD, so stale R#5/R#11
# can make arbitrary VRAM appear as sprites after SCREEN5 -> SCREEN2 transitions.
# Point SAT at the unused $x1F00 gap between the two 768-byte name tables and
# place the standard mode-1 Y=208 terminator there before enabling GRAPHIC2.
# Input: A = CPU VRAM R#14 page (0,2,4), B = sprite R#11 high selector (0,1,2).
h.label('webmsx_g2_sat_stop')
X(0xF5)
X(0x3E,0x3E,0x0E,5); h.call('wrreg')
X(0x78,0x0E,11); h.call('wrreg')
X(0xF1,0x0E,14); h.call('wrreg')
X(0xAF,0xD3,0x99,0x3E,0x5F,0xD3,0x99,0x3E,0xD0,0xD3,0x98,0xC9)

h.label('screen2_interf')
X(0x3E,0x23,0x0E,1); h.call('wrreg') # display off first
X(0x3E,0,0x06,0); h.call('webmsx_g2_sat_stop')
X(0x3E,0x02,0x0E,0); h.call('wrreg')
X(0x3E,0x06,0x0E,2); h.call('wrreg') # visible name table 1800h
X(0x3E,0xFF,0x0E,3); h.call('wrreg')
X(0x3E,0x03,0x0E,4); h.call('wrreg')
X(0xAF,0x0E,7); h.call('wrreg')
X(0x3E,0x2A,0x0E,8); h.call('wrreg') # sprites disabled on V9938
X(0xAF,0x0E,9); h.call('wrreg'); X(0xAF,0x0E,10); h.call('wrreg'); X(0xAF,0x0E,14); h.call('wrreg')
X(0x3E,0x63,0x0E,1); h.call('wrreg'); X(0xC9)

# V9938 GRAPHIC2 in the upper 64 KiB: names $11800/$11c00, patterns
# $10000-$117ff and colours $12000-$137ff.  This leaves the red GLENZ tables
# at $8000-$b7ff available for invisible preloading.
h.label('screen2_ab')
X(0x3E,0x23,0x0E,1); h.call('wrreg')
X(0x3E,4,0x06,2); h.call('webmsx_g2_sat_stop')
X(0x3E,0x02,0x0E,0); h.call('wrreg')
X(0x3E,0x47,0x0E,2); h.call('wrreg')
X(0x3E,0xFF,0x0E,3); h.call('wrreg')
X(0x3E,0x23,0x0E,4); h.call('wrreg')
X(0xAF,0x0E,7); h.call('wrreg'); X(0x3E,0x2A,0x0E,8); h.call('wrreg'); X(0xAF,0x0E,9); h.call('wrreg')
X(0x3E,0x04,0x0E,10); h.call('wrreg'); X(0xAF,0x0E,14); h.call('wrreg')
X(0x3E,0x63,0x0E,1); h.call('wrreg'); X(0xC9)

# V9938 GRAPHIC2 using the preloaded high-VRAM tables.  R#2 alternates
# $9800/$9C00; patterns are $8000-$97FF and colours $A000-$B7FF.
h.label('screen2_doit1')
X(0x3E,0x23,0x0E,1); h.call('wrreg')
X(0x3E,2,0x06,1); h.call('webmsx_g2_sat_stop')
X(0x3E,0x02,0x0E,0); h.call('wrreg')
X(0x3E,0x27,0x0E,2); h.call('wrreg')  # start on blank high name1
X(0x3E,0xFF,0x0E,3); h.call('wrreg')
X(0x3E,0x13,0x0E,4); h.call('wrreg')
X(0xAF,0x0E,7); h.call('wrreg')
X(0x3E,0x2A,0x0E,8); h.call('wrreg')
X(0xAF,0x0E,9); h.call('wrreg')
X(0x3E,0x02,0x0E,10); h.call('wrreg')
X(0xAF,0x0E,14); h.call('wrreg')
X(0x3E,0x63,0x0E,1); h.call('wrreg'); X(0xC9)

# V9938 SCREEN5 / GRAPHIC4, 256x192, sprites disabled, display page 2.
h.label('screen5_ring')
X(0x3E,0x23,0x0E,1); h.call('wrreg')
X(0x3E,0x06,0x0E,0); h.call('wrreg')
X(0x3E,0x5F,0x0E,2); h.call('wrreg')
X(0x3E,0x80,0x0E,3); h.call('wrreg')
X(0xAF,0x0E,4); h.call('wrreg')
X(0xAF,0x0E,7); h.call('wrreg')
X(0x3E,0x2A,0x0E,8); h.call('wrreg')
X(0xAF,0x0E,9); h.call('wrreg')
X(0xAF,0x0E,10); h.call('wrreg')
X(0xAF,0x0E,14); h.call('wrreg')
X(0xAF,0x0E,18); h.call('wrreg')
X(0xAF,0x0E,23); h.call('wrreg')
X(0x3E,0x63,0x0E,1); h.call('wrreg'); X(0xC9)

# Kept only as an emergency/manual continuation target.  v2.48A deliberately
# holds the source's final white handoff because full interference is Phase B.
h.label('star_advance'); X(0x3E,2); h.jp(0x4DE1)

h.label('wrreg')
# A=value, C=VDP register.  V9938-compatible; no V9958-only registers used.
X(0xD3,0x99,0x79,0xF6,0x80,0xD3,0x99,0xC9)

h.label('setpal')
# 32 palette bytes atomically; bulk VRAM records are capped at 96 bytes and the
# tested v2.42 streamer EI's between records, limiting IRQ blackout to ~0.6 ms.
X(0xAF,0xD3,0x99,0x3E,0x90,0xD3,0x99,0x06,32,0x0E,0x9A,0xED,0xB3,0xC9)

h.label('tickmap'); X(*TICKMAP)
h.label('frame_banks'); X(*FRAMEBANKS)
h.label('collapse_pals'); X(*COLPALS)
h.label('board_pal'); X(*BOARDPAL)
h.label('beg_pal'); X(*BEGPAL)
h.label('ab_pal'); X(*ABPAL)
h.label('ab_fade_pals'); X(*ABFADES)
h.label('ab_init_blob'); X(*ab_init_helper)
h.label('ab_delta_blob'); X(*ab_delta_helper)
h.label('c_pre_copy_blob'); X(*c_pre_copy_helper)
h.label('cpre_table')
for _i in range(18):
    _bk=C_STATIC_FIRST+(_i//10); _sl=_i%10; _src_hi=0x60+3*_sl
    if _i<8: _dest_hi=0x00+3*_i
    elif _i<16: _dest_hi=0x20+3*(_i-8)
    elif _i==16: _dest_hi=0x18
    else: _dest_hi=0x1C
    X(_bk&0xFF,_src_hi,_dest_hi)
h.label('c_pal'); X(*CPAL)
h.label('c_init_blob'); X(*c_init_helper)
h.label('c_delta_blob'); X(*c_delta_helper)
h.label('d_pal'); X(*DPAL)
h.label('d_init_blob'); X(*d_init_helper)
h.label('d_helper_blob'); X(*d_helper)
h.label('f_name_helper_blob'); X(*f_name_helper)
h.label('e_helper_blob'); X(*e_helper)
h.label('f_copy_blob'); X(*f_copy_helper)
h.label('f_pal'); X(*FPAL)
h.label('f_white'); X(*FWHITE)
h.label('g_helper_blob'); X(*g_helper)
h.label('g_pals'); X(*GPALS)
h.label('g_palmap'); X(*bytes(([15-i if i<16 else 0 for i in range(24)]*((GN+23)//24))[:GN]))
h.label('h_palmap'); X(*bytes(([15-i if i<16 else 0 for i in range(24)]*((HN+23)//24))[:HN]))
h.label('bars_pal'); X(*bytes([0,0,0x77,0x07]+[0,0]*14))
h.label('bars_y'); X(*bytes([1,3,6,10,15,21,28,36,45,55,66,78,91,105,120,136,153,171,190,192,192]))
h.label('d_zero256'); X(*([0]*256))
h.label('d_colors'); X(*DCOLORS)
control=h.done()

OUT=ROOT/'build/runtime_phase_aj'; OUT.mkdir(parents=True,exist_ok=True)
assert len(control)<=B and len(j_control)==2533 and len(lowhooks)==46 and len(highhooks)==79
bank454=control+bytes([0xff])*(B-len(control)); (OUT/'bank_0454.bin').write_bytes(bank454)
bank20=bytearray(bytes([0xff])*0x0A00); bank20[:len(j_control)]=j_control
# v2.52X/current entry: route old bank-20 Phase-J entry to the current dispatcher at $6A00.
bank20[:3]=bytes.fromhex('c3006a'); (OUT/'bank20_prefix_0000_0A00.bin').write_bytes(bank20)
(OUT/'bank245_lowhook_071F.bin').write_bytes(lowhooks); (OUT/'bank256_highhooks_082E.bin').write_bytes(highhooks)
manifest={'version':2,'historical_emitter':'build_v250f_troll_color_timing.py','bank454_bytes':len(control),'phase_a_controller_tables_offset':h.lab['tickmap']-0x6000,'phase_f_helper_bytes':len(f_name_helper),'phase_f_transport':'continuous_raw_atomic','bank20_prefix_bytes':0xA00,'bank245_lowhook':{'start':0x71f,'length':len(lowhooks)},'bank256_highhooks':{'start':0x82e,'length':len(highhooks)},'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('*.bin')}}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))
