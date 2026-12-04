# 22 · Panel de arranque y diagnóstico

**Módulo DEBUG.** Dependencias: 12, 13, 14.

Panel de operador con marcha, paso y reset. Muestra fase, HALT y causa. PC y RETIRE deben poder observarse por sonda, lámparas con página seleccionable u otro medio simple.

| Puerto | Sentido | Bits |
|---|---|---|
| PC | Entrada | 32 |
| PH | Entrada | 2 |
| HALT | Entrada | 1 |
| CAUSE | Entrada | 4 |
| RETIRE | Entrada | 1 |
| RUN | Salida | 1 |
| STEP | Salida | 1 |
| RESET | Salida | 1 |

## Diseño de la pieza

Colocá los controles cerca del borde accesible y separá sus retornos del bus de datos. Medí el costo del panel conectado respecto de su versión mínima.

## Conexión y compactación

Conectá sus salidas al reloj y al reset síncrono de los chips indicados. Para reiniciar con reloj detenido, sostené RESET y pulsá STEP una vez antes de soltarlo.

## Prueba de aceptación

Con la ROM de diagnóstico avanzá paso a paso. Tras ADDI x1,x0,42 y EBREAK, PC=4, HALT=1, CAUSE=3; inspeccioná x1=42 en el banco. Volvé al arranque con RESET.

## Pedido para Codex

> Diseñá el panel de diagnóstico para poder localizar errores sin abrir todos los módulos ni renderizar miles de cables.
