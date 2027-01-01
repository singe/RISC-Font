"""RV32I instruction records, register slots and TrueType function IDs."""
COLS,ROWS=32,4
NOUT=COLS*ROWS
MAX_INPUT=128
ROM_END=0x2800; EXT_BASE=0x6000; RAM_START=0x2800; RAM_END=0x5000
INPUT=0x5400; PAYLOAD=0x5600; UART=0x5c00; GATE=0x5c04; DMA=0x5c08; COMMIT=0x5c0c; ACTIVATE=0x5c10; STATE_FLAG=0x5500
EXEC_BASE=0x2800; EXEC_MAX=1024; PAYLOAD_MAX=16+EXEC_MAX; GROUPS=(PAYLOAD_MAX+6)//7
STATE_BASE=0x2c00; STATE_SIZE=0x18c0; PREV_SIZE=0x1580; LEGACY_SIZE=0x900; STATE_GROUPS=(STATE_SIZE+6)//7
LEGACY_BANK=0x3100; NAMED_BANKS=0x3580; CATALOGUE_END=0x44c0
SCREEN_POINTS=NOUT*35*4
MEM=256; DECODE=24000
OUT=128
# Two 16-bit limbs per 32-bit register. 0..31 low, 32..63 high.
PC,STOP,STATUS,CYCLES,NEXT,PTR,RD,R1,R2,IL,IH,OFF,AL,AH,BL,BH,VL,VH,ADR,ADH,T0,T1,T2,MODE,BITBASE,BITA,BITB,BITRES,BITMUL,CURSOR,CELL,ROWIDX,PIX,POINT,CHAR,ROWVAL,CLEARPTR,SHIFT=range(64,102)
OPID,D0,D1,D2,D3,F3,F7,OPCODE,EXEC_LEN,DYN_COUNT=range(102,112)
DYNAMIC_LEN,PACK_PTR,COPY_PTR,CACHE_PTR,CACHE_MISS=range(112,117)
PACK_BASE,PACK_MAX,STATE_MODE,COMMITTED,EXPORT_PTR=range(117,122)
COPY_SRC,COPY_DST,BANK_PTR=range(122,125)
STEP=1; BLOCK=2; CLEAR64=3; PIXEL=4; PAINTCELL=5; BITS=6; SH_ONE=7; DYNDECODE=8; UNPACK=9; COPY4=10; CLEAR_CACHE=11; EXPORT16=12; INIT=13; INIT_ONE=14
OP_NAMES='ILLEGAL ADD SUB SLL SLT SLTU XOR SRL SRA OR AND LUI AUIPC JAL JALR BEQ BNE BLT BGE BLTU BGEU LB LH LW LBU LHU SB SH SW FENCE EBREAK'.split()
OPS={name:16+i for i,name in enumerate(OP_NAMES)}
F3_ALU={0:'ADD',1:'SLL',2:'SLT',3:'SLTU',4:'XOR',5:'SRL',6:'OR',7:'AND'}

def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def decode(w):
    op=w&127;rd=(w>>7)&31;f3=(w>>12)&7;r1=(w>>15)&31;r2=(w>>20)&31;f7=w>>25
    name='ILLEGAL';imm=0;isimm=0
    if op in (0x13,0x33):
        name=F3_ALU[f3]
        if op==0x13:
            isimm=1;imm=sx(w>>20,12)
            if f3 in (1,5):
                imm=r2
                if f7==32 and f3==5:name='SRA'
                elif f7!=0:name='ILLEGAL'
        else:
            if f3==0 and f7==32:name='SUB'
            elif f3==5 and f7==32:name='SRA'
            elif f7!=0:name='ILLEGAL'
    elif op==0x37:name='LUI';imm=w&0xfffff000
    elif op==0x17:name='AUIPC';imm=w&0xfffff000
    elif op==0x6f:name='JAL';imm=sx(((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(w&0xff000),21)
    elif op==0x67 and f3==0:name='JALR';imm=sx(w>>20,12)
    elif op==0x63:
        name={0:'BEQ',1:'BNE',4:'BLT',5:'BGE',6:'BLTU',7:'BGEU'}.get(f3,'ILLEGAL')
        imm=sx(((w>>31)<<12)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1)|(((w>>7)&1)<<11),13)
    elif op==3:name={0:'LB',1:'LH',2:'LW',4:'LBU',5:'LHU'}.get(f3,'ILLEGAL');imm=sx(w>>20,12)
    elif op==35:name={0:'SB',1:'SH',2:'SW'}.get(f3,'ILLEGAL');imm=sx(((w>>25)<<5)|rd,12)
    elif op==0x0f and f3==0:name='FENCE'
    elif w==0x00100073:name='EBREAK'
    # Record: dispatch function, rd, rs1, rs2, two immediate limbs, operand mode.
    return name,(OPS[name],rd,r1,r2,imm&65535,(imm>>16)&65535,isimm)
