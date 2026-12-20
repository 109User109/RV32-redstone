# Snake para la placa inicio. Las coordenadas codifican (VRAM << 5) + y*256 + x.
# El desplazamiento a la derecha por 5 da la dirección y SLL usa sólo los 5 bits de x.
.option norvc
.option norelax
.section .text
.globl _start, paso, fin

# Media fila derecha. El bit menos significativo queda a la izquierda.
.macro fila y, valor
    li t0, \valor
    sw t0, (8*\y+4)(s0)
.endm

_start:
    li s0, 0x20000
    li s1, 0x30000
    li s2, 0x400000
    li s3, 1
    # Título y marco de la barra de 20 puntos.
    fila 2, 0x3e89c8bc   # .####.#...#..###..#...#.#####
    fila 3, 0x024a2982   # #.....##..#.#...#.#..#..#....
    fila 4, 0x022a2982   # #.....##..#.#...#.#.#...#....
    fila 5, 0x1e1bea9c   # .###..#.#.#.#####.##....####.
    fila 6, 0x022a2ca0   # ....#.#..##.#...#.#.#...#....
    fila 7, 0x024a2ca0   # ....#.#..##.#...#.#..#..#....
    fila 8, 0x3e8a289e   # ####..#...#.#...#.#...#.#####
    li t0, 0x0ffffff0
    sw t0, 196(s0)
    sw t0, 228(s0)
    li t0, 0x08000010
    sw t0, 204(s0)
    sw t0, 212(s0)
    sw t0, 220(s0)

reinicio:
    # Bordes sólidos. Desenrollar evita esperar 4 instrucciones por fila.
    li t0, -1
    sw t0, 0(s0)
    sw t0, 248(s0)
    li t0, 0x80000001
    .set y, 1
    .rept 30
        sw t0, (8*y)(s0)
        .set y, y+1
    .endr
    li s4, 0x40100d       # cabeza
    li s5, 0x401010       # fruta
    li s6, 1              # rumbo inicial hacia la derecha
    li s7, 0x10000        # cola en RAM
    addi s8, s7, 24       # primera posición libre
    li s9, 483            # semilla
    li s10, 0x08000010    # marcador vacío
    sw s10, 212(s0)
    addi t0, s4, -5
    .set off, 0
    .rept 6
        sw t0, off(s7)
        addi t0, t0, 1
        .set off, off+4
    .endr
    li t0, 0x80013f01
    sw t0, 128(s0)
    # Manzana
    fila 12, 0x00070000   # .....###.
    fila 13, 0x00018000   # ....##...
    fila 14, 0x00077000   # .###.###.
    fila 15, 0x000ff800   # #########
    fila 16, 0x000ff800   # #########
    fila 17, 0x000ff800   # #########
    fila 18, 0x0007f000   # .#######.
    fila 19, 0x00077000   # .###.###.
    fila 20, 0x00000000   # .........
    lw s11, 0(s1)

paso:
    lw t0, 0(s1)
    xor t1, s11, t0
    mv s11, t0
    andi t0, t1, 16
    bnez t0, reinicio
    andi t1, t1, 15
    beqz t1, avanzar
    li t0, -1
    andi t2, t1, 1
    bnez t2, girar
    li t0, 1
    andi t2, t1, 2
    bnez t2, girar
    li t0, -256
    andi t2, t1, 4
    bnez t2, girar
    li t0, 256
girar:
    add t2, s6, t0
    beqz t2, avanzar       # ignorar media vuelta
    mv s6, t0
avanzar:
    add s4, s4, s6
    sw s4, 0(s8)
    addi s8, s8, 4
    andi s8, s8, -257     # vuelta a 0x10000 al llegar a 0x10100
    beq s4, s5, comer
    lw t3, 0(s7)
    addi s7, s7, 4
    andi s7, s7, -257
    beq s4, t3, paso      # la cola se libera en este mismo paso
    srli t0, s4, 5
    lw t1, 0(t0)
    sll t2, s3, s4
    and t4, t1, t2
    bnez t4, perder
    or t1, t1, t2
    sw t1, 0(t0)
    srli t0, t3, 5
    lw t1, 0(t0)
    sll t2, s3, t3
    xor t1, t1, t2
    sw t1, 0(t0)
    j paso

comer:
    # La fruta ya está encendida. Conservar la cola y sumar una luz a la barra.
    slli t0, s10, 1
    or s10, s10, t0
    slli s10, s10, 4
    srli s10, s10, 4
    sw s10, 212(s0)
    li t0, 0x09fffff0
    beq s10, t0, ganar
buscar:
    # Generador de período 1024. Rechazar paredes y cuerpo por lectura de vídeo.
    slli t0, s9, 2
    add s9, s9, t0
    addi s9, s9, 1
    andi s9, s9, 1023
    andi t0, s9, 31
    andi t1, s9, 992
    slli t1, t1, 3
    or s5, t0, t1
    add s5, s5, s2
    srli t0, s5, 5
    lw t1, 0(t0)
    sll t2, s3, s5
    and t3, t1, t2
    bnez t3, buscar
    or t1, t1, t2
    sw t1, 0(t0)
    j paso
perder:
    fila 12, 0x000c1800   # ##.....##
    fila 13, 0x000e3800   # ###...###
    fila 14, 0x00077000   # .###.###.
    fila 15, 0x0003e000   # ..#####..
    fila 16, 0x0001c000   # ...###...
    fila 17, 0x0003e000   # ..#####..
    fila 18, 0x00077000   # .###.###.
    fila 19, 0x000e3800   # ###...###
    fila 20, 0x000c1800   # ##.....##
    j fin
ganar:
    fila 12, 0x00080000   # ........#
    fila 13, 0x000c0000   # .......##
    fila 14, 0x000e0000   # ......###
    fila 15, 0x00070000   # .....###.
    fila 16, 0x00038800   # #...###..
    fila 17, 0x0001d800   # ##.###...
    fila 18, 0x0000f000   # .####....
    fila 19, 0x00006000   # ..##.....
    fila 20, 0x00000000   # .........
fin:
    lw t0, 0(s1)
    xor t0, s11, t0
    andi t0, t0, 16
    beqz t0, fin
    j reinicio
