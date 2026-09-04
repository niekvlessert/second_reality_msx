#!/usr/bin/env python3
from pathlib import Path
import sys, tempfile
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/legacy'))
from z80asm import Assembler
REG8={'b':0,'c':1,'d':2,'e':3,'h':4,'l':5,'(hl)':6,'a':7}
class ExactAssembler(Assembler):
    def encode(self,op,o,u):
        if op=='jr':
            if len(o)==1: return [0x18,self.rel(o[0],2,u)]
            cc={'nz':0,'z':1,'nc':2,'c':3}
            if len(o)==2 and o[0] in cc: return [0x20+cc[o[0]]*8,self.rel(o[1],2,u)]
        if op=='outi' and not o: return [0xed,0xa3]
        if op=='otir' and not o: return [0xed,0xb3]
        if op in ('rlc','rrc') and len(o)==1 and o[0] in REG8:
            return [0xcb,({'rlc':0,'rrc':8}[op])+REG8[o[0]]]
        return super().encode(op,o,u)

def assemble(src:Path):
    # Legacy parser treats the apostrophe in AF' as a quote while stripping comments.
    # Normalize comments before passing it the source so EX AF,AF' remains legal.
    clean=[]
    for line in src.read_text().splitlines():
        clean.append(line.split(';',1)[0].rstrip())
    tmp=src.parent/'.kernel.normalized.tmp.asm'
    tmp.write_text('\n'.join(clean)+'\n')
    try:
        return ExactAssembler().assemble(tmp)
    finally:
        tmp.unlink(missing_ok=True)

if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('usage: assemble_exact.py source.asm output.bin')
    data,org,_,_=assemble(Path(sys.argv[1])); Path(sys.argv[2]).write_bytes(data)
    print(f'{len(data)} bytes @ ${org:04X}')
