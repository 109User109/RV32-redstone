# 16 · Bus y mapa de periféricos

**Módulo MAP.** Dependencias: 03, 14, 15.

ADDR=PC en FETCH y TMP en las otras fases. Decodifica rangos completos y selecciona una única fuente de lectura. FETCH_OK expresa acceso ejecutable válido. ALIGN_ERR y MAP_ERR son significativos para LOAD/STORE.

| Puerto | Sentido | Bits |
|---|---|---|
| PH | Entrada | 2 |
| PC | Entrada | 32 |
| TMP | Entrada | 32 |
| OP | Entrada | 4 |
| F3 | Entrada | 3 |
| ROM_Q | Entrada | 32 |
| RAM_Q | Entrada | 32 |
| VID_Q | Entrada | 32 |
| KEYS | Entrada | 8 |
| ADDR | Salida | 32 |
| RWORD | Salida | 32 |
| RAM_SEL | Salida | 1 |
| VID_SEL | Salida | 1 |
| FETCH_OK | Salida | 1 |
| ALIGN_ERR | Salida | 1 |
| MAP_ERR | Salida | 1 |

## Diseño de la pieza

Dimensioná los límites reales de ROM y RAM con parámetros. Leer datos de ROM es válido. Una escritura se permite solo en RAM o vídeo; teclas se lee con LW alineado en su base.

## Conexión y compactación

Primero probá fuentes ficticias con cuatro firmas. Después reemplazá de a una por región real. Separá los tramos de dirección y datos para evitar retornos eléctricos.

## Prueba de aceptación

Probá el último byte válido y el primero inválido de cada región, además de las fronteras de palabra. Una tienda a ROM produce CAUSE=7 sin alterar RAM.

## Pedido para Codex

> Diseñá el bus de memoria y E/S con los límites configurables del manual. Verificá selección y errores antes de conectar bancos.
