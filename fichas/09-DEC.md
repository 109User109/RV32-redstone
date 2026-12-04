# 09 · Decodificador RV32I

**Módulo DEC.** Dependencias: Independiente.

Extrae RS1=IR[19:15], RS2=IR[24:20], RD=IR[11:7], F3=IR[14:12], ALT=IR[30]. OP y SYS usan los códigos del manual de integración. BAD indica instrucción fuera del conjunto admitido.

| Puerto | Sentido | Bits |
|---|---|---|
| IR | Entrada | 32 |
| OP | Salida | 4 |
| F3 | Salida | 3 |
| RS1 | Salida | 5 |
| RS2 | Salida | 5 |
| RD | Salida | 5 |
| ALT | Salida | 1 |
| BAD | Salida | 1 |
| SYS | Salida | 2 |

## Diseño de la pieza

Decodificá primero opcode, después funct3/funct7 donde correspondan. Para las inmediatas aritméticas comunes, los bits altos son parte del valor. En los desplazamientos inmediatos sí restringen la operación.

## Conexión y compactación

Publicá la tabla de verdad y ubicá pines según consumidores. Probá instrucciones emitidas por el compilador y palabras reservadas.

## Prueba de aceptación

ADDI de inmediato negativo es válido; SUB y SRA llevan funct7=0x20; MUL debe activar BAD. ECALL y EBREAK deben distinguirse. FENCE se admite con funct3=0.

## Pedido para Codex

> Diseñá exclusivamente el decodificador RV32I según la tabla del manual y comparalo con las instrucciones de pruebas/logica.py.
