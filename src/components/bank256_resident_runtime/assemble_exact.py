#!/usr/bin/env python3
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]; sys.path.insert(0,str(ROOT/'tools/legacy'))
from z80asm import Assembler,is_indirect,word
class ExactAssembler(Assembler):
    def encode(self,op,o,u):
        if op=='jr':
            if len(o)==1:return [0x18,self.rel(o[0],2,u)]
            cc={'nz':0,'z':1,'nc':2,'c':3}
            if len(o)==2 and o[0] in cc:return [0x20+cc[o[0]]*8,self.rel(o[1],2,u)]
        if op=='outi' and not o:return [0xED,0xA3]
        if op=='otir' and not o:return [0xED,0xB3]
        if op=='ld' and len(o)==2 and o[0]=='ix' and not is_indirect(o[1]):return [0xDD,0x21]+word(self.imm(o[1],u))
        if op=='add' and len(o)==2 and o[0]=='ix' and o[1] in ('bc','de','ix','sp'):return [0xDD,{'bc':0x09,'de':0x19,'ix':0x29,'sp':0x39}[o[1]]]
        if op=='push' and o==['ix']:return [0xDD,0xE5]
        if op=='pop' and o==['ix']:return [0xDD,0xE1]
        return super().encode(op,o,u)
def assemble(path:Path):return ExactAssembler().assemble(path)
if __name__=='__main__':
    data,origin,_,_=assemble(Path(sys.argv[1]));Path(sys.argv[2]).write_bytes(data);print(f'assembled {len(data)} bytes at 0x{origin:04X}')
