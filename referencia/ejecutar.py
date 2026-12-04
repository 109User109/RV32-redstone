"""Ejecuta un binario en la red y guarda la pantalla real de la simulación en PBM."""
import argparse
from pathlib import Path
from placa import build,PROFILES
p=argparse.ArgumentParser()
p.add_argument('binario',type=Path)
p.add_argument('--perfil',choices=PROFILES,default='banco')
p.add_argument('--ciclos',type=int,default=120)
p.add_argument('--teclas',type=lambda s:int(s,0),default=1)
p.add_argument('--pantalla',type=Path,default=Path('pantalla.pbm'))
a=p.parse_args()
g=build(a.binario.read_bytes(),a.perfil)
s,_=g.step({},RESET=1)
count=0
for _ in range(a.ciclos):
    s,out=g.step(s,TECLAS=a.teclas)
    count+=out['RETIRA']
    if out['HALT']: break
v=g.evaluate(s,TECLAS=a.teclas)
rows=[' '.join(str(v[q]) for q in g.outputs['PIXEL'][k:k+64]) for k in range(0,2048,64)]
a.pantalla.write_text('P1\n64 32\n'+'\n'.join(rows)+'\n')
from red import number
print(f"Retiradas={count} PC={number(v,g.outputs['PC']):#x} CAUSA={number(v,g.outputs['CAUSA'])}")
