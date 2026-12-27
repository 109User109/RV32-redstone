"""Comprobar las ROM de las demos y cada escritura visible en el emulador RV32I."""

from pathlib import Path
import runpy
import subprocess
import sys

from unicorn import (
    Uc,
    UC_ARCH_RISCV,
    UC_MODE_RISCV32,
    UC_HOOK_CODE,
    UC_HOOK_MEM_READ,
    UC_HOOK_MEM_WRITE,
    UC_MEM_READ,
)
from unicorn.riscv_const import UC_RISCV_REG_SP

HERE = Path(__file__).resolve().parent


def comprobar(demo, programa, cantidad, carpeta):
    binario = carpeta / demo / programa
    rom = binario.with_suffix(".bin").read_bytes()
    assert 0 < len(rom) <= 1024
    simbolos = subprocess.check_output(
        ["llvm-nm", binario.with_suffix(".elf")], text=True
    )
    fin = next(
        int(line.split()[0], 16)
        for line in simbolos.splitlines()
        if line.endswith(" listo")
    )
    cpu = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
    for base in (0, 0x10000, 0x20000):
        cpu.mem_map(base, 4096)
    cpu.mem_write(0, rom)
    frames, tiempos = [], []
    pasos = 0

    def memoria(cpu, access, addr, size, value, _):
        assert addr % size == 0
        assert (
            0x10000 <= addr <= 0x10100 - size
            or 0x20000 <= addr <= 0x20100 - size
            or (0 <= addr <= 1024 - size and access == UC_MEM_READ)
        ), hex(addr)

    def instruccion(cpu, addr, size, _):
        nonlocal pasos
        assert size == 4 and addr % 4 == 0 and 0 <= addr <= len(rom) - 4
        if addr >= 8:
            assert 0x10000 <= cpu.reg_read(UC_RISCV_REG_SP) <= 0x10100
        if addr == fin:
            frames.append(bytes(cpu.mem_read(0x20000, 256)))
            tiempos.append(pasos)
            pasos = 0
            if len(frames) == cantidad:
                cpu.emu_stop()
        pasos += 1

    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memoria)
    cpu.hook_add(UC_HOOK_CODE, instruccion)
    cpu.emu_start(0, 1024, count=1500000)
    assert len(frames) == cantidad
    fuente = HERE / demo
    runpy.run_path(
        str(fuente / "comprobar.py"), init_globals={"frames": frames, "fuente": fuente}
    )
    identidad = (
        "idéntica" if rom == (fuente / (programa + ".bin")).read_bytes() else "distinta"
    )
    print(
        f"{demo} · {cantidad} cuadros OK · ROM {identidad} a la publicada · "
        f"{sum(tiempos[1:]) / (cantidad - 1):.1f} instrucciones por cuadro"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit(
            "Ejecutá Python sin la opción -O para activar las comprobaciones."
        )
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "build"
    comprobar("cubo", "cubo", 91, salida)
    comprobar("dvd", "dvd", 120, salida)
    comprobar("dino", "carrera", 240, salida)
    comprobar("triceratops", "carrera", 240, salida)
