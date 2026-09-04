from pathlib import Path
import struct, hashlib, json, math
ROOT=Path(__file__).resolve().parent.parent
B=ROOT/'build'
logical=(B/'dynamic20_payload.bin').read_bytes()
FRAMES=601
FRAME_SIZE=2848          # 2048 patterns + 768 names + 32 colours
DATA_BASE_BANK=1         # bank 0 contains code+pointer table; data begins immediately in bank 1
BANK_SIZE=8192
assert len(logical)==FRAMES*FRAME_SIZE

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
assert len(a.b)==16
CURSOR=0xC000; REMAIN=0xC002; HIDDEN=0xC004; CURBANK=0xC005; LAST=0xC006; PALPHASE=0xC008; JIFFY=0xFC9E; RG9SAV=0xFFE8
CHGMOD=0x005F

# start
a.label('start'); a.e(0xF3); a.e(0x31);a.w(0xF380); a.e(0xFB)
a.e(0x3E,0x01); a.e(0xCD);a.w(CHGMOD) # SCREEN 1
# backdrop black R7=1; actual sky is encoded in SCREEN1 tiles
a.e(0xF3,0x3E,0x01,0xD3,0x99,0x3E,0x87,0xD3,0x99,0xFB)
# hide sprites: Y=208 at 1B00
a.e(0x11);a.w(0x1B00); a.abs16(0xCD,'set_vram'); a.e(0x3E,0xD0,0xD3,0x98)
# cursor/remain/hidden
a.e(0x21);a.fix.append((len(a.b),'frame_ptrs'));a.w(0); a.e(0x22);a.w(CURSOR)
a.e(0x21);a.w(FRAMES); a.e(0x22);a.w(REMAIN)
a.e(0xAF,0x32);a.w(HIDDEN); a.e(0x32);a.w(PALPHASE)
# frame0 -> page0
a.abs16(0xCD,'load_next'); a.abs16(0xCD,'flip_hidden')
# next hidden page1
a.e(0x3E,0x01,0x32);a.w(HIDDEN)
a.e(0x2A);a.w(JIFFY); a.e(0x22);a.w(LAST)
a.label('main')
a.e(0x2A);a.w(REMAIN); a.e(0x7C,0xB5); a.jr(0x20,'have_frame')
a.e(0x21);a.fix.append((len(a.b),'frame_ptrs'));a.w(0); a.e(0x22);a.w(CURSOR)
a.e(0x21);a.w(FRAMES); a.e(0x22);a.w(REMAIN)
a.label('have_frame')
a.abs16(0xCD,'load_next'); a.abs16(0xCD,'wait_frame'); a.abs16(0xCD,'flip_hidden')
a.e(0x3A);a.w(HIDDEN); a.e(0xEE,0x01,0x32);a.w(HIDDEN); a.jr(0x18,'main')

# set_vram: DE=14-bit write address
a.label('set_vram'); a.e(0xF3,0x7B,0xD3,0x99,0x7A,0xE6,0x3F,0xF6,0x40,0xD3,0x99,0xFB,0xC9)

# load_next: exact compact 2848-byte record, which may begin at any 32-byte offset
# in an 8 KiB ASCII8 bank. copy_256_safe handles mid-block bank crossings.
a.label('load_next')
a.e(0x2A);a.w(REMAIN); a.e(0x2B,0x22);a.w(REMAIN)
a.e(0x2A);a.w(CURSOR); a.e(0x7E,0x32);a.w(CURBANK); a.e(0x32);a.w(0x6800); a.e(0x23,0x5E,0x23,0x56,0x23,0x22);a.w(CURSOR)
a.e(0xEB,0x11);a.w(0x6000);a.e(0x19) # HL=mapped source 6000h + frame offset
# pattern destination
a.e(0x3A);a.w(HIDDEN); a.e(0xB7); a.jr(0x28,'pat0')
a.e(0xE5,0x11);a.w(0x0800);a.abs16(0xCD,'set_vram');a.e(0xE1);a.jr(0x18,'patgo')
a.label('pat0'); a.e(0xE5,0x11);a.w(0x0000);a.abs16(0xCD,'set_vram');a.e(0xE1)
a.label('patgo'); a.e(0x3E,0x08);a.abs16(0xCD,'copy_blocks')
# name destination
a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'name0')
a.e(0xE5,0x11);a.w(0x1C00);a.abs16(0xCD,'set_vram');a.e(0xE1);a.jr(0x18,'namego')
a.label('name0');a.e(0xE5,0x11);a.w(0x1800);a.abs16(0xCD,'set_vram');a.e(0xE1)
a.label('namego');a.e(0x3E,0x03);a.abs16(0xCD,'copy_blocks')
# colour destination A=2000 / B=2040, copy final 32 bytes safely across bank boundary
a.e(0x3A);a.w(HIDDEN);a.e(0xB7);a.jr(0x28,'col0')
a.e(0xE5,0x11);a.w(0x2040);a.abs16(0xCD,'set_vram');a.e(0xE1);a.jr(0x18,'colgo')
a.label('col0');a.e(0xE5,0x11);a.w(0x2000);a.abs16(0xCD,'set_vram');a.e(0xE1)
a.label('colgo'); a.abs16(0xCD,'copy_32_safe'); a.e(0xC9)

# copy A * 256 bytes from compact mapped stream to VDP.
# E is the block counter; copy_256_safe may use D for its split count.
a.label('copy_blocks');a.e(0x5F) # LD E,A
a.label('cb_loop');a.abs16(0xCD,'copy_256_safe');a.e(0x1D);a.jr(0x20,'cb_loop');a.e(0xC9)

# Advance compact stream to next 8 KiB ASCII8 bank and remap it at 6000h.
a.label('next_bank')
a.e(0x3A);a.w(CURBANK);a.e(0x3C,0x32);a.w(CURBANK);a.e(0x32);a.w(0x6800);a.e(0x21);a.w(0x6000);a.e(0xC9)

# Copy exactly 256 bytes, including the case where the source block straddles
# 7FFFh/8000h. This preserves OTIR speed for essentially the whole frame.
a.label('copy_256_safe')
a.e(0x7C,0xFE,0x7F);a.jr(0x20,'c256_nocross') # if H != 7Fh, cannot cross
a.e(0x7D,0xB7);a.jr(0x28,'c256_nocross')      # 7F00h exactly ends at boundary
a.e(0x55)                                     # LD D,L = bytes needed after switch
a.e(0x7D,0xED,0x44,0x47,0x0E,0x98,0xED,0xB3) # A=L; NEG; B=A; C=98; OTIR first part
a.abs16(0xCD,'next_bank')
a.e(0x42,0x0E,0x98,0xED,0xB3,0xC9)           # B=D; C=98; OTIR remainder; RET
a.label('c256_nocross')
a.e(0x01);a.w(0x0098);a.e(0xED,0xB3)          # BC=0098h => B=0 means 256 bytes
a.e(0x7C,0xFE,0x80);a.jr(0x20,'c256_ret')
a.abs16(0xCD,'next_bank')                     # block ended exactly at 8000h
a.label('c256_ret');a.e(0xC9)

# Copy 32 colour bytes. A small byte loop is cheap and handles arbitrary compact
# frame alignment without special cases. It also remaps immediately at 8000h.
a.label('copy_32_safe');a.e(0x06,0x20)         # LD B,32
a.label('c32_loop');a.e(0x7E,0xD3,0x98,0x23)  # LD A,(HL); OUT (98h),A; INC HL
a.e(0x7C,0xFE,0x80);a.jr(0x20,'c32_nowrap')
a.abs16(0xCD,'next_bank')
a.label('c32_nowrap');a.e(0x10);a.jfix.append((len(a.b),'c32_loop'));a.e(0) # DJNZ loop
a.e(0xC9)

# wait for a 20 fps cadence on either 60 Hz or 50 Hz VDPs.
# NTSC/60 Hz: always 3 jiffies. PAL/50 Hz: alternate 2,3 jiffies.
a.label('wait_frame')
a.e(0x3A);a.w(RG9SAV); a.e(0xE6,0x02); a.jr(0x20,'wf_pal')
a.e(0x0E,0x03); a.jr(0x18,'wf_loop')
a.label('wf_pal')
a.e(0x3A);a.w(PALPHASE); a.e(0xEE,0x01,0x32);a.w(PALPHASE)
a.e(0xC6,0x02,0x4F)
a.label('wf_loop');a.e(0x2A);a.w(JIFFY);a.e(0xED,0x5B);a.w(LAST);a.e(0xB7,0xED,0x52)
a.e(0x7C,0xB7);a.jr(0x20,'wf_done'); a.e(0x7D,0xB9);a.jr(0x30,'wf_done');a.e(0x76);a.jr(0x18,'wf_loop')
a.label('wf_done');a.e(0x2A);a.w(JIFFY);a.e(0x22);a.w(LAST);a.e(0xC9)

# Flip pattern/name/colour together: R4 0/1, R2 6/7, R3 80/81.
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
for i in range(FRAMES):
 off=i*FRAME_SIZE
 bank=DATA_BASE_BANK+(off>>13)
 ino=off&0x1fff
 if bank>255: raise ValueError(bank)
 a.e(bank,ino&255,(ino>>8)&255)
a.resolve()
if len(a.b)>8192: raise SystemExit(f'bank0 overflow {len(a.b)}')

# Keep a normal 2 MiB standalone image, but report actual occupied bytes and also
# emit a bank-aligned compact image useful for integration/space accounting.
full=bytearray([0xFF])*(256*BANK_SIZE)
full[:len(a.b)]=a.b
start=DATA_BASE_BANK*BANK_SIZE
full[start:start+len(logical)]=logical
outdir=ROOT/'output'; outdir.mkdir(parents=True,exist_ok=True)
full_out=outdir/'SECOND_REALITY_U2E_SCREEN1_CITY_V2K_COMPACT_ASCII8_2MB.rom'
full_out.write_bytes(full)
used_exact=start+len(logical)
used_banks=math.ceil(used_exact/BANK_SIZE)
compact_bytes=bytes(full[:used_banks*BANK_SIZE])
compact_out=outdir/f'SECOND_REALITY_U2E_SCREEN1_CITY_V2K_COMPACT_{used_banks}x8K.rom'
compact_out.write_bytes(compact_bytes)
sha=hashlib.sha256(full).hexdigest()
rep={
 'rom':full_out.name,
 'compact_rom':compact_out.name,
 'sha256_2MiB':sha,
 'rom_bytes':len(full),
 'code_table_bytes_bank0':len(a.b),
 'frame_bytes':FRAME_SIZE,
 'logical_payload_bytes':len(logical),
 'stored_payload_bytes':len(logical),
 'padding_bytes_per_frame':0,
 'data_base_bank':DATA_BASE_BANK,
 'used_exact_bytes':used_exact,
 'used_bank_aligned_bytes':len(compact_bytes),
 'used_8k_banks':used_banks,
 'free_bytes_in_2MiB_after_exact_content':len(full)-used_exact,
 'frames':FRAMES,
 'fps_target':20,
 'timing':'60Hz:3 jiffies/frame; 50Hz:alternating 2/3 jiffies/frame via RG9SAV bit1',
 'duration_s':FRAMES/20,
 'last_data_bank':DATA_BASE_BANK+((len(logical)-1)>>13),
 'mapper':'ASCII8',
 'screen':'SCREEN 1 / GRAPHIC1',
 'colors':'dark-blue sky/far, light-blue mid, cyan near, black city+ship wireframe cutouts',
 'double_buffer':'pattern 0000/0800 + name 1800/1C00 + color 2000/2040',
 'storage':'compact contiguous 2848-byte frame records; safe mid-bank streaming'
}
(ROOT/'ROM_REPORT.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps(rep,indent=2))
