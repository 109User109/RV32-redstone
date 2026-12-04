"""Genera la ROM sin ensamblador externo. Demo: mueve un píxel según la llave 0."""
from pathlib import Path

def u(rd,hi): return hi<<12|rd<<7|0x37
def imm(rd,a,n,f=0): return (n&4095)<<20|a<<15|f<<12|rd<<7|0x13
def reg(rd,a,b,f=0): return b<<20|a<<15|f<<12|rd<<7|0x33
def load(rd,a,n=0,f=2): return (n&4095)<<20|a<<15|f<<12|rd<<7|3
def store(b,a,n=0,f=2): return ((n&4095)>>5)<<25|b<<20|a<<15|f<<12|(n&31)<<7|0x23
def j(rd,off):
    return ((off>>20)&1)<<31|((off>>1)&1023)<<21|((off>>11)&1)<<20|((off>>12)&255)<<12|rd<<7|0x6f
def binary(words): return b''.join(x.to_bytes(4,'little') for x in words)
# x1 = vídeo; x2 = teclas; x3 = índice del píxel; x4 = máscara; x5 = tecla.
demo=binary([u(1,0x20),u(2,0x30),imm(3,0,0),imm(6,0,1),
             reg(4,6,3,1),store(4,1),load(5,2),imm(5,5,1,7),
             reg(3,3,5),imm(3,3,31,7),j(0,-24)])
if __name__=='__main__':
    Path(__file__).with_name('cursor.bin').write_bytes(demo)
