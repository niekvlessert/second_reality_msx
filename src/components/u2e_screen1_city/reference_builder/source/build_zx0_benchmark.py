from pathlib import Path
import sys, struct, json
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(Path(__file__).resolve().parent))
import zx0_codec
raw=(ROOT/'build'/'dynamic20_payload.bin').read_bytes(); FS=2848
SEL=[0,46,300,575,587]
packed=[]
for i in SEL:
    p=zx0_codec.compress_optimal(raw[i*FS:(i+1)*FS],timeout=3.0)
    packed.append(p)

class A:
    def __init__(self,org): self.org=org; self.b=bytearray(); self.labels={}; self.absfix=[]; self.relfix=[]
    @property
    def pc(self): return self.org+len(self.b)
    def label(self,n): self.labels[n]=self.pc
    def e(self,*x): self.b+=bytes(x)
    def w(self,v): self.b+=struct.pack('<H',v&0xffff)
    def abs(self,op,l): self.e(op); self.absfix.append((len(self.b),l)); self.w(0)
    def ed43(self,l,add=0): self.e(0xED,0x43); self.absfix.append((len(self.b),l,add)); self.w(0)
    def rel(self,op,l): self.e(op); self.relfix.append((len(self.b),l)); self.e(0)
    def resolve(self):
        for f in self.absfix:
            p,l,*rest=f; add=rest[0] if rest else 0; struct.pack_into('<H',self.b,p,(self.labels[l]+add)&0xffff)
        for p,l in self.relfix:
            d=self.labels[l]-(self.org+p+1)
            if not -128<=d<=127: raise ValueError(('rel',l,d))
            self.b[p]=d&255

def build_turbo():
    a=A(0xC800)
    a.label('start')
    a.e(0x01);a.w(0xFFFF)                  # ld bc,ffff
    a.ed43('last_offset',1)                 # ld (last_offset+1),bc
    a.e(0x03,0x3E,0x80)                    # inc bc; ld a,80
    a.rel(0x18,'literals')
    a.label('new_offset')
    a.e(0x0E,0xFE,0x87)                    # ld c,fe; add a,a
    a.abs(0xC2,'new_offset_skip')           # jp nz
    a.e(0x7E,0x23,0x17)                    # ld a,(hl);inc hl;rla
    a.label('new_offset_skip')
    a.abs(0xD4,'elias')                     # call nc
    a.e(0x0C,0xC8,0x41,0x4E,0x23,0xCB,0x18,0xCB,0x19) # inc c;ret z;ld b,c;ld c,(hl);inc hl;rr b;rr c
    a.ed43('last_offset',1)
    a.e(0x01);a.w(1)
    a.abs(0xD4,'elias'); a.e(0x03)
    a.label('copy')
    a.e(0xE5)
    a.label('last_offset'); a.e(0x21);a.w(0)
    a.e(0x19,0xED,0xB0,0xE1,0x87)          # add hl,de; ldir; pop hl; add a,a
    a.rel(0x38,'new_offset')
    a.label('literals')
    a.e(0x0C,0x87)
    a.abs(0xC2,'literals_skip')
    a.e(0x7E,0x23,0x17)
    a.label('literals_skip')
    a.abs(0xD4,'elias')
    a.e(0xED,0xB0,0x87)
    a.rel(0x38,'new_offset')
    a.e(0x0C,0x87)
    a.abs(0xC2,'last_offset_skip')
    a.e(0x7E,0x23,0x17)
    a.label('last_offset_skip')
    a.abs(0xD4,'elias')
    a.abs(0xC3,'copy')
    a.label('elias')
    a.e(0x87,0xCB,0x11,0x87)
    a.rel(0x30,'elias')
    a.e(0xC0,0x7E,0x23,0x17,0xD8)
    for _ in range(3): a.e(0x87,0xCB,0x11,0x87,0xD8)
    a.label('elias_loop')
    a.e(0x87,0xCB,0x11,0xCB,0x10,0x87)
    a.rel(0x30,'elias_loop')
    a.e(0xC0,0x7E,0x23,0x17)
    a.rel(0x30,'elias_loop')
    a.e(0xC9)
    a.resolve()
    return bytes(a.b)

turbo=build_turbo()
assert len(turbo)==126, len(turbo)

# Main ROM program. Results: C100.. decode ticks, C110.. decode+VRAM ticks, C0FF=A5 when done.
m=A(0x4000)
m.e(ord('A'),ord('B'));m.w(0x4010);[m.w(0) for _ in range(6)]
assert len(m.b)==16
m.label('main')
m.e(0xF3,0x31);m.w(0xF380);m.e(0xFB) # DI; LD SP; EI
# map bank1 at 6000
m.e(0x3E,0x01,0x32);m.w(0x6800)
# copy decoder blob to C800
m.e(0x21);m.absfix.append((len(m.b),'decoder_blob'));m.w(0)
m.e(0x11);m.w(0xC800);m.e(0x01);m.w(len(turbo));m.e(0xED,0xB0)
# For each sample: benchmark decode 50x, then decode+VRAM 50x.
for si,idx in enumerate(SEL):
    src_label=f'src{si}'
    # sync to jiffy transition
    m.e(0x2A);m.w(0xFC9E)                 # ld hl,(JIFFY)
    m.label(f'wait{si}a');m.e(0xED,0x5B);m.w(0xFC9E);m.e(0xB7,0xED,0x52);m.rel(0x28,f'wait{si}a')
    # start = current jiffy -> C080
    m.e(0x2A);m.w(0xFC9E);m.e(0x22);m.w(0xC080)
    m.e(0x3E,50,0x32);m.w(0xC082)
    m.label(f'dloop{si}')
    m.e(0x21);m.absfix.append((len(m.b),src_label));m.w(0)
    m.e(0x11);m.w(0xD000);m.e(0xCD);m.w(0xC800)
    m.e(0x3A);m.w(0xC082);m.e(0x3D,0x32);m.w(0xC082);m.rel(0x20,f'dloop{si}')
    # delta jiffy -> C100+2*si
    m.e(0x2A);m.w(0xFC9E);m.e(0xED,0x5B);m.w(0xC080);m.e(0xB7,0xED,0x52);m.e(0x22);m.w(0xC100+2*si)
    # combined benchmark 50x
    m.e(0x2A);m.w(0xFC9E);m.e(0x22);m.w(0xC080);m.e(0x3E,50,0x32);m.w(0xC082)
    m.label(f'cloop{si}')
    m.e(0x21);m.absfix.append((len(m.b),src_label));m.w(0)
    m.e(0x11);m.w(0xD000);m.e(0xCD);m.w(0xC800)
    m.abs(0xCD,'copy_vram')
    m.e(0x3A);m.w(0xC082);m.e(0x3D,0x32);m.w(0xC082);m.rel(0x20,f'cloop{si}')
    m.e(0x2A);m.w(0xFC9E);m.e(0xED,0x5B);m.w(0xC080);m.e(0xB7,0xED,0x52);m.e(0x22);m.w(0xC110+2*si)
# done marker
m.e(0x3E,0xA5,0x32);m.w(0xC0FF)
m.label('halt');m.e(0x76);m.rel(0x18,'halt')

# Copy D000..DB1F to VRAM 0000 (2848 bytes = 11*256+32). Interrupt-safe address setup.
m.label('copy_vram')
m.e(0xF3,0xAF,0xD3,0x99,0x3E,0x40,0xD3,0x99,0xFB)
m.e(0x21);m.w(0xD000);m.e(0x16,11)       # HL; D=11 blocks
m.label('vb');m.e(0x01);m.w(0x0098);m.e(0xED,0xB3,0x15);m.rel(0x20,'vb')
m.e(0x06,32)
m.label('v32');m.e(0x7E,0xD3,0x98,0x23,0x10);m.relfix.append((len(m.b),'v32'));m.e(0)
m.e(0xC9)
while len(m.b)<0x500: m.e(0)
m.label('decoder_blob');m.b+=turbo
# Put all compressed sample data in bank1 at 6000; source labels are absolute 6000+offset.
# Resolve main labels for bank1 source addresses manually by pre-registering labels.
off=0
for si,p in enumerate(packed):
    m.labels[f'src{si}']=0x6000+off
    off+=len(p)
if off>8192: raise SystemExit(off)
m.resolve()
if len(m.b)>8192: raise SystemExit(('bank0',len(m.b)))
rom=bytearray([0xFF])*(2*8192)
rom[:len(m.b)]=m.b
pos=8192
for p in packed:
    rom[pos:pos+len(p)]=p; pos+=len(p)
out=ROOT/'output'/'ZX0_TURBO_BENCH_NMS8250.rom';out.write_bytes(rom)
(ROOT/'build'/'zx0_bench_meta.json').write_text(json.dumps({'selected':SEL,'packed_sizes':[len(x) for x in packed],'turbo_bytes':len(turbo),'repeats':50},indent=2)+'\n')
print('ROM',out,'bank1 packed',off,'decoder',len(turbo),'sizes',[len(x) for x in packed])
