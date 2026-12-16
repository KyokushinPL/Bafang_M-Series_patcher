import struct,sys
from capstone import *
from capstone.arm import *
d=open(sys.argv[1],'rb').read()
BASE=0x4FE0
code=d[0x100:]
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS); md.detail=True
out=open(sys.argv[2],'w')
addr=BASE+0x100
end=BASE+len(d)
def rd32(a):
    o=a-BASE
    return struct.unpack_from('<I',d,o)[0] if 0<=o<=len(d)-4 else None
while addr<end:
    o=addr-BASE
    got=False
    for i in md.disasm(d[o:o+4],addr,1):
        got=True
        cmt=''
        if i.id in (ARM_INS_LDR,) and len(i.operands)==2 and i.operands[1].type==ARM_OP_MEM and i.operands[1].mem.base==ARM_REG_PC:
            la=((i.address+4)&~3)+i.operands[1].mem.disp
            v=rd32(la)
            cmt='  ; [%08x]=%s'%(la, '%08x'%v if v is not None else '?')
        if i.mnemonic.startswith('adr') or i.mnemonic.startswith('addw') and 'pc' in i.op_str:
            pass
        out.write('%08x: %-12s %-8s %s%s\n'%(i.address,i.bytes.hex(),i.mnemonic,i.op_str,cmt))
        addr+=i.size
    if not got:
        out.write('%08x: %-12s .hword\n'%(addr,d[o:o+2].hex()))
        addr+=2
