#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'build/jplogo_runtime'; OUT.mkdir(parents=True,exist_ok=True)
ASM=ROOT/'tools/legacy/z80asm.py'
out=OUT/'bank696_runtime_7800_0175.bin'
subprocess.run([sys.executable,str(ASM),str(HERE/'runtime.asm'),str(out)],check=True,stdout=subprocess.DEVNULL)
x=out.read_bytes()
if len(x)!=0x175: raise SystemExit(f'JP-logo runtime size mismatch: {len(x)} != 373')
sha=hashlib.sha256(x).hexdigest()
manifest={'format':'Second Reality JP-logo controller source v1','bank':696,'bank_offset':0x1800,'cpu_origin':'0x7800','length':len(x),'sha256':sha,'runtime_copy':'0x78A6..0x7954 -> 0xC8F2..0xC9A0','stale_lower_bank_range':'0x0000..0x17FF intentionally blank; renderer maps bank54 before reading 24-byte frame records'}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(out); print(sha)
