#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,struct,shutil
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'build/minv_shared_dots'
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir(parents=True)
pool=list(range(736,776))+list(range(48,60))
table=b''.join(struct.pack('<H',b) for b in pool)
sha=hashlib.sha256(table).hexdigest()
expected='8e5cd7e53ad18ed1588b7dfdb3ecf5de081aa23afa55d77b7ca0ca402ca03e58'
if sha!=expected: raise SystemExit(f'MINV bank-pool table SHA mismatch: {sha}')
(OUT/'bank_pool_table.bin').write_bytes(table)
rep={'controller_bank':47,'table_offset':0x1F00,'entries':len(pool),'used_entries':29,'used_banks':list(range(736,765)),'reserve_entries':pool[29:],'sha256':sha,'note':'MINV parses 921 frames from the same DOTS stream; only banks 736..764 are reached. Reserve entries are retained byte-exact for compatibility.'}
(OUT/'manifest.json').write_text(json.dumps(rep,indent=2)+'\n')
print(json.dumps(rep))
