# Cómo dimensionar y ensamblar la computadora

## 00 · Medir el espacio antes de diseñar

Tomá las coordenadas opuestas del volumen realmente edificable. Calculá X=|x2-x1|+1, Y=|y2-y1|+1 y Z=|z2-z1|+1. En el servidor estándar el plot documentado es 512×512 en planta; el volumen útil depende de tu instalación, la altura y lo ya ocupado. Anotá también desde dónde mirarás la pantalla. Si no hay acceso al servidor, las primeras fichas se pueden diseñar con envolventes paramétricas y marcar el encaje como pendiente.

Reservá primero el frente para pantalla y mandos; obtené su ancho, alto y profundidad del par de paneles de prueba. Reservá detrás o al costado espacio para VIDEO. Ubicá la CPU cerca de RF/EX; la memoria cerca del bus MAP. Prevé acceso al panel de paso manual, canales para dirección y datos de vuelta y el árbol de reloj. Este orden de vecindades es una propuesta; Codex puede encontrar una planta mejor con las medidas reales.

| Registro a completar por Codex | Magnitud |
|---|---|
| Espacio real y frente de pantalla | Dos esquinas XYZ, exclusiones, volumen y orientación de juego |
| Pieza colocada | Origen, orientación, tamaño XYZ, paso de repetición por eje |
| Pareja cableada | Caja completa, bloques ocupados, ancho de canales, carga de salida y ticks de asentamiento |
| Ruta temporal | Desde qué pin se mide, carga, flanco de subida/bajada, peor latencia y versión de servidor |
| Decisión | Variante elegida, ahorro conseguido, costo temporal y qué falta verificar |

## Cómo elegir la variante compacta

Compará al menos dos disposiciones en el tramo que más se repite. El espacio útil es la caja ocupada con conexiones y acceso real a los pines. Para una fila uniforme de n bancos, su longitud estimada es L1+(n-1)·paso, donde paso=L2-L1 medido en el eje de repetición de una pareja con la misma terminación. Agregá los selectores que crecen con el número de bancos, enlaces entre filas, bajadas y reloj; recalculá la caja en cada eje. Esta fórmula orienta la distribución, no sustituye colocar las cajas y revisar choques. Contar solamente bloques de redstone omite el aire necesario para cablear.

En una ubicación admisible, compará densidad y tiempo extremo a extremo. Un ahorro de bloques que obligue a bajar mucho el reloj puede empeorar el juego. Guardá el mejor diseño reproducible que cumpla las pruebas y anotá por qué se eligió. Si la configuración objetivo excede el plot, probá plegado en Y o una macro diferente; también podés reducir bancos conservando los 32 bits y reajustar MAP y el enlazador. No se afirma que 16 KiB + 8 KiB entren ni que una pieza sea óptima global.

## Convención física que se fija después de cada ficha

Cada instancia tiene caja local desde (0,0,0) hasta (X-1,Y-1,Z-1). En pines.json identificá por señal: nombre, ancho, índice de cada bit, XYZ del pin, cara en que se enchufa el cable y sentido lógico. Listá por separado alimentación lógica constante, CLK y RESET cuando existan. Usá la misma convención para las dos piezas que se juntan. Para cada instancia registrá origen mundial y rotación; transformá puntos y caras con la misma rotación antes de sumar el origen. El bloque situado frente a la cara indicada es la primera posición de conexión externa.

Codex debe escribir el generador como código editable, exportar el .schem de la pieza sola y mantener palancas/lámparas de ensayo en un montaje aparte. En cada enlace, anotá de qué pin y bit parte y en cuál termina. Añadí regeneración, aislamiento y separación según la ruta elegida. Comprobá cruces y cargas con dos copias trabajando a la vez. Los archivos generados en futuras sesiones son los que fijarán las coordenadas exactas de la máquina terminada.

## Orden para armar y probar el sistema

| Hito | Qué conectar | Resultado observable |
|---|---|---|
| 1 · Banco de programa | Fuentes de prueba → 01, después 17. Dos contenidos y selector común | Comparar 512 lecturas con los dos archivos de vectores; sin cruces ni alias |
| 2 · Camino de datos | 05 → 11 → 12 → retorno a 05. Probar operandos con paso manual; sumar 09 y 10 | ADD, SUB, shift y salto producen resultados y próximo PC esperados |
| 3 · CPU con ROM | 13 y 22 → 14/12; PC → 16 → 17 → IR → 09/10 → 05/11. Usar diagnostico.bin | Tres pasos retiran ADDI; FETCH y EXEC de EBREAK detienen. x1=42, PC=4, CAUSE=3 |
| 4 · RAM real | 04 → 18. Unir 15/16 con STORE, lectura y retorno a RF | Firmas distintas en bordes; SB y SH preservan otros bytes; reiniciar durante COMMIT no escribe |
| 5 · Pantalla y mando | Ensayar 19 en pareja, montar 20 en el frente y 21 en el borde. Conectar ambos a 16 | Leer dos teclas y mover un píxel. Cruzar x=15/16, 31/32 e y=7/8; verificar el último píxel |
| 6 · Juego y escalado | Activar todo el framebuffer. Ejecutar cursor.bin; después compilar grafica.c para la capacidad instalada | La tecla cambia el avance del cursor; la gráfica se desplaza. Medir render y reloj con pantalla visible |
| 7 · Cierre del plano | Colocar cajas desde pines reales, tender buses, compilar en MCHPRS y probar copia completa | Coordenadas de cada instancia y enlace, chequeo de choques, margen de reloj y medición de velocidad |

En las primeras pruebas se permiten cables de prueba para entradas de módulos aún no fabricados. Las salidas de las regiones ausentes pueden fijarse a cero durante la prueba de CPU sin memoria de datos. Para la placa completa la lista exacta de conexiones está en CONEXIONES.csv. La tabla del contrato cubre las conexiones internas del ensamblaje EX y de cada conjunto de memoria.

## Montaje de redstone y verificación final

En Java 1.20.4 con MCHPRS v0.5.2, cargar la pieza en el directorio schems del servidor y usar //load nombre y //paste -u en espacio libre. Desactivar Redpiler con /rp r antes de editar. Comparar primero los vectores con paso estable y luego con /rp c. Para velocidad, ensayar /rtps unlimited en una copia; consultar las opciones de la versión instalada. Los ticks simulados por segundo, el período de CPU y los FPS son tres medidas distintas.

Medí el tiempo desde salida válida del registro origen hasta llegada estable al destino más lejano. Incluí tiempo de captura y diferencia de llegada del reloj. Ajustá el período y repetí con memoria llena de patrones mixtos y pantalla cambiando. Medí instrucciones retiradas por segundo de pared y tiempo para dibujar un cuadro visible. En régimen, instrucciones/s = RTPS efectivos / (3 × ticks de redstone por microciclo). Ninguna cifra de velocidad o encaje se considera medida hasta ejecutar el montaje físico.

## Referencias

[MCHPRS y comandos](https://github.com/MCHPR/MCHPRS) · [Releases del servidor](https://github.com/MCHPR/MCHPRS/releases) · [ISA base RV32I](https://docs.riscv.org/reference/isa/unpriv/rv32.html) · [Toolchain RISC-V](https://github.com/riscv-collab/riscv-gnu-toolchain) · [Formato Sponge v2](https://github.com/SpongePowered/Schematic-Specification/blob/master/versions/schematic-2.md)

## Cómo probar dos bancos de ROM desde la primera sesión

El contenido de pruebas/rom256.bin ocupa exactamente 1024 bytes; el segundo banco usa pruebas/rom256_b.bin. Cada CSV define 256 pares A_local y Q como valores hexadecimales. Conectá los mismos A[7:0] a ambos chips y usá A[8] para seleccionar la salida. Para las direcciones de palabra 0x000, 0x0FF, 0x100 y 0x1FF se esperan respectivamente 0x01234567, 0x89ABCDEF, 0xFEDCBA98 y 0x76543210. Un procesador que direcciona bytes llega a esas cuatro palabras con 0x000, 0x3FC, 0x400 y 0x7FC. Si ambos bancos reciben el mismo binario, un cable de selección mal conectado puede pasar inadvertido.
