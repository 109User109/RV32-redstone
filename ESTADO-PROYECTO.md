# Traspaso del proyecto RV32 de redstone · 12 de diciembre de 2026

**El proyecto continúa en la ficha 16, MAP.** Las fichas 01 a 15 tienen generador, esquema integrable, pines y resultados en `chips/<ID>/`. Quedan **7 fichas de módulos (16 a 22)**, además del cableado de la placa y de sus pruebas completas. CTRL ya secuencia las fases. Falta conectar la lectura de programa, la decodificación y la ruta de escritura para ejecutar programas autónomos. La regresión de referencia pasó 231 vectores de instrucción, además de arranque, píxeles, reset y límite de ROM.

La rama del proyecto es `main`. Todos los comandos de estos informes parten del directorio que contiene `AGENTS.md`. [Repositorio de 109User109](https://github.com/109User109/RV32-redstone)

**Panel de LANE en `/tp 6165 21 8`**, mirando al sur y abajo. Con OFF=3, activá F3[2] junto al cartel «Sin signo». El byte alto de RAM64[0] pasa de `0xFFFFFF80` a `0x00000080` en las lámparas. [Montaje y mediciones](chips/LANE/ESTADO.md)

**Panel de CTRL en `/tp 5955 21 97`**, mirando al norte y abajo. STEP da un flanco, RUN mantiene la marcha. Esperá ocho segundos entre pasos. La placa de (11,0) repite JAL x0,+12 con una instrucción fija. FETCH, EXEC y COMMIT se suceden automáticamente. Cada tercer flanco el PC aumenta en 12. [Mandos, diagnóstico y pruebas](chips/CTRL/ESTADO.md)

**EX revisión 3** tiene 32 carriles paralelos y conserva todos los pines. Para verlos, usá `/tp 4360 65 365` y mirá al sur y abajo. [Comparación en planta y perfil](chips/EX/comparacion.png)

## Qué abrir al retomar

1. [AGENTS.md](AGENTS.md) define las entregas por módulo. [Contrato de la placa](placa/CONTRATO.md) fija la ISA RV32I, las fases, las señales activas y el mapa de direcciones.
2. [Ficha de MAP](fichas/16-MAP.md), [LANE](chips/LANE/ESTADO.md), [MUX](chips/MUX/ESTADO.md), [RAM64](chips/RAM64/ESTADO.md), [STATE](chips/STATE/ESTADO.md) y [CTRL](chips/CTRL/ESTADO.md) contienen los requisitos inmediatos y los tiempos ya medidos.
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

Las parcelas contienen demostraciones que pueden jugarse por separado. Para ensamblar, partir de la pieza sin mandos del módulo y aplicar origen y rotación de cada instancia. En el banco de EX ya están colocados RF e IMM. Sus 96 enlaces bit a bit pueden reutilizarse. Las lámparas y palancas de `ensayo.schem`, `integracion.schem` y `laboratorio.schem` son cargas de prueba.

## Próxima sesión · MAP

1. Empezar por [16 · MAP](fichas/16-MAP.md). Alternar PC en FETCH y TMP en el resto de fases. Usar valores distintos en ROM_Q, RAM_Q, VID_Q y KEYS. Verificar RWORD, FETCH_OK, RAM_SEL y VID_SEL. Comparar dos distribuciones con la misma carga.
2. Probar los perfiles inicio y juegos. En inicio comprobar 0x3FF / 0x400 y 0x100FF / 0x10100 antes de truncar a la dirección de banco. Verificar ambos extremos de vídeo y que el mando acepte solo LW en 0x30000. Comprobar la prioridad de ALIGN_ERR sobre MAP_ERR en CTRL.
3. Conectar una fuente real por vez. En la [prueba de LANE](chips/LANE/montar.py) hay 32 retornos directos de RAM64.Q a RWORD. Al insertar MAP hay que retirarlos y conservar los 36 enlaces de WD y BE. Verificar que una escritura a ROM termine con CAUSE=7, PC conservado y RAM intacta.
4. Para el ensamblado usar la [placa de CTRL](chips/CTRL/integracion.schem) y [sus coordenadas](chips/CTRL/pines.json). Las tres ramas de reloj tardan 25 ticks desde CLK y el período es 768. STATE requiere 24 ticks estables a cada lado del flanco. Medir otra vez con las cargas reales de MAP y RF. OP es común a CTRL y EX. IMM conserva OP e IR manuales y el hueco de DEC sigue libre.

## Qué sigue después

| Orden del plan | Trabajo y prueba de cierre |
|---|---|
| 16 MAP | Selección de fuentes, alineación y permisos antes de truncar la dirección. |
| 17 ROM, 18 RAM | Selección entre bancos, cruces de último a primer dato, escrituras por byte y retorno de cargas hasta RF. |
| 19 TILE, 20 VIDEO, 21 PAD, 22 DEBUG | Probar dos paneles juntos, luego el framebuffer de 64 × 32. Conectar las ocho entradas y los mandos de paso, marcha y diagnóstico. |
| Ensamblado y regresión | Cerrar primero RF → EX → STATE → RF. Con reloj, control y ROM, ejecutar `pruebas/diagnostico.bin`: x1=42, PC=4, parada en EBREAK con CAUSE=3. Incorporar RAM y periféricos, comprobar límites entre paneles, ejecutar `software/cursor.bin` y por último la gráfica en C con el perfil de memoria correspondiente. |
| Medición final | Documentar posiciones, cruces y distancias de la placa. Comprobar con el motor normal y Redpiler, medir el recorrido más lento, el período estable, instrucciones retiradas por segundo y tiempo de un cuadro. |

## Mundo y reproducción

Minecraft Java **1.20.4**, MCHPRS **0.5.2**, servidor local **127.0.0.1:25565**. LANE con RAM64 ocupa (12,0) y el controlador automático ocupa (11,0). Con EX revisión 3, CLOCK ocupa (8,0), EX manual (9,0) y STATE manual (10,0). Los contadores siguen en (7,0). Los paneles de la revisión 2 se conservan en (4,0), (5,0) y (6,0). El original sigue en (2,0) y los cruces de muestra en (3,0). Para volver a levantar el mundo después de reiniciar la máquina, ejecutar `chips/ROM256/servidor/iniciar.sh` desde la raíz. Revisar `git status` antes de operar sobre el mundo: los archivos de otras parcelas pueden contener cambios del jugador. Para repetir un pegado, elegir espacio libre.

El informe de EX contiene los comandos de generación y de prueba de las dos variantes. La regresión lógica general se ejecuta con `python3 pruebas/logica.py`. Los resultados de los esquemas físicos y los del simulador se registran por separado. [Informe de EX y acceso al panel](chips/EX/ESTADO.md)
