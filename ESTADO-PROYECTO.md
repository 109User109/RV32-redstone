# Traspaso del proyecto RV32 de redstone · 11 de diciembre de 2026

**El proyecto continúa en la ficha 12, STATE.** Las fichas 01 a 11 tienen generador, esquema integrable, pines y resultados en `chips/<ID>/`. Quedan **11 fichas de módulos (12 a 22)**, además del cableado de la placa y de sus pruebas completas. La CPU física todavía necesita estado, reloj y control para ejecutar una instrucción. La regresión de referencia pasó 231 vectores de instrucción, además de arranque, píxeles, reset y límite de ROM.

La rama del proyecto es `main`. Todos los comandos de estos informes parten del directorio que contiene `AGENTS.md`. [Repositorio de 109User109](https://github.com/109User109/RV32-redstone)

Antes de redibujar EX, ver el [prototipo de cruces bajos en la parcela (3,0)](chips/EX/cruces/LEEME.md). Permite comparar el coste de cada cruce con acercar o girar los chips. Para atribuir una reducción de tamaño o de latencia a EX hay que volver a medir la unidad completa con RF e IMM.

## Qué abrir al retomar

1. [AGENTS.md](AGENTS.md) define las entregas por módulo. [Contrato de la placa](placa/CONTRATO.md) fija la ISA RV32I, las fases, las señales activas y el mapa de direcciones.
2. [Ficha de STATE](fichas/12-STATE.md), [REG](chips/REG/ESTADO.md) y [EX](chips/EX/ESTADO.md) contienen los requisitos inmediatos y los tiempos ya medidos.
3. [CONEXIONES.csv](placa/CONEXIONES.csv) indica de dónde sale cada señal. Las coordenadas se toman de los `pines.json` de la revisión elegida. Cada índice es el número del bit, empezando en cero. [MONTAJE.md](placa/MONTAJE.md) define el orden de integración y de pruebas.

## Qué funciona hoy

| Fichas | Entrega física | Integración ya ensayada |
|---|---|---|
| 01–05 | ROM256, REG, MUX, RAM64 y RF | Pareja de ROM con lecturas de 512 direcciones, registros en cascada, selección de palabras, banco RAM con cuatro habilitaciones de byte y RF con dos lecturas simultáneas y x0 fijo. |
| 06–08 | ADD, CMP y SHIFT | Suma/resta, comparación con y sin signo, desplazamientos lógicos y aritméticos. EX usa los esquemas publicados, incluido el sumador compacto. |
| 09–10 | DEC e IMM | Se probaron DEC con el banco de registros y DEC con el generador de inmediatos en montajes separados. |
| 11 | EX, resultado Y y próxima dirección NPC | RF e IMM alimentan físicamente EX en la misma parcela. Se comprobaron los 64 bits de salida. En este montaje OP, F3, ALT, PC e IR tienen mandos de ensayo. |

Las parcelas contienen demostraciones que pueden jugarse por separado. Para ensamblar, partir de la pieza sin mandos del módulo y aplicar origen y rotación de cada instancia. En el banco de EX ya están colocados RF e IMM. Sus 96 enlaces bit a bit pueden reutilizarse. Las lámparas y palancas de `ensayo.schem`, `integracion.schem` y `laboratorio.schem` son cargas de prueba.

## Próxima sesión · STATE

- Diseñar con otro color los cinco registros de 32 bits **PC, IR, TMP, NEXT y SD**. La ficha permite repartirlos cerca de sus consumidores. El plano de EX reserva un sector frente a los tres buses PC/Y/NPC. Comprobar la altura libre en `chips/EX/pines.json → reservas` y sumar los soportes, repetidores, retornos y recorrido del reloj antes de fijar los cinco registros.
- En FETCH_EN, cargar IR_IN en IR. En EXEC_EN, capturar simultáneamente EX.Y en TMP, EX.NPC en NEXT y RF.B en SD. En RETIRE, cargar PC desde el NEXT que estaba guardado. RESET manda en el flanco y lleva PC a cero. Distribuir RF.B a EX y a STATE con aislamiento.
- Probar dos patrones seguidos, cada habilitación por separado, mantenimiento con enable bajo y RESET simultáneo a RETIRE. Después de EXEC, cambiar los operandos antes de COMMIT y verificar que TMP, NEXT y SD mantienen lo capturado. Medir el margen de captura y la diferencia de llegada del reloj entre registros.
- Usar la salida física de EX para al menos una captura. Guardar el generador, `STATE.schem`, el banco de prueba, las coordenadas y `chips/STATE/ESTADO.md`. Actualizar este traspaso después de verificar el montaje. El período definitivo requiere mediciones sobre la placa cableada.

## Qué sigue después

| Orden del plan | Trabajo y prueba de cierre |
|---|---|
| 13 CLOCK, 14 CTRL | Paso manual y continuo con una única captura por pulso. Integrar las fases FETCH, EXEC, COMMIT y HALT, las prioridades de RESET y las causas de fallo. |
| 15 LANE, 16 MAP | Extensión de signo, selección de byte/medio, máscaras de tienda, alineación y permisos antes de truncar la dirección. |
| 17 ROM, 18 RAM | Selección entre bancos, cruces de último a primer dato, escrituras por byte y retorno de cargas hasta RF. |
| 19 TILE, 20 VIDEO, 21 PAD, 22 DEBUG | Probar dos paneles juntos, luego el framebuffer de 64 × 32. Conectar las ocho entradas y los mandos de paso, marcha y diagnóstico. |
| Ensamblado y regresión | Cerrar primero RF → EX → STATE → RF. Con reloj, control y ROM, ejecutar `pruebas/diagnostico.bin`: x1=42, PC=4, parada en EBREAK con CAUSE=3. Incorporar RAM y periféricos, comprobar límites entre paneles, ejecutar `software/cursor.bin` y por último la gráfica en C con el perfil de memoria correspondiente. |
| Medición final | Documentar posiciones, cruces y distancias de la placa. Comprobar con el motor normal y Redpiler, medir el recorrido más lento, el período estable, instrucciones retiradas por segundo y tiempo de un cuadro. |

## Mundo y reproducción

Minecraft Java **1.20.4**, MCHPRS **0.5.2**, servidor local **127.0.0.1:25565**. El laboratorio EX ocupa la parcela (2,0). Para volver a levantar el mundo después de reiniciar la máquina, ejecutar `chips/ROM256/servidor/iniciar.sh` desde la raíz. Revisar `git status` antes de operar sobre el mundo: los archivos de otras parcelas pueden contener cambios del jugador. Para repetir un pegado, elegir espacio libre.

El informe de EX contiene los comandos de generación y de prueba de las dos variantes. La regresión lógica general se ejecuta con `python3 pruebas/logica.py`. Los resultados de los esquemas físicos y los del simulador se registran por separado. [Informe de EX y acceso al panel](chips/EX/ESTADO.md)
