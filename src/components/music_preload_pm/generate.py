#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys,hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[3]
MUSIC=ROOT/'src/components/music'
OUT=ROOT/'build/music_preload_pm'
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir(parents=True)
subprocess.run([sys.executable,str(MUSIC/'s3m2opl4.py'),str(MUSIC/'2nd_pm.s3m'),'-o',str(OUT),'--max-seconds','500'],check=True,stdout=subprocess.DEVNULL)
ram=(OUT/'moonsound_ram.bin').read_bytes()
expected_ram='0323474e9fa89d3b4fa4f5f0543b0728ea1d5ffaea35bf455c8757f2ffab7f1b'
if hashlib.sha256(ram).hexdigest()!=expected_ram: raise SystemExit('2nd_pm MoonSound RAM generator SHA mismatch')
payload=ram[0x600:]
expected='207181d355837ada41affed2a5aeca4a18a1dbde31fc871ddc12b771d59b902a'
sha=hashlib.sha256(payload).hexdigest()
if sha!=expected: raise SystemExit(f'2nd_pm PCM payload SHA mismatch: {sha}')
(OUT/'pcm_payload.bin').write_bytes(payload)
# The integrated preload keeps an older sample body before PM. The resulting
# PM PCM base is +0x1CE6A in MoonSound RAM. Only the three-byte sample start
# address in each used 12-byte OPL4 wave header changes; loop/length/envelope
# bytes remain source-compiler output. Read wave count from the compiler manifest.
cm=json.loads((OUT/'manifest.json').read_text())
wave_count=int(cm['wave_variant_count'])
if wave_count!=76: raise SystemExit(f'unexpected PM wave count {wave_count}')
shift=0x1CE6A
hdr=bytearray(ram[:0x600])
for i in range(wave_count):
    o=i*12
    a=((hdr[o]&0x3f)<<16)|(hdr[o+1]<<8)|hdr[o+2]
    a+=shift
    if a>=0x400000: raise SystemExit('relocated PM wave address overflow')
    hdr[o]=(hdr[o]&0xc0)|((a>>16)&0x3f); hdr[o+1]=(a>>8)&0xff; hdr[o+2]=a&0xff
hsha=hashlib.sha256(hdr).hexdigest()
expected_h='0968ff337a2b803f42cf0237ccbd2109e68ce74379e849d6cd29c90f75a7ee05'
if hsha!=expected_h: raise SystemExit(f'PM relocated header SHA mismatch: {hsha}')
(OUT/'wave_headers_relocated.bin').write_bytes(hdr)
rep={'source':'2nd_pm.s3m','compiler':'src/components/music/s3m2opl4.py','full_ram_bytes':len(ram),'full_ram_sha256':expected_ram,'pcm_payload_bytes':len(payload),'pcm_payload_sha256':sha,'pcm_rom_offset':0x21F46A,'wave_header_bytes':len(hdr),'wave_header_sha256':hsha,'wave_header_rom_offset':0x2A8000,'wave_count':wave_count,'moonsound_sample_address_shift':shift}
(OUT/'preload_manifest.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps(rep))
