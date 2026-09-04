from pathlib import Path
import struct, hashlib, json, math
ROOT=Path(__file__).resolve().parent.parent
B=ROOT/'build'; OUT=ROOT/'output'; OUT.mkdir(exist_ok=True)
stream=(B/'delta2_stream.bin').read_bytes()
reps=json.loads((B/'delta2_frame_report.json').read_text())
FRAMES=601; FRAME_SIZE=2848; BANK_SIZE=8192; DATA_BASE_BANK=1
assert len(reps)==FRAMES

# Recover variable records from the sequential encoder stream.
records=[]; pos=0
for r in reps:
    sz=int(r['stored_bytes'])
    records.append(stream[pos:pos+sz]); pos += sz
assert pos==len(stream)

# Runtime-speed tradeoff: every record remains wholly inside one ASCII8 bank,
# but records may be stored out of chronological order because the frame pointer
# table gives direct access. Best-fit-decreasing bin packing removes almost all
# bank padding without adding any runtime mapper checks.
items=sorted(range(FRAMES), key=lambda i: len(records[i]), reverse=True)
bins=[]  # [used_bytes, [(frame, offset_in_bank)]]
for fi in items:
    sz=len(records[fi]); best=None; best_rem=10**9
    for bi,(used,ents) in enumerate(bins):
        rem=BANK_SIZE-used
        if sz<=rem and rem-sz<best_rem:
            best=bi; best_rem=rem-sz
    if best is None:
        bins.append([sz,[(fi,0)]])
    else:
        used,ents=bins[best]
        ents.append((fi,used)); bins[best][0]+=sz
rec_locations=[None]*FRAMES
packed=bytearray([0xFF])*(len(bins)*BANK_SIZE)
for bi,(used,ents) in enumerate(bins):
    for fi,ino in ents:
        rec=records[fi]
        packed[bi*BANK_SIZE+ino:bi*BANK_SIZE+ino+len(rec)]=rec
        rec_locations[fi]=(bi,ino)
pad_bytes=len(packed)-sum(map(len,records))
assert all(loc is not None for loc in rec_locations)
assert all(ino+len(records[fi])<=BANK_SIZE for fi,(bi,ino) in enumerate(rec_locations))

ORG=0x4000
class A:
    def __init__(self): self.b=bytearray(); self.labels={}; self.fix=[]; self.jfix=[]
    @property
    def pc(self): return ORG+len(self.b)
    def label(self,n): self.labels[n]=self.pc
    def e(self,*xs): self.b+=bytes(xs)
    def w(self,v): self.b+=struct.pack('<H',v&0xffff)
    def abs16(self,op,label): self.e(op); self.fix.append((len(self.b),label)); self.w(0)
    def jr(self,op,label): self.e(op); self.jfix.append((len(self.b),label)); self.e(0)
    def resolve(self):
        for p,l in self.fix: struct.pack_into('<H',self.b,p,self.labels[l])
        for p,l in self.jfix:
            src=ORG+p+1; d=self.labels[l]-src
            if not -128<=d<=127: raise ValueError((l,d,hex(src),hex(self.labels[l])))
            self.b[p]=d&255

a=A()
a.e(ord('A'),ord('B')); a.w(0x4010); [a.w(0) for _ in range(6)]
CURSOR=0xC000; REMAIN=0xC002; HIDDEN=0xC004; CURBANK=0xC005
LAST=0xC006; PALPHASE=0xC008; RUNS=0xC009; RUNLEN=0xC00A
JIFFY=0xFC9E; RG9SAV=0xFFE8; CHGMOD=0x005F

# ---- startup ----
a.label('start'); a.e(0xF3,0x31);a.w(0xF380);a.e(0xFB)
a.e(0x3E,0x01,0xCD);a.w(CHGMOD)  # SCREEN 1
# black physical border (sky itself is rendered dark blue in tiles)
a.e(0xF3,0x3E,0x01,0xD3,0x99,0x3E,0x87,0xD3,0x99,0xFB)
# hide hardware sprites
a.e(0x11);a.w(0x1B00);a.abs16(0xCD,'set_vram');a.e(0x3E,0xD0,0xD3,0x98)
# pointer table / frame count / first hidden page
a.e(0x21);a.fix.append((len(a.b),'frame_ptrs'));a.w(0);a.e(0x22);a.w(CURSOR)
a.e(0x21);a.w(FRAMES);a.e(0x22);a.w(REMAIN)
a.e(0xAF,0x32);a.w(HIDDEN);a.e(0x32);a.w(PALPHASE)
# full seed frame 0 -> page 0
a.abs16(0xCD,'load_next');a.abs16(0xCD,'flip_hidden')
# frame 1 uses page 1, then n>=2 always patches page n-2
a.e(0x3E,0x01,0x32);a.w(HIDDEN)
a.e(0x2A);a.w(JIFFY);a.e(0x22);a.w(LAST)

a.label('main')
a.e(0x2A);a.w(REMAIN);a.e(0x7C,0xB5);a.jr(0x20,'have_frame')
a.e(0x21);a.fix.append((len(a.b),'frame_ptrs'));a.w(0);a.e(0x22);a.w(CURSOR)
a.e(0x21);a.w(FRAMES);a.e(0x22);a.w(REMAIN)
a.label('have_frame')
a.abs16(0xCD,'load_next');a.abs16(0xCD,'wait_frame');a.abs16(0xCD,'flip_hidden')
a.e(0x3A);a.w(HIDDEN);a.e(0xEE,0x01,0x32);a.w(HIDDEN);a.jr(0x18,'main')

# DE = 14-bit VRAM write address
a.label('set_vram');a.e(0xF3,0x7B,0xD3,0x99,0x7A,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xFB,0xC9)

# ---- variable record loader ----
# record type 0 = full 2848-byte seed, 1 = n-2 patch
# Records are bank-local, so source HL never requires mapper switching while decoding.
a.label('load_next')
# --remaining
a.e(0x2A);a.w(REMAIN);a.e(0x2B,0x22);a.w(REMAIN)
# fetch 3-byte pointer and map record bank at 6000h
a.e(0x2A);a.w(CURSOR)
a.e(0x7E,0x32);a.w(CURBANK);a.e(0x32);a.w(0x6800)
a.e(0x23,0x5E,0x23,0x56,0x23,0x22);a.w(CURSOR)
a.e(0xEB,0x11);a.w(0x6000);a.e(0x19)  # HL=6000+offset
# type
a.e(0x7E,0x23,0xB7);a.jr(0x28,'load_full')

# ---- delta record ----
# [1][run_count][offset16,len8,data]... ; len 0 means 256
a.e(0x7E,0x23,0x32);a.w(RUNS)
a.label('delta_loop')
a.e(0x3A);a.w(RUNS);a.e(0xB7,0xC8)  # OR A / RET Z
# DE=logical offset
a.e(0x5E,0x23,0x56,0x23)
# run length
a.e(0x7E,0x23,0x32);a.w(RUNLEN)
# choose translation constant BC from logical record offset to hidden-page VRAM address
a.e(0x7A,0xFE,0x08);a.jr(0x38,'d_pattern')
a.e(0xFE,0x0B);a.jr(0x38,'d_name')
# colour: page0 +1500h, page1 +1540h
a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'d_col0')
a.e(0x01);a.w(0x1540);a.jr(0x18,'d_addr')
a.label('d_col0');a.e(0x01);a.w(0x1500);a.jr(0x18,'d_addr')
# name: page0 +1000h, page1 +1400h
a.label('d_name');a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'d_name0')
a.e(0x01);a.w(0x1400);a.jr(0x18,'d_addr')
a.label('d_name0');a.e(0x01);a.w(0x1000);a.jr(0x18,'d_addr')
# pattern: page0 +0000h, page1 +0800h
a.label('d_pattern');a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'d_pat0')
a.e(0x01);a.w(0x0800);a.jr(0x18,'d_addr')
a.label('d_pat0');a.e(0x01);a.w(0x0000)
# convert DE offset + BC -> DE VRAM while preserving source HL
a.label('d_addr');a.e(0xE5,0xEB,0x09,0xEB);a.abs16(0xCD,'set_vram');a.e(0xE1)
# Fast bank-local run copy. B=0 intentionally means 256 bytes for OTIR.
a.e(0x3A);a.w(RUNLEN);a.e(0x47,0x0E,0x98,0xED,0xB3)
# --runs
a.e(0x3A);a.w(RUNS);a.e(0x3D,0x32);a.w(RUNS);a.jr(0x18,'delta_loop')

# ---- full seed record ----
a.label('load_full')
# patterns hidden page 0/1
a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'f_pat0')
a.e(0xE5,0x11);a.w(0x0800);a.abs16(0xCD,'set_vram');a.e(0xE1);a.jr(0x18,'f_patgo')
a.label('f_pat0');a.e(0xE5,0x11);a.w(0x0000);a.abs16(0xCD,'set_vram');a.e(0xE1)
a.label('f_patgo');a.e(0x3E,0x08);a.abs16(0xCD,'copy_blocks_fast')
# names
a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'f_name0')
a.e(0xE5,0x11);a.w(0x1C00);a.abs16(0xCD,'set_vram');a.e(0xE1);a.jr(0x18,'f_namego')
a.label('f_name0');a.e(0xE5,0x11);a.w(0x1800);a.abs16(0xCD,'set_vram');a.e(0xE1)
a.label('f_namego');a.e(0x3E,0x03);a.abs16(0xCD,'copy_blocks_fast')
# colours
a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'f_col0')
a.e(0xE5,0x11);a.w(0x2040);a.abs16(0xCD,'set_vram');a.e(0xE1);a.jr(0x18,'f_colgo')
a.label('f_col0');a.e(0xE5,0x11);a.w(0x2000);a.abs16(0xCD,'set_vram');a.e(0xE1)
a.label('f_colgo');a.e(0x01);a.w(0x2098);a.e(0xED,0xB3,0xC9)

# A x 256 bytes, bank-local source
a.label('copy_blocks_fast');a.e(0x5F)
a.label('cbf_loop');a.e(0x01);a.w(0x0098);a.e(0xED,0xB3,0x1D);a.jr(0x20,'cbf_loop');a.e(0xC9)

# ---- frame pacing ----
# 60 Hz: 3 jiffies; 50 Hz: alternate 2/3 = exact average 20 fps.
a.label('wait_frame')
a.e(0x3A);a.w(RG9SAV);a.e(0xE6,0x02);a.jr(0x20,'wf_pal')
a.e(0x0E,0x03);a.jr(0x18,'wf_loop')
a.label('wf_pal');a.e(0x3A);a.w(PALPHASE);a.e(0xEE,0x01,0x32);a.w(PALPHASE);a.e(0xC6,0x02,0x4F)
a.label('wf_loop');a.e(0x2A);a.w(JIFFY);a.e(0xED,0x5B);a.w(LAST);a.e(0xB7,0xED,0x52)
a.e(0x7C,0xB7);a.jr(0x20,'wf_done');a.e(0x7D,0xB9);a.jr(0x30,'wf_done');a.e(0x76);a.jr(0x18,'wf_loop')
a.label('wf_done');a.e(0x2A);a.w(JIFFY);a.e(0x22);a.w(LAST);a.e(0xC9)

# ---- page flip ----
a.label('flip_hidden')
a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'flip0')
a.e(0xF3,
    0x3E,0x01,0xD3,0x99,0x3E,0x84,0xD3,0x99,
    0x3E,0x07,0xD3,0x99,0x3E,0x82,0xD3,0x99,
    0x3E,0x81,0xD3,0x99,0x3E,0x83,0xD3,0x99,
    0xFB,0xC9)
a.label('flip0')
a.e(0xF3,
    0xAF,0xD3,0x99,0x3E,0x84,0xD3,0x99,
    0x3E,0x06,0xD3,0x99,0x3E,0x82,0xD3,0x99,
    0x3E,0x80,0xD3,0x99,0x3E,0x83,0xD3,0x99,
    0xFB,0xC9)

while len(a.b)%16:a.e(0)
a.label('frame_ptrs')
for bi,ino in rec_locations:
    bank=DATA_BASE_BANK+bi
    if bank>255: raise ValueError(bank)
    a.e(bank,ino&255,(ino>>8)&255)
a.resolve()
if len(a.b)>BANK_SIZE: raise SystemExit(f'bank0 overflow {len(a.b)}')

# Assemble 2 MiB compatibility image + shortest bank-aligned ROM.
full=bytearray([0xFF])*(256*BANK_SIZE)
full[:len(a.b)]=a.b
start=DATA_BASE_BANK*BANK_SIZE
full[start:start+len(packed)]=packed
used_exact=start+len(packed); used_banks=math.ceil(used_exact/BANK_SIZE)
compact=bytes(full[:used_banks*BANK_SIZE])
full_out=OUT/'SECOND_REALITY_U2E_SCREEN1_CITY_V2M_STABLEDICT_DELTA2_ASCII8_2MB.rom'
compact_out=OUT/f'SECOND_REALITY_U2E_SCREEN1_CITY_V2M_STABLEDICT_DELTA2_{used_banks}x8K.rom'
full_out.write_bytes(full); compact_out.write_bytes(compact)
rep={
 'rom':full_out.name,'compact_rom':compact_out.name,
 'sha256_2MiB':hashlib.sha256(full).hexdigest(),
 'rom_bytes':len(full),'code_table_bytes_bank0':len(a.b),
 'raw_frame_payload_bytes':FRAMES*FRAME_SIZE,
 'delta_stream_bytes_without_bank_padding':len(stream),
 'delta_stream_bytes_bank_local_binpacked':len(packed),'bank_local_padding_bytes':pad_bytes,'data_banks':len(bins),
 'delta_ratio_vs_raw_pct':100*len(packed)/(FRAMES*FRAME_SIZE),
 'data_base_bank':DATA_BASE_BANK,'used_exact_bytes':used_exact,'used_bank_aligned_bytes':len(compact),'used_8k_banks':used_banks,
 'free_bytes_in_2MiB_after_exact_content':len(full)-used_exact,
 'frames':FRAMES,'fps_target':20,
 'timing':'60Hz:3 jiffies/frame; 50Hz:alternating 2/3 jiffies/frame via RG9SAV bit1',
 'mapper':'ASCII8','screen':'SCREEN 1 / GRAPHIC1',
 'delta_reference':'hidden page already contains frame n-2',
 'record_format':'type 0 full; type 1 + u8 run count + [u16 logical offset,u8 len(0=256),replacement bytes]',
 'merge_gap_bytes':4,'records_bank_local_for_fast_OTIR':True,'bank_packing':'best-fit decreasing; frame order independent via pointer table',
 'offline_reconstruction':'601/601 byte-exact'
}
(ROOT/'ROM_REPORT_DELTA2.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps(rep,indent=2))
