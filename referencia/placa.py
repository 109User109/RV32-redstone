from red import Red,bits
from chips import add,cmp32,decode,imm,pack,unpack,register_file,region,rom,shifter,wordbank,RAM,VIDEO,KEYS

PROFILES={'inicio':(1024,256),'banco':(256,128),'juegos':(16384,8192)}

def banks(g,name,addr,wd,we,be):
    with g.chip(name,A=addr,D=wd,WE=[we],BE=be) as p:
        upper=addr[4:]
        slices=[]
        pixels=[]
        for k in range(1<<len(upper)):
            q,words=wordbank(g,f'banco{k:03}',16,addr[:4],wd,g.both(we,g.isval(upper,k)),be)
            slices.append(q)
            pixels+=sum(words,[])
        data=g.select(upper,slices)
        p['Q']=data
        return data,pixels

def build(image,profile='banco'):
    g=Red()
    romsize,ramsize=PROFILES[profile]
    reset,=g.input('RESET',1)
    keys=g.input('TECLAS',8)
    pc=g.reg('PC',32)
    ir=g.reg('IR',32)
    phase=g.reg('FASE',2)
    tmp=g.reg('RESULTADO_O_EA',32)
    nextpc=g.reg('PC_SIG',32)
    data=g.reg('DATO_STORE',32)
    cause=g.reg('CAUSA',4)
    fetch,exe,commit,halt=[g.isval(phase,i) for i in range(4)]
    op,f,legal=decode(g,ir)
    iv=imm(g,ir,op)
    with g.chip('direccion',PC=pc,EA=tmp,FETCH=[fetch],LOAD=[op['L']],STORE=[op['S']],F3=f) as p:
        addr=g.choose(fetch,tmp,pc)
        rsel=region(g,addr,0,romsize)
        dsel=region(g,addr,RAM,ramsize)
        vsel=region(g,addr,VIDEO,256)
        ksel=g.isval(addr,KEYS)
        bus=g.either(op['L'],op['S'])
        okread=g.any([rsel,dsel,vsel,g.both(ksel,f[2])])
        mapped=g.mux(op['S'],okread,g.either(dsel,vsel))
        mis=g.any([g.both(g.either(f[1],f[5]),addr[0]),g.both(f[2],g.any(addr[:2]))])
        badmap=g.both(bus,g.inv(mapped))
        badalign=g.both(bus,mis)
        p.update(ADDR=addr,ROM=[rsel],RAM=[dsel],VIDEO=[vsel],TECLAS=[ksel],ALIGN_ERR=[badalign],MAP_ERR=[badmap])
    commit_ok=g.all([commit,g.inv(badalign),g.inv(badmap),g.inv(reset)])
    write=g.both(commit_ok,op['S'])
    wd,be=pack(g,data,addr[:2],f)
    instr=rom(g,'rom',addr[2:romsize.bit_length()-1],image)
    ram,_=banks(g,'ram',addr[2:ramsize.bit_length()-1],wd,g.both(write,dsel),be)
    fb,pixels=banks(g,'video',addr[2:8],wd,g.both(write,vsel),be)
    with g.chip('mux_bus',R=instr,D=ram,V=fb,K=keys,RAM=[dsel],VIDEO=[vsel],KEYS=[ksel]) as p:
        read=g.choose(ksel,g.choose(vsel,g.choose(dsel,instr,ram),fb),keys+[0]*24)
        p['Y']=read
    loaded=unpack(g,read,addr[:2],f)
    wb=g.choose(op['L'],tmp,loaded)
    regwrite=g.both(commit_ok,g.any(op[k] for k in ('I','R','L','AU','U','J','JR')))
    a,b=register_file(g,ir[15:20],ir[20:25],ir[7:12],wb,regwrite)
    with g.chip('ejecucion',A=a,B=b,PC=pc,IR=ir,IMM=iv,F3=f,**{'OP_'+k:[v] for k,v in op.items()}) as p:
        rhs=g.choose(op['R'],iv,b)
        logic=g.either(op['I'],op['R'])
        sub=g.all([op['R'],f[0],ir[30]])
        sum_,_=add(g,'suma_alu',a,[g.xor(x,sub) for x in rhs],sub)
        cmp_rhs=g.choose(op['B'],rhs,b)
        eq,lt,ltu=cmp32(g,a,cmp_rhs)
        shift=shifter(g,a,rhs[:5],f[5],ir[30])
        y=sum_
        for cond,val in [(g.either(f[1],f[5]),shift),(f[2],[lt]+[0]*31),(f[3],[ltu]+[0]*31),
                  (f[4],[g.xor(x,z) for x,z in zip(a,rhs)]),(f[6],[g.either(x,z) for x,z in zip(a,rhs)]),
                  (f[7],[g.both(x,z) for x,z in zip(a,rhs)])]:
            y=g.choose(g.both(logic,cond),y,val)
        pc4,_=add(g,'pc_mas_4',pc,bits(4,32))
        rel,_=add(g,'pc_mas_inmediato',pc,iv)
        jump=g.either(op['J'],op['JR'])
        y=g.choose(jump,g.choose(op['AU'],g.choose(op['U'],y,iv),rel),pc4)
        cond=g.any([g.both(f[i],c) for i,c in [(0,eq),(1,g.inv(eq)),(4,lt),(5,g.inv(lt)),(6,ltu),(7,g.inv(ltu))]])
        npc=g.choose(g.either(op['J'],g.both(op['B'],cond)),pc4,rel)
        npc=g.choose(op['JR'],npc,[0]+sum_[1:])
        p.update(Y=y,NEXT=npc)
    with g.chip('control',RESET=[reset],FASE=phase,PC=pc,IR=ir,NEXT=npc,VALID=[legal],ROM=[rsel],
                ALIGN_ERR=[badalign],MAP_ERR=[badmap],COMMIT_OK=[commit_ok],PC_SIG=nextpc,
                Q_RES=tmp,Q_STORE=data,Q_CAUSA=cause,RESULT=y,B=b,ROM_DATA=instr) as p:
        faults=[g.both(fetch,g.inv(rsel)),g.both(exe,g.isval(ir,0x73)),g.both(exe,g.isval(ir,0x100073)),
              g.both(exe,g.inv(legal)),g.both(exe,g.any(npc[:2])),g.both(commit,badalign),g.both(commit,badmap)]
        fault=g.any(faults)
        reason=bits(0,4)
        for n,active in reversed(list(enumerate(faults,1))):
            reason=g.choose(active,reason,bits(n,4))
        nextphase=[g.either(fetch,halt),g.either(exe,halt)]
        g.write(phase,g.choose(reset,g.choose(fault,nextphase,[1,1]),[0,0]))
        g.write(cause,g.choose(reset,g.choose(fault,cause,reason),[0]*4))
        g.write(pc,g.choose(reset,g.choose(commit_ok,pc,nextpc),[0]*32))
        g.write(ir,instr,g.all([fetch,rsel,g.inv(reset)]))
        g.write(tmp,y,exe)
        g.write(nextpc,npc,exe)
        g.write(data,b,exe)
        p.update(D_FASE=[g.d[q] for q in phase],D_PC=[g.d[q] for q in pc])
    g.outputs.update(PC=pc,IR=ir,FASE=phase,CAUSA=cause,HALT=[halt],RETIRA=[commit_ok],PIXEL=pixels)
    return g
