# Orden de diseño

| Paso | Chip | Función |
|---|---|---|
| 01 | ROM256 | Banco de programa de 1 KiB |
| 02 | REG | Registro habilitado de 32 bits |
| 03 | MUX | Selector de buses |
| 04 | RAM64 | Banco de datos de 256 bytes |
| 05 | RF | Banco de registros de la CPU |
| 06 | ADD | Sumador y restador de 32 bits |
| 07 | CMP | Comparador entero |
| 08 | SHIFT | Desplazador de palabra completa |
| 09 | DEC | Decodificador RV32I |
| 10 | IMM | Generador de inmediatos |
| 11 | EX | Unidad de ejecución y próximo PC |
| 12 | STATE | Estado del camino de datos |
| 13 | CLOCK | Reloj de paso y ejecución continua |
| 14 | CTRL | Secuenciador y control de fallos |
| 15 | LANE | Adaptador de bytes de carga y escritura |
| 16 | MAP | Bus y mapa de periféricos |
| 17 | ROM | Conjunto de bancos de programa |
| 18 | RAM | Conjunto de bancos de datos |
| 19 | TILE | Módulo de pantalla de 16 × 8 píxeles |
| 20 | VIDEO | Control de pantalla y framebuffer de 64 × 32 |
| 21 | PAD | Controles de juego de ocho entradas |
| 22 | DEBUG | Panel de arranque y diagnóstico |
