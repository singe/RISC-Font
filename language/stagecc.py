"""Tiny, deliberately restricted freestanding C frontend for LLVM.
The accepted subset uses only unsigned locals, byte pointers, structured
control flow, array indexing and the two stage callbacks. Reject other ASTs.
"""
import ast,subprocess
from pycparser import c_ast as C,c_parser
class Frontend:
    def __init__(self):
        self.lines=[]
        self.types={'args':'argv','buf':'ptr'}
        self.idx=0
        self.closed=False
    def fresh(self):
        self.idx+=1
        return 'v'+str(self.idx)
    def emit(self,line):
        self.lines.append('  '+line)
    def temp(self,line):
        name='%'+self.fresh()
        self.emit(name+' = '+line)
        return name
    def label(self,name):
        self.lines.append(name+':')
        self.closed=False
    def jump(self,name):
        if not self.closed:self.emit('br label %'+name)
        self.closed=True
    def addr(self,x):
        if isinstance(x,C.ID):
            return ('ptr' if self.types[x.name]!='i32' else 'i32'),'%local.'+x.name
        if isinstance(x,C.ArrayRef) and isinstance(x.name,C.ID):
            kind=self.types[x.name.name]
            typ={'argv':'ptr','ptr':'i8'}[kind]
            return typ,self.temp(f'getelementptr {typ}, ptr {self.expr(x.name)}, i32 {self.expr(x.subscript)}')
        raise ValueError(x)
    def pointer(self,x):
        return ((isinstance(x,C.ID) and self.types.get(x.name) in ('ptr','argv')) or
                (isinstance(x,C.ArrayRef) and self.types[x.name.name]=='argv'))
    def expr(self,x):
        if isinstance(x,C.Constant):
            if x.type=='char':return str(ord(ast.literal_eval(x.value)))
            if x.type=='int':return str(int(x.value,0))
        if isinstance(x,(C.ID,C.ArrayRef)):
            typ,addr=self.addr(x)
            v=self.temp(f'load {typ}, ptr {addr}')
            return self.temp(f'zext i8 {v} to i32') if typ=='i8' else v
        if isinstance(x,C.BinaryOp):
            a,b=self.expr(x.left),self.expr(x.right)
            if self.pointer(x.left):
                if x.op=='+':return self.temp(f'getelementptr i8, ptr {a}, i32 {b}')
                if x.op not in ('==','!=') or b!='0':raise ValueError(x)
                v=self.temp('icmp '+('eq' if x.op=='==' else 'ne')+f' ptr {a}, null')
                return self.temp(f'zext i1 {v} to i32')
            op={'==':'eq','!=':'ne','<':'ult','>':'ugt','<=':'ule','>=':'uge'}.get(x.op)
            if op:
                v=self.temp(f'icmp {op} i32 {a}, {b}')
                return self.temp(f'zext i1 {v} to i32')
            op={'+':'add','-':'sub','<<':'shl','>>':'lshr','|':'or','&':'and','^':'xor'}[x.op]
            return self.temp(f'{op} i32 {a}, {b}')
        if isinstance(x,C.FuncCall) and x.name.name in ('read','write'):
            p,n=x.args.exprs
            return self.temp(f'call i32 %{x.name.name}(ptr {self.expr(p)}, i32 {self.expr(n)})')
        raise ValueError(x)
    def assign(self,t,d,v):
        if t=='i8':v=self.temp('trunc i32 '+v+' to i8')
        self.emit(f'store {t} {v}, ptr {d}')
    def statement(self,x):
        if isinstance(x,C.Compound):
            for child in x.block_items or []:self.statement(child)
        elif isinstance(x,C.Decl):
            if x.name in self.types or x.name in ('read','write'):raise ValueError(x)
            if isinstance(x.type,C.PtrDecl) and x.type.type.type.names==['byte']:typ='ptr'
            elif isinstance(x.type,C.TypeDecl) and x.type.type.names==['unsigned']:typ='i32'
            else:raise ValueError(x)
            self.types[x.name]=typ
            dst='%local.'+x.name
            self.emit(dst+' = alloca '+typ)
            if x.init:self.assign(typ,dst,self.expr(x.init))
        elif isinstance(x,C.Assignment) and x.op=='=':
            self.assign(*self.addr(x.lvalue),self.expr(x.rvalue))
        elif isinstance(x,C.FuncCall):self.expr(x)
        elif isinstance(x,C.Return):
            self.emit('ret i32 '+self.expr(x.expr))
            self.closed=True
        elif isinstance(x,(C.If,C.While)):
            loop=isinstance(x,C.While)
            head,yes,no,end=[self.fresh() for i in range(4)]
            if loop:
                self.jump(head)
                self.label(head)
            cond=self.temp('icmp ne i32 '+self.expr(x.cond)+', 0')
            self.emit(f'br i1 {cond}, label %{yes}, label %{no}')
            self.label(yes)
            self.statement(x.stmt if loop else x.iftrue)
            self.jump(head if loop else end)
            self.label(no)
            if not loop:
                if x.iffalse:self.statement(x.iffalse)
                self.jump(end)
                self.label(end)
        else:raise ValueError(x)
    def lower(self,path):
        source=subprocess.check_output(['gcc','-E','-P','-ffreestanding',str(path)],text=True)
        unit=c_parser.CParser().parse(source)
        fn,=[f for f in unit.ext if isinstance(f,C.FuncDef)]
        assert fn.decl.name==path.stem
        assert [p.name for p in fn.decl.type.args.params]==['read','write','args','buf']
        # Have GCC type-check the function and ABI too.
        subprocess.run(['gcc','-x','c','-ffreestanding','-fsyntax-only','-Werror','-'],input=source+'\nstage check_abi = '+path.stem+';',text=True,check=True)
        self.lines=['target datalayout = "e-m:e-p:32:32-i64:64-n32-S128"',
                    'target triple = "riscv32-unknown-elf"',
                    f'define i32 @{path.stem}(ptr %read, ptr %write, ptr %args, ptr %buf) {{','entry:']
        for v in ('args','buf'):
            self.emit(f'%local.{v} = alloca ptr')
            self.emit(f'store ptr %{v}, ptr %local.{v}')
        self.statement(fn.body)
        return ('\n'.join(self.lines)+'\n}\n').encode()
