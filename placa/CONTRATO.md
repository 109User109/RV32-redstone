# Contrato de placa y programa

## Recursos y escala

Procesador entero RV32I, little-endian, 32 registros de 32 bits, x0 constante y PC inicial 0. Instrucción alineada de 4 bytes. Tres microciclos por instrucción retirada. Código C bare metal con ABI ILP32; las bibliotecas y programas se compilan para esta placa y sus periféricos. Se contemplan desplazador completo, doble lectura de registros, acceso por byte y framebuffer legible. Multiplicación, división y flotantes pueden resolverse con software. Una unidad M o un acelerador gráfico son ampliaciones futuras con pruebas propias.

| Recurso | Primera integración física | Configuración objetivo |
|---|---|---|
| CPU | RV32I de 32 bits | Misma ISA y mismo ancho |
| ROM | 1 banco de 256 × 32 = 1 KiB | 16 bancos = 16 KiB |
| RAM | 1 banco de 64 × 32 = 256 B | 32 bancos = 8 KiB |
| Vídeo | 2 paneles para ensayar una palabra visible | 16 paneles; 64 × 32, 1 bit/píxel, 256 B VRAM |
| Entradas | 8 líneas por sondeo | Mando de ocho entradas y panel de diagnóstico |

La pareja de paneles es una prueba de integración; el software general usa el framebuffer completo. Capacidad final y velocidad se fijan después de medir. Elegí números de bancos potencia de dos en estos perfiles. En el simulador, el perfil inicio corresponde a la primera ROM/RAM y el perfil juegos a las capacidades objetivo. El perfil banco es una configuración pequeña exclusiva de las pruebas de regresión.

## Convención de señales

Nombres de fichas en mayúsculas. [hi:lo] incluye ambos extremos. Bit 0 es el de menor peso. ADDR y PC son direcciones en bytes; AW de los bancos cuenta palabras. Señales activas en 1; flanco activo ascendente abstracto. Un elemento combinacional necesita tiempo de asentamiento antes de ser capturado. Todos los elementos con CLK ven el mismo evento lógico. Las salidas antiguas son válidas durante la captura; la escritura se hace efectiva una sola vez al cerrar la fase. En un circuito de dos fases, los intervalos internos de retención y su distribución forman parte de CLOCK y de la macro secuencial. Las cargas de bus se resuelven con selección y aislamiento; cada bus leído presenta un único valor.

El archivo CONEXIONES.csv da origen, destino, ancho y condición para cada pin de entrada de la placa. Las salidas observables extra pueden llevarse a sondas. El montaje final usa los XYZ de las versiones de chip elegidas; no hacen falta pines predeterminados para diseñar el primer chip.

## Direcciones de la configuración juegos

| Región | Bytes inclusive | Regla |
|---|---|---|
| ROM | 0x00000000..0x00003FFF | Fetch alineado y cargas de datos. Solo lectura |
| RAM | 0x00010000..0x00011FFF | Cargas y tiendas, alineación natural |
| VRAM | 0x00020000..0x000200FF | Cargas y tiendas como memoria, little-endian |
| Mando | 0x00030000 | Solo LW en la base. Resultado = 24 bits cero + KEYS[7:0] |

Con un banco, ROM termina en 0x3FF y RAM en 0x100FF. Una dirección fuera de lo instalado falla antes de truncar a AW. La pila inicial es base RAM + capacidad, 0x12000 para juegos. El script `software/compilar.sh` usa el perfil juegos. Para C en inicio, `software/compilar-inicio.sh` define `__inicio` al enlazar, con pila inicial en 0x10100 y 128 bytes de reserva. Los demos de máquina suministrados prescinden de pila.

## Tabla de ISA para DEC y EX

| OP (decimal) | Opcode hexadecimal y validez | Y en EXEC y próximo PC |
|---|---|---|
| 0 R | 33; funct7=00; también 20 para F3 0 o 5 | ALU(A,B); NPC=PC+4 |
| 1 I | 13; shift izquierdo F3=1 solo funct7=00; derecho F3=5 acepta 00/20; demás inmediatos admiten todo su campo | ALU(A,I); NPC=PC+4 |
| 2 LOAD | 03; F3=0,1,2,4,5 | Y=A+I; LD a RD en COMMIT |
| 3 STORE | 23; F3=0,1,2 | Y=A+I; B a SD; memoria en COMMIT |
| 4 BRANCH | 63; F3=0,1,4,5,6,7 | NPC=PC+I si se cumple EQ,NE,LT,GE,LTU,GEU respectivamente; si no, PC+4 |
| 5 JAL | 6F | Y=PC+4, NPC=PC+I |
| 6 JALR | 67; F3=0 | Y=PC+4, NPC=(A+I) AND 0xFFFFFFFE |
| 7 LUI | 37 | Y=I |
| 8 AUIPC | 17 | Y=PC+I |
| 9 FENCE | 0F; F3=0 | Retira como operación ordenada sin escritura |
| 10 SYSTEM | Palabra 00000073 o 00100073 | SYS=1 ECALL o 2 EBREAK; parada en EXEC |
| 15 ilegal | Las demás codificaciones no admitidas | BAD=1; parada en EXEC |

SYS=0 en las demás clases. NPC por defecto vale PC+4. Para Y que nunca se escribe es admisible cero. Operaciones ALU por F3: 0 suma/resta, 1 SLL, 2 SLT, 3 SLTU, 4 XOR, 5 SRL/SRA, 6 OR, 7 AND. Para F3=0, la resta aplica solo a R con ALT=1. Para F3=5 se usa ALT para la extensión de signo. El desplazamiento usa cinco bits. SLT/SLTU entregan 0 o 1 en una palabra de 32 bits. Sumas y restas envuelven módulo 2^32.

| Formato | Composición del inmediato, mayor peso a la izquierda |
|---|---|
| I / JALR / LOAD | extender signo IR[31:20] |
| S | extender signo {IR[31:25], IR[11:7]} |
| B | extender signo {IR[31], IR[7], IR[30:25], IR[11:8], 0} |
| U | {IR[31:12], 12 ceros} |
| J | extender signo {IR[31], IR[19:12], IR[20], IR[30:21], 0} |

## Secuencia y habilitaciones

| Fase | Antes del flanco | Captura y transición |
|---|---|---|
| FETCH 0 | ADDR=PC; la ROM entrega IR_IN | Si FETCH_OK, FETCH_EN=1 e IR toma la instrucción; sigue EXEC |
| EXEC 1 | RF entrega A y B. EX calcula Y y NPC | Si válida, EXEC_EN=1; TMP=Y, NEXT=NPC, SD=B; sigue COMMIT |
| COMMIT 2 | ADDR=TMP. En LOAD se selecciona LD; en el resto, TMP | RETIRE=1 si válida; PC=NEXT; RF_WE en R,I,LOAD,JAL,JALR,LUI,AUIPC; STORE en tienda; sigue FETCH |
| HALT 3 | HALT alto y CAUSE retenida | Mantiene estado hasta RESET |

RESET síncrono domina: suprime STORE, RF_WE, RETIRE y capturas, pone PC=0, PH=FETCH y CAUSE=0. Memorias, pantalla y registros generales conservan su contenido; el arranque de software inicializa lo que usa. La alineación de NPC se comprueba si el salto o la rama se toman, equivalentes a comprobar el NPC realmente seleccionado. Errores en COMMIT aplican solo a LOAD/STORE. ALIGN_ERR precede a MAP_ERR. Para una falta, no se retira la instrucción y no cambia el PC causante.

| CAUSE | Significado |
|---|---|
| 0 / 1 | Normal / fetch fuera de ROM |
| 2 / 3 / 4 | ECALL / EBREAK / codificación ilegal |
| 5 / 6 / 7 | Destino de salto desalineado / dato desalineado / región o permiso inválido |

## Enlaces internos de ejecución y memoria

| Destino | Origen o selección |
|---|---|
| EX.ADD.A, B, SUB | A; segundo operando = B en R o inmediato I en operaciones inmediatas y direcciones; SUB solo en R/SUB |
| EX.CMP.A, B | A y B para ramas/R; A e I para SLTI/SLTIU |
| EX.SHIFT.A, N, RIGHT, ARITH | A; bits [4:0] de B o I; RIGHT=(F3=5); ARITH=ALT |
| EX.NPC y Y | Salidas de chips 06–08, lógica bit a bit, PC+4 y PC+I según la tabla de ISA |
| RF.WD | Si OP=LOAD, LANE.LD; en otro caso STATE.TMP |
| MAP.RWORD | ROM.Q, RAM.Q, VIDEO.Q o KEYS extendido con ceros según dirección |
| RAM.WE / VIDEO.WE | CTRL.STORE AND la selección de región correspondiente; RESET los inhibe |
| ROM256.A / RAM64.A | Respectivamente AW[7:0] / AW[5:0]. Bits superiores eligen banco |
| RAM64.WE / RAM64.BE | RAM.WE AND banco elegido / RAM.BE; clock compartido |
| VIDEO → TILE | Pareja de columnas y fila según ficha 20. Solo esas dos piezas reciben WE activo |
| TILE → VIDEO.Q | Q[15:0] del panel izquierdo; Q[31:16] proviene del Q de 16 bits del derecho |

BE de SB es 1 desplazado por OFF; BE de SH es 0011 si OFF=0 o 1100 si OFF=2; BE de SW=1111. LB/LBU aceptan cualquier offset, LH/LHU requieren bit 0 en cero y LW/SW requieren ambos bits en cero. El software ubica el píxel (x,y) en el byte 0x20000+8*y+(x>>3), máscara 1<<(x&7). Escribir un solo píxel preserva los otros siete con lectura-modificación-escritura.
