#!/usr/bin/env python3
"""Small deterministic two-pass Z80 assembler.

This is the same deliberately small assembler family used in the shared KSP
sources.  This copy keeps real JR encoding and only implements the subset used
by this standalone intro test ROM.
"""
from __future__ import annotations
import ast,re,sys
from dataclasses import dataclass
from pathlib import Path
class AsmError(Exception): pass
@dataclass
class Line: path:Path; number:int; text:str
REG8={'b':0,'c':1,'d':2,'e':3,'h':4,'l':5,'(hl)':6,'a':7}
REG16={'bc':0,'de':1,'hl':2,'sp':3}
PUSH16={'bc':0,'de':1,'hl':2,'af':3}
CC={'nz':0,'z':1,'nc':2,'c':3,'po':4,'pe':5,'p':6,'m':7}
JRCC={'nz':0,'z':1,'nc':2,'c':3}
def split_csv(s):
    out=[];cur=[];depth=0;quote=None;esc=False
    for ch in s:
        if quote:
            cur.append(ch)
            if esc: esc=False
            elif ch=='\\': esc=True
            elif ch==quote: quote=None
        elif ch in "'\"": quote=ch;cur.append(ch)
        elif ch=='(': depth+=1;cur.append(ch)
        elif ch==')': depth-=1;cur.append(ch)
        elif ch==',' and depth==0: out.append(''.join(cur).strip());cur=[]
        else: cur.append(ch)
    if cur or s.strip(): out.append(''.join(cur).strip())
    return out
def strip_comment(s):
    quote=None;esc=False
    for i,ch in enumerate(s):
        if quote:
            if esc: esc=False
            elif ch=='\\': esc=True
            elif ch==quote: quote=None
        elif ch in "'\"": quote=ch
        elif ch==';': return s[:i]
    return s
def lower_outside_quotes(s):
    out=[];q=None
    for ch in s:
        if q:
            out.append(ch)
            if ch==q:q=None
        elif ch in "'\"":q=ch;out.append(ch)
        else:out.append(ch.lower())
    return ''.join(out)
def normalize_expr(e):
    e=e.strip().replace('$','__pc__')
    return re.sub(r'\b([0-9A-Fa-f]+)[Hh]\b',lambda m:'0x'+m.group(1),e)
class EV(ast.NodeVisitor):
    def __init__(self,s,p,u):self.s=s;self.p=p;self.u=u
    def visit_Expression(self,n):return self.visit(n.body)
    def visit_Constant(self,n):
        if isinstance(n.value,(int,bool)):return int(n.value)
        if isinstance(n.value,str) and len(n.value)==1:return ord(n.value)
        raise AsmError('bad constant')
    def visit_Name(self,n):
        if n.id=='__pc__':return self.p
        k=n.id.lower()
        if k in self.s:return self.s[k]
        if self.u:return 0
        raise AsmError('unknown symbol '+n.id)
    def visit_UnaryOp(self,n):
        v=self.visit(n.operand)
        if isinstance(n.op,ast.USub):return -v
        if isinstance(n.op,ast.UAdd):return v
        if isinstance(n.op,ast.Invert):return ~v
        raise AsmError('bad unary')
    def visit_BinOp(self,n):
        a=self.visit(n.left);b=self.visit(n.right)
        if isinstance(n.op,ast.Add):return a+b
        if isinstance(n.op,ast.Sub):return a-b
        if isinstance(n.op,ast.Mult):return a*b
        if isinstance(n.op,ast.FloorDiv):return a//b
        if isinstance(n.op,ast.Mod):return a%b
        if isinstance(n.op,ast.LShift):return a<<b
        if isinstance(n.op,ast.RShift):return a>>b
        if isinstance(n.op,ast.BitOr):return a|b
        if isinstance(n.op,ast.BitAnd):return a&b
        if isinstance(n.op,ast.BitXor):return a^b
        raise AsmError('bad binop')
    def generic_visit(self,n):raise AsmError('unsupported expr '+type(n).__name__)
def ev(e,s,p,u=False):
    return EV(s,p,u).visit(ast.parse(normalize_expr(e),mode='eval'))
def ind(s):return len(s)>=2 and s[0]=='(' and s[-1]==')'
def inn(s):return s[1:-1].strip()
def word(v):return [v&255,(v>>8)&255]
class Assembler:
    def __init__(self):self.symbols={};self.lines=[];self.origin=None;self.pc=0;self.output=bytearray();self.listing=[]
    def load(self,path):
        path=path.resolve()
        for n,raw in enumerate(path.read_text().splitlines(),1):
            t=strip_comment(raw).rstrip();m=re.match(r'^\s*include\s+[\'\"](.+?)[\'\"]\s*$',t,re.I)
            if m:self.load((path.parent/m.group(1)).resolve())
            else:self.lines.append(Line(path,n,t))
    def imm(self,s,u):return ev(s,self.symbols,self.pc,u)
    def rel(self,s,l,u):
        d=self.imm(s,u)-(self.pc+l)
        if not u and not -128<=d<=127:raise AsmError(f'JR range {d}')
        return d&255
    def enc(self,op,o,u):
        one={'nop':0x00,'rlca':0x07,'rrca':0x0f,'rla':0x17,'rra':0x1f,'cpl':0x2f,'scf':0x37,'ccf':0x3f,'halt':0x76,'exx':0xd9,'di':0xf3,'ei':0xfb,'ret':0xc9}
        if op in one and not o:return [one[op]]
        if op=='ldir' and not o:return [0xed,0xb0]
        if op=='otir' and not o:return [0xed,0xb3]
        if op=='ret' and len(o)==1 and o[0] in CC:return [0xc0+CC[o[0]]*8]
        if op=='jp':
            if len(o)==1:
                if o[0]=='(hl)':return [0xe9]
                return [0xc3]+word(self.imm(o[0],u))
            if len(o)==2 and o[0] in CC:return [0xc2+CC[o[0]]*8]+word(self.imm(o[1],u))
        if op=='jr':
            if len(o)==1:return [0x18,self.rel(o[0],2,u)]
            if len(o)==2 and o[0] in JRCC:return [0x20+JRCC[o[0]]*8,self.rel(o[1],2,u)]
        if op=='djnz' and len(o)==1:return [0x10,self.rel(o[0],2,u)]
        if op=='call':
            if len(o)==1:return [0xcd]+word(self.imm(o[0],u))
            if len(o)==2 and o[0] in CC:return [0xc4+CC[o[0]]*8]+word(self.imm(o[1],u))
        if op=='push' and len(o)==1 and o[0] in PUSH16:return [0xc5+PUSH16[o[0]]*0x10]
        if op=='pop' and len(o)==1 and o[0] in PUSH16:return [0xc1+PUSH16[o[0]]*0x10]
        if op=='ex' and o==['de','hl']:return [0xeb]
        if op=='ld' and len(o)==2:
            d,s=o
            if d in REG8 and s in REG8:return [0x40+REG8[d]*8+REG8[s]]
            if d=='sp' and s=='hl':return [0xf9]
            if d in REG8 and not ind(s):return [0x06+REG8[d]*8,self.imm(s,u)&255]
            if d in REG16 and not ind(s):return [0x01+REG16[d]*0x10]+word(self.imm(s,u))
            if d=='a' and s=='(bc)':return [0x0a]
            if d=='a' and s=='(de)':return [0x1a]
            if d=='(bc)' and s=='a':return [0x02]
            if d=='(de)' and s=='a':return [0x12]
            if ind(d):
                x=inn(d)
                if x=='hl' and s in REG8:return [0x70+REG8[s]]
                if x=='hl':return [0x36,self.imm(s,u)&255]
                a=self.imm(x,u)
                if s=='a':return [0x32]+word(a)
                if s=='hl':return [0x22]+word(a)
            if ind(s):
                x=inn(s)
                if x=='hl' and d in REG8:return [0x46+REG8[d]*8]
                a=self.imm(x,u)
                if d=='a':return [0x3a]+word(a)
                if d=='hl':return [0x2a]+word(a)
        if op in ('inc','dec') and len(o)==1:
            x=o[0]
            if x in REG8:return [(0x04 if op=='inc' else 0x05)+REG8[x]*8]
            if x in REG16:return [(0x03 if op=='inc' else 0x0b)+REG16[x]*0x10]
        if op=='add' and len(o)==2:
            if o[0]=='hl' and o[1] in REG16:return [0x09+REG16[o[1]]*0x10]
            if o[0]=='a':return [0x80+REG8[o[1]]] if o[1] in REG8 else [0xc6,self.imm(o[1],u)&255]
        if op=='sub' and len(o)==1:return [0x90+REG8[o[0]]] if o[0] in REG8 else [0xd6,self.imm(o[0],u)&255]
        if op in ('and','xor','or','cp') and len(o)==1:
            base={'and':0xa0,'xor':0xa8,'or':0xb0,'cp':0xb8}[op];ii={'and':0xe6,'xor':0xee,'or':0xf6,'cp':0xfe}[op]
            return [base+REG8[o[0]]] if o[0] in REG8 else [ii,self.imm(o[0],u)&255]
        if op in ('rl','rr','sla','sra','srl') and len(o)==1 and o[0] in REG8:
            base={'rl':0x10,'rr':0x18,'sla':0x20,'sra':0x28,'srl':0x38}[op];return [0xcb,base+REG8[o[0]]]
        if op=='out' and len(o)==2 and ind(o[0]) and inn(o[0])!='c' and o[1]=='a':return [0xd3,self.imm(inn(o[0]),u)&255]
        if op=='in' and len(o)==2 and o[0]=='a' and ind(o[1]) and inn(o[1])!='c':return [0xdb,self.imm(inn(o[1]),u)&255]
        raise AsmError('unsupported: '+op+' '+','.join(o))
    def line(self,L,p):
        s=L.text.strip()
        if not s:return b''
        while True:
            m=re.match(r'^([A-Za-z_.$][\w.$]*):\s*(.*)$',s)
            if not m:break
            if p==1:self.symbols[m.group(1).lower()]=self.pc
            s=m.group(2).strip()
            if not s:return b''
        m=re.match(r'^([A-Za-z_.$][\w.$]*)\s+equ\s+(.+)$',s,re.I)
        if m:
            if p==1:self.symbols[m.group(1).lower()]=ev(m.group(2),self.symbols,self.pc,True)
            return b''
        q=s.split(None,1);op=q[0].lower();args=q[1].strip() if len(q)>1 else ''
        if op=='org':
            v=ev(args,self.symbols,self.pc,p==1)
            if self.origin is None:self.origin=v
            self.pc=v;return b''
        if op in ('db','defb'):
            out=bytearray()
            for it in split_csv(args):
                it=it.strip()
                if len(it)>=2 and it[0] in "'\"" and it[-1]==it[0]:out.extend(ast.literal_eval(it).encode('latin1'))
                else:out.append(ev(it,self.symbols,self.pc+len(out),p==1)&255)
            return bytes(out)
        if op in ('dw','defw'):
            out=bytearray()
            for it in split_csv(args):out.extend(word(ev(it,self.symbols,self.pc+len(out),p==1)))
            return bytes(out)
        if op in ('ds','defs'):
            v=split_csv(args);n=ev(v[0],self.symbols,self.pc,p==1);f=ev(v[1],self.symbols,self.pc,p==1) if len(v)>1 else 0;return bytes([f&255])*n
        return bytes(self.enc(op,[lower_outside_quotes(x.strip()) for x in split_csv(args)] if args else [],p==1))
    def assemble(self,path):
        self.load(path)
        for p in (1,2):
            self.pc=0;self.origin=None;self.output=bytearray();self.listing=[]
            for L in self.lines:
                try:d=self.line(L,p)
                except Exception as e:raise AsmError(f'{L.path}:{L.number}: {e}\n {L.text}') from e
                if d:
                    if p==2:
                        n=self.pc-self.origin
                        if len(self.output)<n:self.output.extend(b'\0'*(n-len(self.output)))
                        if len(self.output)!=n:raise AsmError('overlap')
                        self.output.extend(d);self.listing.append((self.pc,d,L))
                    self.pc+=len(d)
        return bytes(self.output),self.origin,self.symbols,self.listing
def main(argv):
    if len(argv)<3:return 2
    a=Assembler();d,o,s,l=a.assemble(Path(argv[1]));Path(argv[2]).write_bytes(d)
    if len(argv)>3:Path(argv[3]).write_text('\n'.join(f'{k} = 0x{v:04X}' for k,v in sorted(s.items(),key=lambda x:(x[1],x[0])))+'\n')
    if len(argv)>4:Path(argv[4]).write_text('\n'.join(f'{pc:04X}  {" ".join(f"{x:02X}" for x in b):<30}  {L.text}' for pc,b,L in l)+'\n')
    print(f'assembled {len(d)} bytes at 0x{o:04X} -> {argv[2]}');return 0
if __name__=='__main__':raise SystemExit(main(sys.argv))
