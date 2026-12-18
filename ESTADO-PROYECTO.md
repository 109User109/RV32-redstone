# Traspaso del proyecto RV32 de redstone · 18 de diciembre de 2026

**Están terminadas las fichas 01 a 22. El próximo paso es conectar la CPU con la memoria de datos.** La placa de diagnóstico ejecuta programas desde 1 KiB de ROM con reloj común y escribe resultados en RF. La placa de memoria con 16 KiB de ROM y 8 KiB de RAM sigue separada. La regresión lógica pasó 231 vectores de instrucción, además de arranque, píxeles, reset y límite de ROM.

**CPU y DEBUG en `/tp 11562.5 17 6.5`**, mirando al sur y abajo. Con RUN y RESET apagados, pulsá STEP cinco veces dejando ocho segundos entre pulsos. ADDI guarda 42 en x1 y EBREAK deja PC=4, HALT=1 y CAUSE=3. Para reiniciar, activá RESET, esperá dos segundos, pulsá STEP, esperá ocho segundos y bajá RESET. [Montaje, ensayos y coordenadas](chips/DEBUG/ESTADO.md)

La rama del proyecto es `main`. Todos los comandos de estos informes parten del directorio que contiene `AGENTS.md`. [Repositorio de 109User109](https://github.com/109User109/RV32-redstone)

**Mando PAD en `/tp 9861.5 68 10.5`**, mirando al sur y abajo. Activá Izquierda para mover el punto bajo RV32. Desactivala para detenerlo. La parcela usa un reloj de demostración y devuelve la fila de VIDEO desplazada un bit. El montaje de lectura por MAP se prueba por separado. [Vista del visor](chips/PAD/visor.svg) · [Mando, medidas y pruebas](chips/PAD/ESTADO.md)

**Pantalla de VIDEO con píxeles de 2 × 2 lámparas en `/tp 10373 89 8`**, mirando al sur. Bajá la palanca del ojo que querés apagar, esperá un segundo y pulsá Guardar. Para restaurar el dibujo, subí las dos y repetí el pulso. La imagen se conserva en 256 bytes de VRAM. [Vista de la parcela](chips/VIDEO/visor.svg) · [Controlador y pruebas](chips/VIDEO/ESTADO.md)

**Pantalla de TILE en `/tp 10821 33 8`**, mirando al sur. Subí una de las dos palancas, esperá un segundo y pulsá Guardar. Cambia solo el píxel elegido entre los dos paneles. Para volver al inicio, bajá las dos y pulsá otra vez. [Vista de la parcela](chips/TILE/visor.svg) · [Medidas, pruebas y pines](chips/TILE/ESTADO.md)

**Panel de RAM en `/tp 7768 44 8`**, mirando al sur y abajo. Al cambiar la palanca amarilla Cruce se invierten las 32 lámparas. Apagada muestra `AA55AA55` de la palabra 63. Encendida muestra `55AA55AA` de la palabra 64, después de una escritura de un byte. Esperá a que la lectura termine de cambiar. [Pruebas y mediciones](chips/RAM/ESTADO.md) · [Plano de la memoria](chips/RAM/plano.svg)

**Panel de ROM en `/tp 7250 44 8`**, mirando al sur y abajo. Con las tres palancas verdes apagadas, activá Cruce. La lectura pasa de 0x89ABCDEF a 0xFEDCBA98. Las otras palancas suman 2, 4 y 8 KiB para recorrer los 16 bancos. [Pruebas, cambio de binario y coordenadas](chips/ROM/ESTADO.md)

**Panel de MAP en `/tp 6715 14 230`**, mirando al norte y abajo. Pulsá STEP tres veces con ocho segundos entre pasos. La escritura a ROM da HALT y CAUSE=7. Subí RESET, pulsá STEP una vez y volvé a bajarlo. Subí TMP[16] y repetí los tres pasos para escribir en RAM. [Panel, orígenes y pruebas](chips/MAP/ESTADO.md)

**Panel de LANE en `/tp 6165 21 8`**, mirando al sur y abajo. Con OFF=3, activá F3[2] junto al cartel «Sin signo». El byte alto de RAM64[0] pasa de `0xFFFFFF80` a `0x00000080` en las lámparas. [Montaje y mediciones](chips/LANE/ESTADO.md)

**Panel de CTRL en `/tp 5955 21 97`**, mirando al norte y abajo. STEP da un flanco, RUN mantiene la marcha. Esperá ocho segundos entre pasos. La placa de (11,0) repite JAL x0,+12 con una instrucción fija. FETCH, EXEC y COMMIT se suceden automáticamente. Cada tercer flanco el PC aumenta en 12. [Mandos, diagnóstico y pruebas](chips/CTRL/ESTADO.md)

**EX revisión 3** tiene 32 carriles paralelos y conserva todos los pines. Para verlos, usá `/tp 4360 65 365` y mirá al sur y abajo. [Comparación en planta y perfil](chips/EX/comparacion.png)

## Qué abrir al retomar

1. [AGENTS.md](AGENTS.md) define las entregas por módulo. [Contrato de la placa](placa/CONTRATO.md) fija la ISA RV32I, las fases, las señales activas y el mapa de direcciones.
2. [DEBUG](chips/DEBUG/ESTADO.md) y [generador de la CPU](chips/DEBUG/generar.py), [MAP](chips/MAP/ESTADO.md), [LANE](chips/LANE/ESTADO.md) y [RAM](chips/RAM/ESTADO.md) para preparar el camino de datos con un solo CTRL.
3. [CONEXIONES.csv](placa/CONEXIONES.csv) indica de dónde sale cada señal. Las coordenadas se toman de los `pines.json` de la revisión elegida. Cada índice es el número del bit, empezando en cero. [MONTAJE.md](placa/MONTAJE.md) define el orden de integración y de pruebas.

## Qué funciona hoy

| Fichas | Entrega física | Integración ya ensayada |
|---|---|---|
| 01–05 | ROM256, REG, MUX, RAM64 y RF | Pareja de ROM con lecturas de 512 direcciones, registros en cascada, selección de palabras, banco RAM con cuatro habilitaciones de byte y RF con dos lecturas simultáneas y x0 fijo. |
| 06–08 | ADD, CMP y SHIFT | Suma/resta, comparación con y sin signo, desplazamientos lógicos y aritméticos. EX usa CMP, SHIFT y la versión de un piso de ADD. |
| 09–10 | DEC e IMM | Se probaron DEC con el banco de registros y DEC con el generador de inmediatos en montajes separados. |
| 11 | EX, resultado Y y próxima dirección NPC | RF e IMM alimentan físicamente EX en la misma parcela. Se comprobaron los 64 bits de salida. En este montaje OP, F3, ALT, PC e IR tienen mandos de ensayo. |
| 12 | STATE, cinco registros de 32 bits | Captura simultánea de Y, NPC y B. PC retorna a EX. Siete ciclos dirigidos, retención, RESET y barrido de los 32 bits de RF.B. |
| 13 | CLOCK, paso y marcha continua | Flanco común a RF y STATE tras 25 ticks. Se verificaron siete secuencias de fases, las escrituras en x31, JAL y dos contadores a distinta distancia. |
| 14 | CTRL, secuenciador y diagnóstico | 143 flancos directos y 92 con CLOCK, RF, IMM, EX y STATE por motor. Siete causas de HALT y RESET durante STORE. |
| 15 | LANE, adaptación de cargas y escrituras | 68 enlaces rectos a RAM64. Por motor se probaron 480 casos directos, 198 escrituras, seis inhibiciones y 498 lecturas. El recorrido A → LD tardó hasta 123 ticks. |
| 16 | MAP, direcciones y permisos | Dos perfiles y dos distribuciones, 725 casos por combinación y motor. Con CTRL, ROM256, RAM64 y LANE se probaron 532 estados y 69 flancos por motor. |
| 17 | ROM con bancos de 1 KiB | Cartuchos de 2 y 16 KiB con MAP, CTRL, LANE y RAM64. Todas las palabras en Redpiler, las 15 fronteras de la ROM grande en ambos motores. Máximo de 349 ticks de CLK a LD en las transiciones medidas. |
| 18 | RAM de 32 bancos de 256 B | 2.048 palabras de 32 bits. El conjunto con CTRL, LANE, MAP y ROM de 16 KiB mide 507 × 329 × 508. Las pruebas incluyen escritura parcial, última palabra, fallo fuera de rango y recuperación por RESET. |
| 19 | TILE de 16 × 8, pareja de 32 × 8 | 539 estados del módulo y 931 de la pareja por variante y motor. Los 256 píxeles se probaron uno por uno. Se probaron también dos parejas superpuestas con datos independientes. |
| 20 | VIDEO de 64 × 32 con 256 bytes de VRAM | 16 paneles físicos y 8.192 lámparas contiguas. 632 estados y 283 flancos por motor con lectura y escritura por byte. La conexión física a MAP sigue pendiente. |
| 21 | PAD de ocho entradas | Las 256 combinaciones se probaron directamente y con MAP. El visor usa CLOCK y VIDEO para recorrer las 32 posiciones. El modelo ejecutó cursor.bin con 37 lecturas físicas. |
| 22 | DEBUG y CPU con ROM256 | Diagnóstico manual y continuo, 70 casos de cableado y un segundo programa con siete retiros y EBREAK en ambos motores. |

Las parcelas contienen demostraciones que pueden jugarse por separado. Para ensamblar, partir de la pieza sin mandos del módulo y aplicar origen y rotación de cada instancia. En el banco de EX ya están colocados RF e IMM. Sus 96 enlaces bit a bit pueden reutilizarse. Las lámparas y palancas de `ensayo.schem`, `integracion.schem` y `laboratorio.schem` son cargas de prueba.

## Próxima sesión · Ensamblado con RAM

1. Repetir la prueba de [DEBUG](chips/DEBUG/ESTADO.md) y conservar la parcela (22,0). Partir de su generador para una nueva placa. El primer objetivo es un perfil inicio con ROM256 y RAM64. La placa actual ya cierra RF → EX → STATE → RF y lleva las 32 líneas de IR a DEC e IMM. Reemplazar la dirección directa PC[9:2] de ROM256 por la de MAP y los permisos de ensayo por FETCH_OK, ALIGN_ERR y MAP_ERR. Conectar PH, OP, F3, PC, TMP, SD y ROM.Q según [CONEXIONES.csv](placa/CONEXIONES.csv).
2. Conectar LANE y RAM64. Insertar en el retorno TMP → RF.WD el selector de LANE.LD para LOAD. Usar un solo CTRL y CLOCK. Las ramas actuales de DEBUG tardan 25 ticks desde CLK hasta los pines y las de la placa de memoria 35. Medir de nuevo la simultaneidad y los 24 ticks de estabilidad de STATE a cada lado del flanco. Probar primero SW y LW consecutivos, después SB, SH, extensiones, límites, desalineación y RESET durante COMMIT. Repetir el diagnóstico original y el programa de saltos.
3. Para VIDEO, reservar la cara Z=250 del [módulo sin mandos](chips/VIDEO/VIDEO.schem). En la [placa de memoria](chips/RAM/pines.json) MAP.VID_Q aún tiene palancas. Conectar Q a esa entrada, MAP.ADDR[7:2] a AW, LANE.WD y LANE.BE, además de CLK y CTRL.STORE AND MAP.VID_SEL. En el [ensayo de PAD con MAP](chips/PAD/ESTADO.md) las ocho pistas llegan sin cruces. En la placa de memoria, sustituir las palancas de MAP.KEYS por ese bus y medir el recorrido desde el balcón.
## Qué sigue después

| Orden del plan | Trabajo y prueba de cierre |
|---|---|
| CPU con memoria | Completar el perfil inicio con MAP, LANE y un banco de RAM. Validar el retorno de LOAD y las escrituras parciales. |
| Periféricos y ampliación | Unir VIDEO y PAD al mapa de memoria de la CPU. Ejecutar `software/cursor.bin` y ampliar a los bancos del perfil juegos para ejecutar la gráfica en C. |
| Medición final | Documentar posiciones, cruces y distancias de la placa. Comprobar con el motor normal y Redpiler, medir el recorrido más lento, el período estable, instrucciones retiradas por segundo y tiempo de un cuadro. |

## Mundo y reproducción

Minecraft Java **1.20.4**, MCHPRS **0.5.2**, servidor local **127.0.0.1:25565**. La CPU con DEBUG ocupa (22,0). Los nuevos visores de PAD, VIDEO y TILE ocupan (19,0), (20,0) y (21,0). Los anteriores siguen en (18,0), (17,0) y (16,0). La placa de 16 KiB de ROM y 8 KiB de RAM ocupa (15,0), el panel de ROM ocupa (14,0), el primer montaje de MAP con CTRL ocupa (13,0), LANE con RAM64 ocupa (12,0) y el controlador automático ocupa (11,0). Con EX revisión 3, CLOCK ocupa (8,0), EX manual (9,0) y STATE manual (10,0). Los contadores siguen en (7,0). Los paneles de la revisión 2 se conservan en (4,0), (5,0) y (6,0). El original sigue en (2,0) y los cruces de muestra en (3,0). Para volver a levantar el mundo después de reiniciar la máquina, ejecutar `chips/ROM256/servidor/iniciar.sh` desde la raíz. Revisar `git status` antes de operar sobre el mundo: los archivos de otras parcelas pueden contener cambios del jugador. Para repetir un pegado, elegir espacio libre.

El informe de EX contiene los comandos de generación y de prueba de las dos variantes. La regresión lógica general se ejecuta con `python3 pruebas/logica.py`. Los resultados de los esquemas físicos y los del simulador se registran por separado. [Informe de EX y acceso al panel](chips/EX/ESTADO.md)
