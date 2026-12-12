# Traspaso del proyecto RV32 de redstone · 12 de diciembre de 2026

**El proyecto continúa en la ficha 14, CTRL.** Las fichas 01 a 13 tienen generador, esquema integrable, pines y resultados en `chips/<ID>/`. Quedan **9 fichas de módulos (14 a 22)**, además del cableado de la placa y de sus pruebas completas. La CPU física todavía necesita control y conexiones de placa para ejecutar una instrucción. La regresión de referencia pasó 231 vectores de instrucción, además de arranque, píxeles, reset y límite de ROM.

La rama del proyecto es `main`. Todos los comandos de estos informes parten del directorio que contiene `AGENTS.md`. [Repositorio de 109User109](https://github.com/109User109/RV32-redstone)

**Panel con reloj en `/tp 4392 21 107`**, mirando al este y abajo. En (8,0) hay un [CLOCK](chips/CLOCK/ESTADO.md) común a RF y STATE, con EX e IMM. STEP da un paso y RUN inicia una serie. Esperá ocho segundos entre pasos. El ensayo de JAL +12 mantiene EXEC_EN y RETIRE activos juntos para comprobar que PC recibe el NEXT anterior. La demostración rápida de dos contadores está en `/tp 3700 11 127`.

**EX revisión 3** tiene 32 carriles paralelos y conserva todos los pines. Para verlos, usá `/tp 4360 65 365` y mirá al sur y abajo. [Comparación en planta y perfil](chips/EX/comparacion.png)

## Qué abrir al retomar

1. [AGENTS.md](AGENTS.md) define las entregas por módulo. [Contrato de la placa](placa/CONTRATO.md) fija la ISA RV32I, las fases, las señales activas y el mapa de direcciones.
2. [Ficha de CTRL](fichas/14-CTRL.md), [CLOCK](chips/CLOCK/ESTADO.md), [DEC](chips/DEC/ESTADO.md), [STATE](chips/STATE/ESTADO.md), [REG](chips/REG/ESTADO.md) y [EX](chips/EX/ESTADO.md) contienen los requisitos inmediatos y los tiempos ya medidos.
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

Las parcelas contienen demostraciones que pueden jugarse por separado. Para ensamblar, partir de la pieza sin mandos del módulo y aplicar origen y rotación de cada instancia. En el banco de EX ya están colocados RF e IMM. Sus 96 enlaces bit a bit pueden reutilizarse. Las lámparas y palancas de `ensayo.schem`, `integracion.schem` y `laboratorio.schem` son cargas de prueba.

## Próxima sesión · CTRL

1. Diseñar FETCH, EXEC, COMMIT y HALT con CAUSE retenida. Verificar los errores de destino, decodificación, acceso, ECALL y EBREAK. RESET debe bloquear STORE y RF_WE. Comprobar una sola retirada por instrucción válida.
2. Usar [integracion.schem](chips/CLOCK/integracion.schem) con todas las palancas apagadas. Las posiciones de los mandos y las dos cargas figuran en [pines.json](chips/CLOCK/pines.json). Reemplazar los mandos de habilitación por salidas físicas de CTRL y simular los permisos de acceso que dará MAP. Todavía hay entradas duplicadas de IR y OP. Conservar el hueco de DEC y preparar IR hacia DEC e IMM.
3. Tomar CLK de la salida de CLOCK y medir la nueva derivación. Las ramas actuales alcanzan RF y STATE en 25 ticks. Los cinco detectores de STATE responden 21 ticks después de su pin. Mantener datos y habilitaciones estables al menos 24 ticks antes y 24 después en STATE. Con 768 ticks de período se midieron 332 de margen en SLTU desde la escritura de x31. Volver a medir el camino completo al incorporar el control.
4. Repetir las [pruebas de la placa](chips/CLOCK/probar_placa.py) con el secuenciador, sobre todo RESET durante una tienda y conservación del PC causante en HALT. La prueba previa activaba las fases con mandos separados.

## Qué sigue después

| Orden del plan | Trabajo y prueba de cierre |
|---|---|
| 15 LANE, 16 MAP | Extensión de signo, selección de byte/medio, máscaras de tienda, alineación y permisos antes de truncar la dirección. |
| 17 ROM, 18 RAM | Selección entre bancos, cruces de último a primer dato, escrituras por byte y retorno de cargas hasta RF. |
| 19 TILE, 20 VIDEO, 21 PAD, 22 DEBUG | Probar dos paneles juntos, luego el framebuffer de 64 × 32. Conectar las ocho entradas y los mandos de paso, marcha y diagnóstico. |
| Ensamblado y regresión | Cerrar primero RF → EX → STATE → RF. Con reloj, control y ROM, ejecutar `pruebas/diagnostico.bin`: x1=42, PC=4, parada en EBREAK con CAUSE=3. Incorporar RAM y periféricos, comprobar límites entre paneles, ejecutar `software/cursor.bin` y por último la gráfica en C con el perfil de memoria correspondiente. |
| Medición final | Documentar posiciones, cruces y distancias de la placa. Comprobar con el motor normal y Redpiler, medir el recorrido más lento, el período estable, instrucciones retiradas por segundo y tiempo de un cuadro. |

## Mundo y reproducción

Minecraft Java **1.20.4**, MCHPRS **0.5.2**, servidor local **127.0.0.1:25565**. Con EX revisión 3, CLOCK ocupa (8,0), EX manual (9,0) y STATE manual (10,0). Los contadores siguen en (7,0). Los paneles de la revisión 2 se conservan en (4,0), (5,0) y (6,0). El original sigue en (2,0) y los cruces de muestra en (3,0). Para volver a levantar el mundo después de reiniciar la máquina, ejecutar `chips/ROM256/servidor/iniciar.sh` desde la raíz. Revisar `git status` antes de operar sobre el mundo: los archivos de otras parcelas pueden contener cambios del jugador. Para repetir un pegado, elegir espacio libre.

El informe de EX contiene los comandos de generación y de prueba de las dos variantes. La regresión lógica general se ejecuta con `python3 pruebas/logica.py`. Los resultados de los esquemas físicos y los del simulador se registran por separado. [Informe de EX y acceso al panel](chips/EX/ESTADO.md)
