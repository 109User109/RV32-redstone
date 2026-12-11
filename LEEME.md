# Computadora RISC-V de 32 bits para Minecraft

**La ficha siguiente es 12 · STATE.** [Informe de traspaso, estado de los módulos y plan de ensamblado](ESTADO-PROYECTO.md)

**Primera tarea para Codex:** abrí esta carpeta como proyecto y pegá el siguiente pedido.

> Leé AGENTS.md y fichas/01-ROM256.md. Diseñá físicamente solo el primer banco de ROM: 256 palabras de 32 bits, con 8 bits de dirección de palabra. Elegí la geometría más compacta que puedas cablear y repetir en el plot. Usá los dos bancos de prueba, entregá el generador, la pieza .schem y los pines, y compará dos bancos conectados. Registrá dimensiones y retardo; dejá las medidas del servidor como pendientes si no podés ejecutarlo.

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
| software/ | Cursor en código máquina y ejemplo de gráfica en C para el perfil juegos |

**Verificación reproducible** desde la carpeta del proyecto, con Python 3.10 o posterior:
```sh
python3 pruebas/logica.py
python3 referencia/ejecutar.py software/cursor.bin --perfil inicio --ciclos 130 --teclas 1 --pantalla cursor.pbm
python3 referencia/ejecutar.py pruebas/diagnostico.bin --perfil inicio --ciclos 12 --pantalla diagnostico.pbm
```

El cursor lee TECLAS[0] y avanza por los primeros 32 píxeles. El diagnóstico contiene ADDI x1,x0,42 y EBREAK. Son pruebas lógicas; en un mundo se verificarán de nuevo con las piezas que diseñe Codex. El perfil juegos para la gráfica usa el script software/compilar.sh, que requiere una toolchain GCC bare metal con RV32I/ILP32.
