# NEXO para RV32I. El tablero fijo vive en RAM, la pieza sólo en registros.
.option norvc
.option norelax
.section .text
.globl _start, paso, nueva, fin, formas

.macro fila y, bits
    li t0, \bits
    sw t0, (8*\y+4)(s0)
.endm

# Cada celda mide 3 x 2 píxeles, con una muesca entre bloques.
.macro pintar val, offset
    and t5, \val, s3
    sw t5, \offset(s5)
    sw \val, (\offset+8)(s5)
.endm

_start:
    li s0, 0x20000
    li s1, 0x10000
    li s2, 0x80000001
    li s3, 0xb6db6db7
    li gp, 0x30000
    li tp, -1
    sw tp, 0(s0)
    sw tp, 248(s0)
    sw tp, 60(s1)
    sw tp, 64(s1)
    fila 2, 0xe227c88
    fila 3, 0x11220498
    fila 4, 0x11140498
    fila 5, 0x11083ca8
    fila 6, 0x111404c8
    fila 7, 0x112204c8
    fila 8, 0xe227c88
    # Marco de la próxima pieza y contador de líneas.
    fila 12, 0x001ff800
    sw t0, 164(s0)
    li t0, 0x00100800
    .set i, 13
    .rept 7
        sw t0, (8*i+4)(s0)
        .set i, i+1
    .endr
    fila 25, 0x0ffffff0
    sw t0, 236(s0)
    fila 26, 0x08000010
    sw t0, 228(s0)
demo:
    li a7, 1
inicio:
    lw s10, 0(gp)
    li a6, 0
    li s11, 0x571a0000
    li a5, 13
    mv s4, s1
    addi s5, s0, 8
    addi t1, s1, 52
limpiar:
    sw s2, 0(s4)
    sw s2, 0(s5)
    sw s2, 8(s5)
    addi s4, s4, 4
    addi s5, s5, 16
    bne s4, t1, limpiar
    # Dos filas de arranque. La primera pieza encaja en el hueco.
    li t0, 0xfff81fff
    sw t0, 0(s4)
    pintar t0, 0
    li t0, 0xffff1fff
    sw t0, 4(s4)
    pintar t0, 16
puntos:
    slli t0, a6, 6
    li t1, 0x08000010
    or t0, t0, t1
    sw t0, 220(s0)
nueva:
    mv s4, s1
    addi s5, s0, 8
    srli s9, s11, 12
    andi s9, s9, 24
    li s8, 13
    beqz a7, manual
    mv s8, a5
    addi a5, a5, 12
    li t0, 25
    ble a5, t0, manual
    addi a5, a5, -30
manual:
    # xorshift32
    slli t0, s11, 13
    xor s11, s11, t0
    srli t0, s11, 17
    xor s11, s11, t0
    slli t0, s11, 5
    xor s11, s11, t0
    srli t0, s11, 12
    andi t0, t0, 24
    lbu t1, %lo(formas)(t0)
    lbu t2, %lo(formas+1)(t0)
    slli t1, t1, 13
    slli t2, t2, 13
    li t3, 0x00100800
    or t1, t1, t3
    or t2, t2, t3
    sw t1, 124(s0)
    sw t1, 132(s0)
    sw t2, 140(s0)
    sw t2, 148(s0)
    mv a0, s9
    mv a1, s8
    jal probar
    bnez a2, fin
    j mostrar

# Probar orientación a0 y columna a1. Las paredes ocupan los bits 0 y 31.
probar:
    li a2, 1
    li t0, 28
    bgtu a1, t0, retorno
    lbu t1, %lo(formas)(a0)
    lbu t2, %lo(formas+1)(a0)
    sll t1, t1, a1
    sll t2, t2, a1
    lw t3, 0(s4)
    lw t4, 4(s4)
    and t3, t3, t1
    and t4, t4, t2
    or a2, t3, t4
    bnez a2, retorno
    mv s6, t1
    mv s7, t2
    mv s9, a0
    mv s8, a1
retorno:
    ret

mostrar:
    lw t0, 0(s4)
    lw t1, 4(s4)
    or t0, t0, s6
    or t1, t1, s7
    pintar t0, 0
    pintar t1, 16
paso:
    lw t0, 0(gp)
    xor a3, t0, s10
    mv s10, t0
    beqz a3, bajar
    andi t0, a3, 32
    bnez t0, demo
    li a7, 0
    andi t0, a3, 16
    bnez t0, inicio
    andi t0, a3, 7
    beqz t0, bajar
    mv a0, s9
    mv a1, s8
    andi t0, a3, 4
    beqz t0, mover
    addi a0, a0, 2
    andi a0, a0, 7
    andi t0, s9, -8
    or a0, a0, t0
mover:
    andi t0, a3, 1
    beqz t0, derecha
    addi a1, a1, -3
derecha:
    andi t0, a3, 2
    beqz t0, intento
    addi a1, a1, 3
intento:
    jal probar
bajar:
    lw t0, 4(s4)
    lw t1, 8(s4)
    and t0, t0, s6
    and t1, t1, s7
    or t0, t0, t1
    bnez t0, fijar
    lw t0, 0(s4)
    pintar t0, 0
    addi s4, s4, 4
    addi s5, s5, 16
    andi t0, a3, 8
    beqz t0, mostrar
    lw t0, 0(s4)
    pintar t0, 0
    j bajar
fijar:
    lw t0, 0(s4)
    lw t1, 4(s4)
    or t0, t0, s6
    or t1, t1, s7
    sw t0, 0(s4)
    sw t1, 4(s4)
    pintar t0, 0
    pintar t1, 16
    addi t6, s4, 4
    addi a4, s5, 16
    beq t0, tp, borrar
otra:
    bne t1, tp, puntos
    li t1, 0
    mv s4, t6
    mv s5, a4
borrar:
    # La fila inferior no cambia al compactar la superior.
    li t0, 0x000fffff
    beq a6, t0, copiar
    slli a6, a6, 1
    ori a6, a6, 1
copiar:
    beq s4, s1, vaciar
    lw t0, -4(s4)
    sw t0, 0(s4)
    pintar t0, 0
    addi s4, s4, -4
    addi s5, s5, -16
    j copiar
vaciar:
    sw s2, 0(s4)
    pintar s2, 0
    j otra
fin:
    bnez a7, inicio
    fila 15, 0x00142800
    sw t0, 148(s0)
    fila 16, 0x00118800
    sw t0, 140(s0)
esperar:
    lw t0, 0(gp)
    xor t0, t0, s10
    andi t0, t0, 48
    beqz t0, esperar
    andi a7, t0, 32
    j inicio

.balign 4
formas:
    .byte 63,7, 63,56, 56,63, 7,63
    .byte 7,56, 56,7, 7,56, 56,7
    .byte 7,7, 0,63, 7,7, 0,63
    .byte 0,7, 0,7, 0,7, 0,7
