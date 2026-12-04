import sys
from pathlib import Path
from random import Random
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'referencia'),str(ROOT/'software')]
from red import number
from placa import build
from demo import binary,demo,imm,reg,load,store,j,u
from chips import RAM,VIDEO,KEYS

mask=0xffffffff
def signed(n): return n if n<1<<31 else n-(1<<32)
def setbus(st,ids,n):
    for i,k in enumerate(ids): st[k]=(n>>i)&1
def read(st,ids): return sum(st.get(k,0)<<i for i,k in enumerate(ids))
def branch(f,off):
    return ((off>>12)&1)<<31|((off>>5)&63)<<25|2<<20|1<<15|f<<12|((off>>1)&15)<<8|((off>>11)&1)<<7|0x63

def checks():
    cpu=build(demo)
    groups=cpu.groups
    regs=lambda n:groups['placa/registros/x'+str(n)]
    tests=0
    def execute(instr,a=0,b=0,result=None,target=4,fault=0,mem=0,after=None,keys=0):
        nonlocal tests
        tests+=1
        st={}
        word=groups['placa/ram/banco000/w0']
        for bus,val in [(groups['placa/IR'],instr),(groups['placa/FASE'],1),(regs(1),a),(regs(2),b),(word,mem)]:
            setbus(st,bus,val)
        for _ in range(2): st,_=cpu.step(st,TECLAS=keys)
        assert read(st,groups['placa/CAUSA'])==fault,(hex(instr),'fault',fault)
        assert read(st,groups['placa/FASE'])==(3 if fault else 0)
        assert read(st,groups['placa/PC'])==(0 if fault else target)
        if result is not None: assert read(st,regs(3))==result&mask,(hex(instr),a,b,read(st,regs(3)),result&mask)
        if after is not None: assert read(st,word)==after
    random=Random(17)
    for a,b in [(0,0),(0x80000000,31),(0xffffffff,1),(0x7fffffff,0xffffffff),
                *[(random.getrandbits(32),random.getrandbits(32)) for _ in range(4)]]:
        funcs=[a+b,a<<(b&31),int(signed(a)<signed(b)),int(a<b),a^b,a>>(b&31),a|b,a&b]
        for f,res in enumerate(funcs): execute(reg(3,1,2,f),a,b,res)
        execute(reg(3,1,2)|1<<30,a,b,a-b)
        execute(reg(3,1,2,5)|1<<30,a,b,signed(a)>>(b&31))
        sh=b&31
        for f,res in [(0,a-7),(2,int(signed(a)<-7)),(3,int(a<(mask-6))),(4,a^-7),(6,a|-7),(7,a&-7)]:
            execute(imm(3,1,-7,f),a,result=res)
        for f,amount,res in [(1,sh,a<<sh),(5,sh,a>>sh),(5,sh+1024,signed(a)>>sh)]:
            execute(imm(3,1,amount,f),a,result=res)
        for f,t in [(0,a==b),(1,a!=b),(4,signed(a)<signed(b)),(5,signed(a)>=signed(b)),(6,a<b),(7,a>=b)]:
            execute(branch(f,12),a,b,target=12 if t else 4)
    execute(u(3,0xffff0),result=0xffff0000)
    execute(u(3,0xabcde)^0x20,result=0xabcde000)
    execute(j(3,12),result=4,target=12)
    execute(1<<15|3<<7|0x67,13,result=4,target=12)
    execute(0x0ff0000f)
    execute(0x73,fault=2)
    execute(0x100073,fault=3)
    for bad in [0,0xffffffff,reg(3,1,2)|(1<<25),imm(3,1,40,1),0x0000100f]: execute(bad,fault=4)
    execute(branch(0,2),1,1,fault=5)
    execute(branch(0,2),1,2)
    execute(j(3,2),fault=5,result=0)
    v=0x80fefe81
    for f,n,val in [(0,0,-127),(0,3,-128),(1,0,-383),(4,3,128),(5,2,0x80fe),(2,0,v)]:
        execute(load(3,1,n,f),RAM,result=val,mem=v)
    execute(load(3,1),0,result=int.from_bytes(demo[:4],'little'))
    execute(load(3,1),KEYS,result=165,keys=165)
    execute(load(3,1),RAM+1,fault=6)
    execute(load(0,1),0xffffffff,fault=6)
    execute(load(0,1),RAM+128,fault=7)
    execute(store(2,1),0,0x1234,fault=7,after=0)
    execute(store(2,1,0,1),RAM+1,0x1234,fault=6,after=0)
    execute(store(2,1,3,0),RAM,0x55,mem=v,after=0x55fefe81)
    execute(store(2,1,2,1),RAM,0x1234,mem=v,after=0x1234fe81)
    execute(store(2,1),RAM,0x12345678,mem=v,after=0x12345678)
    st={}
    trace=[]
    pixel=groups['placa/video/banco000/w0']
    for tick in range(130):
        st,o=cpu.step(st,RESET=tick==0,TECLAS=1)
        assert not o['CAUSA']
        if o['RETIRA'] and o['PC']==20: trace.append(read(st,pixel))
    assert trace[:5]==[1,2,4,8,16],trace
    # Reset durante la escritura: ni registro destino ni RAM deben cambiar.
    for bus,val in [(groups['placa/FASE'],2),(groups['placa/IR'],store(2,1)),
                (groups['placa/RESULTADO_O_EA'],RAM),(groups['placa/DATO_STORE'],77)]:
        setbus(st,bus,val)
    st,_=cpu.step(st,RESET=1)
    assert read(st,groups['placa/PC'])==read(st,groups['placa/ram/banco000/w0'])==0
    setbus(st,groups['placa/PC'],256)
    st,_=cpu.step(st)
    assert read(st,groups['placa/CAUSA'])==1
    print(f'{tests} vectores de instrucción; arranque, píxeles {trace[:5]}, reset y límite de ROM correctos.')
if __name__=='__main__': checks()
