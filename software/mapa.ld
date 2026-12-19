ENTRY(_start)
MEMORY {
    ROM (rx) : ORIGIN = 0, LENGTH = DEFINED(__inicio) ? 1K : 16K
    /* __inicio selecciona un banco de ROM y RAM. El perfil juegos usa 32 bancos. Para el ensayo de dos bancos, --defsym=__ram_bytes=512. */
    RAM (rw) : ORIGIN = 0x10000, LENGTH = DEFINED(__inicio) ? 256 : (DEFINED(__ram_bytes) ? __ram_bytes : 8K)
}
SECTIONS {
    .text : { KEEP(*(.text.init)) *(.text*) *(.rodata*) *(.srodata*) . = ALIGN(4); } > ROM
    .data : { . = ALIGN(4); _data = .; *(.data*) *(.sdata*) . = ALIGN(4); _edata = .; } > RAM AT> ROM
    _ldata = LOADADDR(.data);
    .bss (NOLOAD) : { . = ALIGN(4); _bss = .; *(.bss*) *(.sbss*) *(COMMON) . = ALIGN(4); _ebss = .; } > RAM
    ASSERT(LENGTH(RAM) >= (DEFINED(__inicio) ? 256 : 512) && LENGTH(RAM) <= 8192 && (LENGTH(RAM) & (LENGTH(RAM) - 1)) == 0, "Capacidad de RAM no admitida por el montaje")
    _stack = ORIGIN(RAM) + LENGTH(RAM);
    _reserva_pila = DEFINED(__inicio) ? 128 : 512;
    ASSERT(_ebss <= _stack - _reserva_pila, "No hay espacio para la pila")
}
