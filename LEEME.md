# Computadora RISC-V de 32 bits para Minecraft

**La computadora de redstone ya ejecuta una gráfica escrita en C.** [Informe de traspaso, estado de los módulos y plan de ensamblado](ESTADO-PROYECTO.md)

**Probá la parábola en la parcela 25.** Ejecutá `chips/ROM256/servidor/iniciar.sh` desde la raíz, entrá con Java 1.20.4 a `127.0.0.1:25565` y usá `/tp 13056 79 9.5`. Mirá al sur. Ejecutá `/rp c` y esperá a que termine. Activá RUN y usá Izquierda para subir o bajar la curva. A 20.000 ticks efectivos por segundo el cambio tarda unos nueve segundos. [Programa, pruebas y mediciones](chips/GRAFICA/ESTADO.md)

[![Parábola leída de las lámparas de la parcela 25](chips/GRAFICA/visor.svg)](chips/GRAFICA/ESTADO.md)

**Mové el cursor con la CPU en la parcela 24.** Ejecutá `chips/ROM256/servidor/iniciar.sh`, entrá con Java 1.20.4 a `127.0.0.1:25565` y usá `/tp 12544 79 9.5`. Mirá al sur. El primer píxel está encendido arriba a la izquierda. Activá Izquierda y después RUN. Cada avance tarda unos tres minutos a 100 ticks por segundo. Podés acelerar solo esa parcela con `/rtps 1000` y volver con `/rtps 100`. [Placa completa, controles y pruebas](chips/SISTEMA/ESTADO.md)

**Probá la CPU con memoria.** Usá `/tp 12074.5 113 6.5` y mirá al sur y abajo. Activá RUN y apagalo en HALT. El programa escribe 42 en RAM, lo recupera y suma uno. Las lámparas DATO muestran 43. [Placa y pruebas](chips/CPU/ESTADO.md)

**Ejecutá el diagnóstico en la CPU.** Iniciá el servidor local con `chips/ROM256/servidor/iniciar.sh`. En Java 1.20.4 entrá a `127.0.0.1:25565`, usá `/tp 11562.5 17 6.5` y mirá al sur y abajo. Pulsá STEP cinco veces a intervalos de ocho segundos. ADDI escribe 42 en x1 y EBREAK detiene la CPU en PC=4. [Panel DEBUG, reinicio y pruebas de la CPU](chips/DEBUG/ESTADO.md)

**Probá el mando y la pantalla continua de 64 × 32 píxeles.** Entrá con Java 1.20.4 a `127.0.0.1:25565` y usá `/tp 9861.5 68 10.5`. Mirá al sur y hacia abajo. Activá la primera palanca de la izquierda y mirá el punto bajo RV32. Desactivala para detenerlo. [Mando de ocho entradas y pruebas con MAP](chips/PAD/ESTADO.md) · [Vista de la pantalla](chips/PAD/visor.svg) · [VIDEO y sus pines](chips/VIDEO/ESTADO.md) · [Vista de las lámparas](chips/VIDEO/visor.svg) · [Pantalla de 32 × 8](chips/TILE/ESTADO.md) · [RAM de 8 KiB y mediciones](chips/RAM/ESTADO.md) · [Plano de la placa](chips/RAM/plano.svg) · [ROM de 16 KiB y cambio de programa](chips/ROM/ESTADO.md) · [MAP y prueba de escritura en RAM](chips/MAP/ESTADO.md) · [LANE con RAM64](chips/LANE/ESTADO.md) · [CTRL con fases automáticas y diagnóstico](chips/CTRL/ESTADO.md) · [CLOCK con paso manual y marcha continua](chips/CLOCK/ESTADO.md) · [EX en 32 carriles paralelos](chips/EX/ESTADO.md) · [Antes y después](chips/EX/comparacion.png)

**Cómo continuar.** Abrí el Manual de diseño para ver el plano completo. Para cada sesión siguiente alcanzan AGENTS.md, la ficha correspondiente y el estado del chip anterior. Las fichas son briefs de ingeniería: especifican entradas, salidas, comportamiento, ensayos y conexión. Codex elige cómo construir las estructuras y puede rediseñarlas mientras respete el contrato. El tamaño de palabra es siempre de 32 bits en la CPU, la ROM de instrucciones y el bus principal.

| Archivo o carpeta | Para qué sirve |
|---|---|
| Manual-de-diseno.pdf | Documento completo con el orden, las 22 fichas, los puertos y la integración final |
| fichas/ | Una ficha Markdown por módulo; adjuntá solo la que estés trabajando |
| placa/CONTRATO.md | CPU, ISA, fases, ancho de buses, mapa de memoria y periféricos |
| placa/CONEXIONES.csv | Pin de salida, pin de entrada, ancho y condición para unir la placa |
| placa/MONTAJE.md | Cómo medir el plot, elegir variantes, unir las piezas y probar con Redpiler |
| pruebas/ | Imágenes y vectores de ROM, diagnóstico, pruebas de la CPU de referencia |
| referencia/ | Simulador lógico Python para contrastar resultados de los chips |
| software/ | Cursor en código máquina, dos gráficas en C y compilación para inicio y juegos |

**Verificación reproducible** desde la carpeta del proyecto, con Python 3.10 o posterior:
```sh
python3 pruebas/logica.py
python3 referencia/ejecutar.py software/cursor.bin --perfil inicio --ciclos 130 --teclas 1 --pantalla cursor.pbm
python3 referencia/ejecutar.py pruebas/diagnostico.bin --perfil inicio --ciclos 12 --pantalla diagnostico.pbm
```

El cursor lee TECLAS[0] y avanza por los primeros 32 píxeles. El diagnóstico contiene ADDI x1,x0,42 y EBREAK. Los comandos de esta sección usan el simulador lógico. El diagnóstico también se ejecutó en la parcela 22. La parcela 24 ejecuta el mismo cursor en redstone con el mando y los 16 paneles conectados. La parcela 25 usa `software/compilar-inicio.sh` con Clang, LLD y LLVM. El script `software/compilar.sh` conserva el perfil juegos con GCC bare metal para RV32I/ILP32.
