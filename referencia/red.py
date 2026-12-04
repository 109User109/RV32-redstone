"""Red lógica elaborable. Un entero identifica un cable de un bit. Buses LSB primero."""
from collections import Counter
from contextlib import contextmanager
from itertools import zip_longest


class Red:
    def __init__(self):
        self.path = "placa"
        self.gates = [["0"], ["1"]]
        self.owners = [self.path, self.path]
        self.inputs = {}
        self.outputs = {}
        self.ports = {}
        self.d = {}
        self.groups = {}
        self.cache = {}

    @contextmanager
    def chip(self, name, **ports):
        parent = self.path
        self.path += "/" + name
        if self.path in self.ports:
            raise ValueError(self.path)
        self.ports[self.path] = ports
        try:
            yield ports
        finally:
            self.path = parent

    def node(self, kind, *args):
        i = len(self.gates)
        self.gates.append([kind, *args])
        self.owners.append(self.path)
        return i

    def input(self, name, width):
        out = [self.node("IN", name, i) for i in range(width)]
        self.inputs[name] = out
        return out

    def nor(self, a, b):
        if a == 1 or b == 1: return 0
        if a == b == 0: return 1
        if a == 0: a = b
        if b == 0: b = a
        if a==b and self.gates[a][0]=='NOR' and self.gates[a][1]==self.gates[a][2]:
            return self.gates[a][1]
        key = self.path, min(a,b), max(a,b)
        if key not in self.cache:
            self.cache[key] = self.node("NOR", a, b)
        return self.cache[key]

    def inv(self, a): return self.nor(a,a)
    def either(self, a,b): return self.inv(self.nor(a,b))
    def both(self, a,b): return self.nor(self.inv(a),self.inv(b))

    def xor(self,a,b):
        if a == b: return 0
        if a==0: return b
        if b==0: return a
        if a==1: return self.inv(b)
        if b==1: return self.inv(a)
        t = self.nor(a,b)
        return self.inv(self.nor(self.nor(a,t), self.nor(b,t)))

    def mux(self, s,a,b):
        if a == b: return a
        if s in (0,1): return (a,b)[s]
        return self.either(self.both(self.inv(s),a), self.both(s,b))

    def choose(self,s,a,b):
        if len(a) != len(b): raise ValueError("buses incompatibles")
        return [self.mux(s,p,q) for p,q in zip(a,b)]

    def reduce(self,op, xs, empty):
        xs = list(xs)
        if not xs: return empty
        while len(xs)>1:
            xs = [op(a,b) if b is not None else a
                  for a,b in zip_longest(xs[::2],xs[1::2])]
        return xs[0]

    def any(self,xs): return self.reduce(self.either,xs,0)
    def all(self,xs): return self.reduce(self.both,xs,1)
    def eq(self,a,b): return self.inv(self.any(self.xor(x,y) for x,y in zip(a,b,strict=True)))
    def isval(self,a,k): return self.eq(a,bits(k,len(a)))

    def select(self, sel, words):
        for s in sel:
            words = [self.choose(s,a,b) for a,b in zip(words[::2],words[1::2],strict=True)]
        assert len(words)==1
        return words[0]

    def reg(self,name,n):
        key = self.path+"/"+name
        if key in self.groups: raise ValueError(key)
        q = [self.node("FF") for _ in range(n)]
        self.groups[key] = q
        return q

    def write(self,q,d,en=1):
        for old,new in zip(q,d,strict=True):
            if old in self.d: raise ValueError("dos conductores D")
            self.d[old] = self.mux(en,old,new)

    def evaluate(self, state, **inputs):
        v = bytearray(len(self.gates))
        v[1] = 1
        for key, ids in self.inputs.items():
            for n, i in enumerate(ids): v[i] = (inputs.get(key,0)>>n)&1
        for i,val in state.items(): v[i]=val
        for i,g in enumerate(self.gates):
            if g[0]=="NOR": v[i]=1-(v[g[1]] | v[g[2]])
        return v

    def step(self,state,**inputs):
        v=self.evaluate(state,**inputs)
        return {q:v[d] for q,d in self.d.items()}, {k:number(v,b) for k,b in self.outputs.items()}

    def export(self):
        assert len(self.d)==sum(g[0]=="FF" for g in self.gates)
        return dict(formato=1, puertas=self.gates, propietario=self.owners, D=self.d,
                    entradas=self.inputs, salidas=self.outputs, chips=self.ports, registros=self.groups)

def bits(k,n): return [(k>>i)&1 for i in range(n)]
def number(v,b): return sum(v[i]<<j for j,i in enumerate(b))
def sign(b,n=32): return b+[b[-1]]*(n-len(b))
