# PONG para RV32I. Dos paletas, tiros de punta y marcador a cinco puntos.
.option norvc
.option norelax
.section .text
.globl _start, paso, gol, fin, espera, digitos

.macro cuatro v, b, off
    sb \v, (\off)(\b)
    sb \v, (\off+8)(\b)
    sb \v, (\off+16)(\b)
    sb \v, (\off+24)(\b)
.endm
.macro fila y, izq, der
    li t0, \izq
    li t1, \der
    sw t0, (8*\y)(s0)
    sw t1, (8*\y+4)(s0)
.endm
_start:
    li s0, 0x20000
    li s1, 0x30000
    addi a5, s0, 56      # y=7
    addi a6, s0, 216     # y=27
    addi a7, s0, 184     # y=23
    li gp, 15
    # P O N G en letras de 5x5 con dos columnas de separación.
    fila 0, 0x38780000, 0x1e22
    fila 1, 0x44880000, 0x0126
    fila 2, 0x44780000, 0x1d2a
    fila 3, 0x44080000, 0x1132
    fila 4, 0x38080000, 0x0e22
    # Bandas y marcas del centro de la cancha.
    fila 6, 0x7ffffffc, 0x3ffffffe
    sw t0, 248(s0)
    sw t1, 252(s0)
    addi t6, s0, 140
    li s9, 0             # 0 demo, 1 humano a la izquierda, 3 dos humanos
    lw s8, 0(s1)
reinicio:
    li s10, 0
    li s11, 0
    sb zero, 40(s0)
    sb zero, 47(s0)
    # Un rombo junto a cada tanteador identifica un mando humano.
    andi t0, s9, 1
    slli t0, t0, 3
    srli t1, s9, 1
    slli t1, t1, 4
    sb t0, 9(s0)
    sb t0, 25(s0)
    sb t1, 14(s0)
    sb t1, 30(s0)
    beqz t0, marca1
    li t0, 28
marca1:
    sb t0, 17(s0)
    beqz t1, marca2
    li t1, 56
marca2:
    sb t1, 22(s0)
    # Limpiar solamente los dos carriles de paleta.
    mv t0, a5
    addi t1, s0, 248
limpiar:
    sb zero, 0(t0)
    sb zero, 7(t0)
    addi t0, t0, 8
    bltu t0, t1, limpiar
    addi s6, s0, 120
    addi s7, s6, 7
    li t0, 224
    li t1, 7
    mv t2, s6
    addi t3, s6, 64
centrar:
    sb t0, 0(t2)
    sb t1, 7(t2)
    addi t2, t2, 8
    bne t2, t3, centrar
    li s4, -4
    li s5, 16
marcar:
    slli t0, s10, 2
    add t0, t0, s10
    slli t1, s11, 2
    add t1, t1, s11
    mv t2, s0
    addi t3, s0, 40
cifra:
    lbu t4, %lo(digitos)(t0)
    lbu t5, %lo(digitos)(t1)
    sb t4, 0(t2)
    sb t5, 7(t2)
    addi t0, t0, 1
    addi t1, t1, 1
    addi t2, t2, 8
    bne t2, t3, cifra
    li t0, 5
    bge s10, t0, fin
    bge s11, t0, fin
    li s2, 28
    addi s3, s0, 136
    li tp, 6
    j mostrar

# Actualiza cuatro filas en cada extremo sin repintar el campo.
# a0 puntero, a1 máscara, a2 orden (1 subir, 2 bajar, 0 seguir la pelota).
paleta:
    bnez a2, humano
    sub t0, s3, a0
    addi t0, t0, 7        # ignorar el offset de byte de J2
    slti t1, t0, 8
    bnez t1, subir
    slti t1, t0, 32
    bnez t1, listo
    j bajar
humano:
    andi t0, a2, 1
    beqz t0, bajar
subir:
    addi t0, a5, 7
    bleu a0, t0, listo
    cuatro zero, a0, 32
    addi a0, a0, -32
    cuatro a1, a0, 0
    ret
bajar:
    bgeu a0, a7, listo
    cuatro zero, a0, 0
    addi a0, a0, 32
    cuatro a1, a0, 32
listo:
    ret

paso:
    lw t0, 0(s1)
    xor a4, t0, s8
    mv s8, t0
    andi t0, a4, 112
    bnez t0, modo
    andi a2, a4, 3
    andi t0, s9, 1
    bnez t0, jugador1
    bgez s4, lado2
    addi t0, s2, -16
    andi t0, t0, -9
    bnez t0, lado2
    li a2, 0
    j mover1
jugador1:
    beqz a2, lado2
mover1:
    mv a0, s6
    li a1, 224
    jal paleta
    mv s6, a0
lado2:
    andi t0, s9, 2
    bnez t0, jugador2
    bltz s4, pelota
    addi t0, s2, -32
    andi t0, t0, -9
    bnez t0, pelota
    li a2, 0
    j mover2
jugador2:
    srli a2, a4, 2
    andi a2, a2, 3
    beqz a2, pelota
mover2:
    mv a0, s7
    li a1, 7
    jal paleta
    mv s7, a0

pelota:
    li t0, 8
    sub t1, s3, s6
    beq s2, t0, choque
    li t0, 52
    bne s2, t0, avanzar
    sub t1, s3, s7
    addi t1, t1, 7
choque:
    # Altura relativa -2, 0, 2, 4 o 6. En las puntas el tiro vale doble.
    addi t1, t1, 16
    li t0, 64
    bgtu t1, t0, gol
    neg s4, s4
    li tp, 6
    beqz t1, doble
    bne t1, t0, direccion
doble:
    li tp, 15
direccion:
    addi t1, t1, -32
    beqz t1, avanzar
    li s5, 16
    bgtz t1, avanzar
    li s5, -16
avanzar:
    add s2, s2, s4
    add s3, s3, s5
    bltu s3, a5, rebote
    bleu s3, a6, mostrar
rebote:
    neg s5, s5
    add s3, s3, s5
    add s3, s3, s5
mostrar:
    srli t0, s2, 3
    add t0, t0, s3
    andi t1, s2, 4
    sll t2, tp, t1
    sll t3, gp, t1
    cuatro zero, t6, 0
    sb t2, 0(t0)
    sb t3, 8(t0)
    sb t3, 16(t0)
    sb t2, 24(t0)
    mv t6, t0
    j paso

gol:
    li t0, 1
    bne tp, gp, sumar
    li t0, 2
sumar:
    bltz s4, derecha
    add s10, s10, t0
    j saque
derecha:
    add s11, s11, t0
saque:
    neg s5, s5
    j marcar

fin:
    beqz s9, reinicio
    li t1, -1
    bge s11, t0, gana2
    sb t1, 40(s0)
    j espera
gana2:
    sb t1, 47(s0)
espera:
    lw t0, 0(s1)
    xor a4, t0, s8
    mv s8, t0
    andi t0, a4, 112
    beqz t0, espera
modo:
    li s9, 0
    andi t1, t0, 64
    bnez t1, reinicio
    li s9, 1
    andi t1, t0, 16
    bnez t1, reinicio
    li s9, 3
    j reinicio
digitos:
    .byte 62,34,34,34,62
    .byte 8,12,8,8,28
    .byte 62,32,62,2,62
    .byte 62,32,60,32,62
    .byte 34,34,62,32,32
    .byte 62,2,62,32,62
    .byte 62,2,62,34,62
