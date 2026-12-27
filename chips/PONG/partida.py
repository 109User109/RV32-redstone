"""Pruebas adicionales de la ROM con Unicorn, independientes de MCHPRS."""

from pathlib import Path
from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, UC_HOOK_CODE
from unicorn.riscv_const import UC_RISCV_REG_PC

ROM = Path(__file__).with_name("pong.bin").read_bytes()
PASO, ESPERA = 0x214, 0x384
cpu = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
for base in (0, 0x20000, 0x30000):
    cpu.mem_map(base, 4096)
cpu.mem_write(0, ROM)
cpu.reg_write(UC_RISCV_REG_PC, 0)
n = 0


def al_ejecutar(engine, address, size, data):
    global n
    if n and address in (PASO, ESPERA):
        engine.emu_stop()
    else:
        n += 1


cpu.hook_add(UC_HOOK_CODE, al_ejecutar)


def paso(mando):
    global n
    n = 0
    cpu.mem_write(0x30000, mando.to_bytes(4, "little"))
    cpu.emu_start(cpu.reg_read(UC_RISCV_REG_PC), 1024, count=700)
    pc = cpu.reg_read(UC_RISCV_REG_PC)
    assert pc in (PASO, ESPERA)
    v = cpu.mem_read(0x20000, 256)
    for lado in (0, 7):
        ys = [i for i in range(7, 31) if v[8 * i + lado]]
        assert len(ys) == 8 and ys[-1] - ys[0] == 7
    pelota = sum(v[8 * y + x].bit_count() for x in range(1, 7) for y in range(7, 31))
    assert pelota in (12, 16)
    return v, pelota, pc


def prueba():
    # Dos ciclos de demo. El primer tanto se consigue con una devolución de punta.
    inicio, _, _ = paso(0)
    for ciclo in range(2):
        for i in range(1, 91):
            v, bola, pc = paso(0)
            assert pc == PASO
            if i == 61:
                assert bola == 16
            if i == 72:
                assert list(v[7:40:8]) == [62, 32, 62, 2, 62]
        assert v == inicio
    # El jugador izquierdo no mueve su paleta. La CPU gana 5 a 0.
    paso(16)
    for i in range(30):
        v, bola, pc = paso(16)
    assert pc == ESPERA and v[47] == 255 and v[40] == 0
    assert list(v[7:40:8]) == [62, 2, 62, 32, 62]
    # Dos jugadores. J1 baja dos veces y devuelve, J2 no alcanza la pelota.
    paso(48)
    for i in range(17):
        v, bola, pc = paso(50 if i == 0 else 48)
    assert list(v[:40:8]) == [8, 12, 8, 8, 28]
    assert paso(112)[0] == inicio
    # A: devolver el primer saque y cambiar el ángulo al segundo contacto.
    # El rival debe poder fallar. Las dos posiciones de decisión son 32 y 40.
    mando = 96
    paso(mando)
    for i in range(1, 40):
        if i in (1, 3):
            mando ^= 2
        if i == 21:
            mando ^= 1
        v, _, pc = paso(mando)
    assert list(v[:40:8]) == [8, 12, 8, 8, 28]
    assert list(v[7:40:8]) == [62, 34, 34, 34, 62]
    print(
        "Dos demos, tiro doble, victoria de CPU, gol de J1 en ambos modos y reinicio OK"
    )


if __name__ == "__main__":
    prueba()
