#!/usr/bin/env python3
"""Exact-Z80 wrapper around the project assembler.

The historical project assembler deliberately expands JR into JP for generated
code. Resident recovered runtime must preserve instruction widths/cycles, so this
wrapper restores native JR/JR cc and the two block-output instructions used here.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/legacy'))
from z80asm import Assembler, AsmError  # noqa: E402
class ExactAssembler(Assembler):
    def encode(self,op,o,u):
        if op=='jr':
            if len(o)==1: return [0x18,self.rel(o[0],2,u)]
            jrcc={'nz':0,'z':1,'nc':2,'c':3}
            if len(o)==2 and o[0] in jrcc: return [0x20+jrcc[o[0]]*8,self.rel(o[1],2,u)]
        if op=='outi' and not o: return [0xED,0xA3]
        if op=='otir' and not o: return [0xED,0xB3]
        return super().encode(op,o,u)
def assemble(path:Path):
    return ExactAssembler().assemble(path)
if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('usage: assemble_exact.py input.asm output.bin')
    data,origin,_,_=assemble(Path(sys.argv[1])); Path(sys.argv[2]).write_bytes(data)
    print(f'assembled {len(data)} bytes at 0x{origin:04X} -> {sys.argv[2]}')
