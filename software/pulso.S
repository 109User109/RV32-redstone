# Pulso, RV32I. Tablero de 10x10. Cada celda ocupa 3x3 píxeles completos.
.option norvc
.option norelax
.section .text
.globl _start, paso, nueva, fin, formas, esperar, pulso
.macro pintar val, off
    sw \val, \off(s5)
    sw \val, (\off+8)(s5)
    sw \val, (\off+16)(s5)
.endm

_start:
    li s0, 0x20000
    li s1, 0x1000c
    li s2, 0x80000001
    li gp, 0x30000
    li tp, -1
    sw tp, 0(s0)
    sw tp, 248(s0)
    # Tres filas vacías encima y un tope debajo del tablero.
    sw s2, -12(s1)
    sw s2, -8(s1)
    sw s2, -4(s1)
    sw tp, 40(s1)
    li t0, 0
letras:
    lw t1, %lo(titulo)(t0)
    slli t2, t0, 1
    add t2, t2, s0
    sw t1, 20(t2)
    addi t0, t0, 4
    li t2, 28
    blt t0, t2, letras
    # Ventana de anticipación, separadores y barra de pulsos.
    li t0, 0x007ffc00
    sw t0, 92(s0)
    sw t0, 188(s0)
    li sp, 0x00400400
    sw sp, 100(s0)
    sw sp, 180(s0)
    li t0, 0x1ffffff8
    sw t0, 212(s0)
    sw t0, 244(s0)
    li a2, 0x10000008
    sw a2, 220(s0)
    sw a2, 236(s0)

demo:
    li a7, 1
inicio:
    lw s10, 0(gp)
    li a6, 0
    li s11, 0x571a0300
    mv s4, s1
    addi s5, s0, 8
    addi t1, s1, 28
limpiar:
    sw s2, 0(s4)
    pintar s2, 0
    addi s4, s4, 4
    addi s5, s5, 24
    bne s4, t1, limpiar
    li t0, 0xfe00007f
    sw t0, 0(s4)
    pintar t0, 0
    li t0, 0xfff803ff
    sw t0, 4(s4)
    pintar t0, 24
    li t0, 0xffff1fff
    sw t0, 8(s4)
    pintar t0, 48
puntos:
    slli t0, a6, 6
    lw t1, 220(s0)
    or t0, t0, t1
    sw t0, 228(s0)
nueva:
    mv s4, s1
    addi s5, s0, 8
    andi a0, s11, 28
    li a1, 10
    beqz a7, manual
    srli t0, s11, 8
    andi t0, t0, 7
    slli a1, t0, 1
    add a1, a1, t0
    addi a1, a1, 1
manual:
    slli t0, s11, 13
    xor s11, s11, t0
    srli t0, s11, 17
    xor s11, s11, t0
    slli t0, s11, 5
    xor s11, s11, t0
    andi t0, s11, 28
    lw t0, %lo(formas)(t0)
    addi t1, s0, 108
    addi t2, s0, 180
avance:
    andi t3, t0, 511
    slli t3, t3, 12
    or t3, t3, sp
    sw t3, 0(t1)
    sw t3, 8(t1)
    sw t3, 16(t1)
    srli t0, t0, 9
    addi t1, t1, 24
    bne t1, t2, avance
    jal probar
    bnez a2, fin
    j mostrar

# a0 orientación, a1 posición horizontal en píxeles. Validar antes de mover.
probar:
    sltiu a2, a1, 29
    beqz a2, retorno
    lw t0, %lo(formas)(a0)
    srli a4, t0, 27
    andi t1, t0, 511
    srli t2, t0, 9
    andi t2, t2, 511
    srli t3, t0, 18
    andi t3, t3, 511
    sll t1, t1, a1
    sll t2, t2, a1
    sll t3, t3, a1
    lw t4, 0(s4)
    lw t5, 4(s4)
    lw t6, 8(s4)
    and t4, t4, t1
    and t5, t5, t2
    and t6, t6, t3
    or a2, t4, t5
    or a2, a2, t6
    bnez a2, retorno
    mv s6, t1
    mv s7, t2
    mv s3, t3
    slli s9, a4, 2
    mv a5, a0
    mv s8, a1
retorno:
    ret

mostrar:
    li a4, 0
mezclar:
    lw t0, 0(s4)
    lw t1, 4(s4)
    lw t2, 8(s4)
    or t0, t0, s6
    or t1, t1, s7
    or t2, t2, s3
    pintar t0, 0
    pintar t1, 24
    pintar t2, 48
    bnez a4, fijar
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
    andi t0, a3, 8
    bnez t0, bajar
    mv a0, a5
    mv a1, s8
    andi t0, a3, 4
    beqz t0, mover
    mv a0, s9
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
    j mostrar
bajar:
    lw t0, 4(s4)
    lw t1, 8(s4)
    lw t2, 12(s4)
    and t3, t0, s6
    and t4, t1, s7
    and t5, t2, s3
    or t3, t3, t4
    or a4, t3, t5
    bnez a4, mezclar
    lw t3, 0(s4)
    pintar t3, 0
    addi s4, s4, 4
    addi s5, s5, 24
    andi t2, a3, 8
    beqz t2, mostrar
    # Cada fila abandonada queda limpia y las últimas tres se repintan al fijar.
    j bajar
fijar:
    sw t0, 0(s4)
    sw t1, 4(s4)
    sw t2, 8(s4)
    beq t2, tp, pulso
    beq t0, tp, pulso
    bne t1, tp, nueva
pulso:
    # Una fila llena limpia la banda de tres filas de la pieza.
    addi s4, s4, 8
    addi s5, s5, 48
copiar:
    lw t0, -12(s4)
    sw t0, 0(s4)
    pintar t0, 0
    addi s4, s4, -4
    addi s5, s5, -24
    bgeu s4, s1, copiar
    srli t0, a6, 19
    bnez t0, puntos
    slli a6, a6, 1
    ori a6, a6, 1
    j puntos
fin:
    bnez a7, inicio
    # La banda sólida en la vista previa indica fin.
    sw tp, 132(s0)
    sw tp, 140(s0)
    sw tp, 148(s0)
esperar:
    lw t0, 0(gp)
    xor t0, t0, s10
    andi t0, t0, 48
    beqz t0, esperar
    andi a7, t0, 32
    j inicio
#include "arte.inc"
