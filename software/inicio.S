.section .text.init
.globl _start
_start:
    la sp, _stack
    la t0, _ldata
    la t1, _data
    la t2, _edata
1:  beq t1, t2, 2f
    lw t3, 0(t0)
    sw t3, 0(t1)
    addi t0, t0, 4
    addi t1, t1, 4
    j 1b
2:  la t0, _bss
    la t1, _ebss
3:  beq t0, t1, 4f
    sw zero, 0(t0)
    addi t0, t0, 4
    j 3b
4:  call main
    ebreak
