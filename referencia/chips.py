from red import bits, sign

RAM, VIDEO, KEYS = 0x10000, 0x20000, 0x30000

def add(g,name,a,b,ci=0):
    """Carry selectivo por grupos de 4. Árbol equilibrado entre grupos."""
    with g.chip(name,A=a,B=b,Cin=[ci]) as p:
        prop=[g.xor(x,y) for x,y in zip(a,b,strict=True)]
        gen=[g.both(x,y) for x,y in zip(a,b)]
        def merge(low,high):
            lp,lg=low
            hp,hg=high
            return g.both(hp,lp),g.either(hg,g.both(hp,lg))
        groups=[g.reduce(merge,zip(prop[i:i+4],gen[i:i+4]),(1,0)) for i in range(0,len(a),4)]
        result=[]
        for j in range(len(groups)):
            pp,gg=g.reduce(merge,groups[:j],(1,0))
            c=g.either(gg,g.both(pp,ci))
            for k in range(4*j,min(4*j+4,len(a))):
                result.append(g.xor(prop[k],c))
                c=g.either(gen[k],g.both(prop[k],c))
        p.update(Y=result,Cout=[c])
        return result,c

def cmp32(g,a,b):
    with g.chip('comparador',A=a,B=b) as p:
        def merge(lo,hi):
            return g.both(lo[0],hi[0]),g.either(hi[1],g.both(hi[0],lo[1]))
        equal,lt=g.reduce(merge,[(g.inv(g.xor(x,y)),g.both(g.inv(x),y)) for x,y in zip(a,b)],(1,0))
        signed=g.mux(g.xor(a[-1],b[-1]),lt,a[-1])
        p.update(EQ=[equal],LT=[signed],LTU=[lt])
        return equal,signed,lt

def shifter(g,a,amt,right,arith):
    with g.chip('barrel',A=a,SH=amt,RIGHT=[right],ARITH=[arith]) as p:
        v=g.choose(right,list(reversed(a)),a)
        fill=g.both(a[-1],g.both(arith,right))
        for i,s in enumerate(amt):
            n=1<<i
            v=g.choose(s,v,v[n:]+[fill]*n)
        out=g.choose(right,list(reversed(v)),v)
        p['Y']=out
        return out

def decode(g,ir):
    with g.chip('decoder',IR=ir) as p:
        op={k:g.isval(ir[:7],v) for k,v in dict(R=0x33,I=0x13,L=3,S=0x23,B=0x63,
                J=0x6f,JR=0x67,U=0x37,AU=0x17,F=15).items()}
        f=[g.isval(ir[12:15],i) for i in range(8)]
        f0=g.isval(ir[25:],0)
        f20=g.isval(ir[25:],32)
        shifts=g.either(f[1],f[5])
        ext=g.either(f0,g.both(f20,g.either(f[0],f[5])))
        ok=g.any([op['J'],op['U'],op['AU'],g.both(op['JR'],f[0]),g.both(op['F'],f[0]),
                g.both(op['R'],ext),g.both(op['I'],g.any([g.inv(shifts),f0,g.both(f20,f[5])])),
                g.both(op['B'],g.inv(g.either(f[2],f[3]))),
                g.both(op['S'],g.any(f[:3])),g.both(op['L'],g.any([*f[:3],f[4],f[5]]))])
        p.update({k:[v] for k,v in op.items()},F3=f,VALID=[ok])
        return op,f,ok

def imm(g,ir,op):
    with g.chip('inmediatos',IR=ir,S=[op['S']],B=[op['B']],J=[op['J']],U=[op['U']],AU=[op['AU']]) as p:
        val=sign(ir[20:])
        for s,b in [(op['S'],ir[7:12]+ir[25:]),(op['B'],[0]+ir[8:12]+ir[25:31]+[ir[7],ir[31]]),
                    (op['J'],[0]+ir[21:31]+[ir[20]]+ir[12:20]+[ir[31]])]:
            val=g.choose(s,val,sign(b))
        val=g.choose(g.either(op['U'],op['AU']),val,[0]*12+ir[12:])
        p['Y']=val
        return val

def wordbank(g,name,n,addr,wd,we,lanes,regfile=False,second=None):
    """Lectura combinacional y escritura al flanco. n potencia de dos."""
    assert n>=2 and n&(n-1)==0
    with g.chip(name,A=addr,D=wd,WE=[we],BE=lanes,**({'B':second} if second is not None else {})) as p:
        words=[]
        for i in range(n):
            if regfile and i==0:
                words.append([0]*32)
                continue
            word=g.reg(f'w{i}',32)
            words.append(word)
            selected=g.both(we,g.isval(addr,i))
            for j,enable in enumerate(lanes):
                sl=slice(8*j,8*j+8)
                g.write(word[sl],wd[sl],g.both(selected,enable))
        q=g.select(addr,words)
        p['Q']=q
        if second is not None:
            p['QB']=g.select(second,words)
        return q,words

def register_file(g,a,b,d,wd,we):
    with g.chip('registros',RS1=a,RS2=b,RD=d,D=wd,WE=[we]) as p:
        words=[[0]*32]
        for i in range(1,32):
            w=g.reg(f'x{i}',32)
            g.write(w,wd,g.both(we,g.isval(d,i)))
            words.append(w)
        p['A']=g.select(a,words)
        p['B']=g.select(b,words)
        return p['A'],p['B']

def rom(g,name,addr,image):
    with g.chip(name,A=addr) as p:
        count=1<<len(addr)
        if len(image)>4*count: raise ValueError("imagen mayor que la ROM")
        data=image.ljust(4*count,b'\0')
        words=[bits(int.from_bytes(data[i:i+4],'little'),32) for i in range(0,len(data),4)]
        p['Q']=g.select(addr,words)
        return p['Q']

def unpack(g,word,offset,f):
    with g.chip('lectura_carriles',DATA=word,OFF=offset,F3=f) as p:
        half=g.choose(offset[1],word[:16],word[16:])
        byte=g.choose(offset[0],half[:8],half[8:])
        out=word
        for active,val in [(f[0],sign(byte)),(f[1],sign(half)),(f[4],byte+[0]*24),(f[5],half+[0]*16)]:
            out=g.choose(active,out,val)
        p['Y']=out
        return out

def pack(g,v,offset,f):
    with g.chip('escritura_carriles',DATA=v,OFF=offset,F3=f) as p:
        wd=g.choose(f[0],g.choose(f[1],v,v[:16]*2),v[:8]*4)
        be=[g.any([f[2],g.both(f[0],g.isval(offset,i)),
                  g.both(f[1],g.isval(offset[1:],i//2))]) for i in range(4)]
        p.update(D=wd,BE=be)
        return wd,be

def region(g,addr,base,size):
    assert size&(size-1)==0 and base%size==0
    shift=size.bit_length()-1
    return g.isval(addr[shift:],base>>shift)
