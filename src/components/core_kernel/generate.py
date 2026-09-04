#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
M=json.loads((HERE/'manifest.json').read_text())
OUT=ROOT/'build/core_kernel/bank_0000.bin'
OUT.parent.mkdir(parents=True,exist_ok=True)
subprocess.run([sys.executable,str(HERE/'assemble_exact.py'),str(HERE/'kernel.asm'),str(OUT)],check=True,stdout=subprocess.DEVNULL)
data=OUT.read_bytes()
if len(data)!=M['bank_size']:
    raise SystemExit(f"bank0 size mismatch: {len(data)} != {M['bank_size']}")
sha=hashlib.sha256(data).hexdigest()
if sha!=M['expected_bank_sha256']:
    raise SystemExit(f"bank0 SHA mismatch: {sha} != {M['expected_bank_sha256']}")
print(f'bank0 source: {len(data)} bytes sha256={sha}')
