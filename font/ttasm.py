"""Small emitter for stock TrueType instructions; no external VM or code execution."""
from fontTools.ttLib.tables.ttProgram import Program, opcodeDict
codes={v[0]:k for k,v in opcodeDict.items() if v[1]==0}
class Expr:
    def __init__(self,code):self.code=code
    def bin(self,b,op):return Expr(self.code+ex(b).code+[codes[op]])
    def __add__(self,b):return self.bin(b,'ADD')
    def __radd__(self,b):return ex(b)+self
    def __sub__(self,b):return self.bin(b,'SUB')
    def __rsub__(self,b):return ex(b)-self
    def eq(self,b):return self.bin(b,'EQ')
    def ne(self,b):return self.bin(b,'NEQ')
    def lt(self,b):return self.bin(b,'LT')
    def ge(self,b):return self.bin(b,'GTEQ')
    def gt(self,b):return self.bin(b,'GT')
    def and_(self,b):return self.bin(b,'AND')
    def or_(self,b):return self.bin(b,'OR')
    def not_(self):return Expr(self.code+[codes['NOT']])
    def mul(self,n):return self.bin(n*64,'MUL')
    def q(self,n):
        # DIV computes trunc(a * 64 / b). With an integer-scaled divisor
        # n*64 and a nonnegative integer a, that is directly floor(a/n).
        # Split only where needed so the divisor fits in signed PUSHW.
        assert n>0 and n&(n-1)==0
        if n==1:return self
        if n>256:return self.q(256).q(n//256)
        return Expr(self.code+push(n*64)+[codes['DIV']])
    def mod(self,n):
        # Evaluate the input once, preserving it on the TT stack.
        return Expr(self.code+[codes['DUP']]+Expr([]).q(n).mul(n).code+[codes['SUB']])
def push(n):
    if 0<=n<=255:return [0xb0,n]
    if -32768<=n<=32767:return [0xb8,(n>>8)&255,n&255]
    if n<0:return push(-n)+[codes['NEG']]
    h,l=divmod(n,256);return push(h)+push(16384)+[codes['MUL']]+push(l)+[codes['ADD']]
def ex(n):return n if isinstance(n,Expr) else Expr(push(n))
def read(n):return Expr(ex(n).code+[codes['RS']])
class Emitter:
    def __init__(self):self.code=[]
    def put(self,*items):
        for a in items:
            if isinstance(a,str):self.code.append(codes[a])
            elif isinstance(a,Expr):self.code.extend(a.code)
            else:self.code.extend(push(a))
    def ws(self,n,v):self.put(ex(n),ex(v),'WS')
    def iff(self,cond,yes,no=None):
        self.put(cond,'IF');yes()
        if no is not None:self.put('ELSE');no()
        self.put('EIF')
    def cases(self,cond,items,default):
        if not items:default();return
        a,body=items[0]
        self.iff(cond.eq(a),body,lambda:self.cases(cond,items[1:],default))
    def call(self,f):self.put(ex(f),'CALL')
    def loop(self,n,f):self.put(ex(n),ex(f),'LOOPCALL')
    def fdef(self,n,body):self.put(n,'FDEF');body();self.put('ENDF')
    def program(self):
        p=Program();p.fromBytecode(self.code);return p
