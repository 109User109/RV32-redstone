ENTRY(_start)
MEMORY {
    ROM (rx) : ORIGIN = 0, LENGTH = 16K
    RAM (rw) : ORIGIN = 0x10000, LENGTH = 8K
}
SECTIONS {
    .text : { KEEP(*(.text.init)) *(.text*) *(.rodata*) *(.srodata*) . = ALIGN(4); } > ROM
    .data : { . = ALIGN(4); _data = .; *(.data*) *(.sdata*) . = ALIGN(4); _edata = .; } > RAM AT> ROM
    _ldata = LOADADDR(.data);
    .bss (NOLOAD) : { . = ALIGN(4); _bss = .; *(.bss*) *(.sbss*) *(COMMON) . = ALIGN(4); _ebss = .; } > RAM
    _stack = ORIGIN(RAM) + LENGTH(RAM);
    ASSERT(_ebss <= _stack - 512, "Se reservaron 512 bytes minimos para la pila")
}
