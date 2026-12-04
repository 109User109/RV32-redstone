# 13 · Reloj de paso y ejecución continua

**Módulo CLOCK.** Dependencias: 02 como carga de ensayo.

Entrega un flanco activo por paso manual y ciclos sucesivos en RUN. STEP es un pulsador de paso por acción; la frecuencia continua es ajustable.

| Puerto | Sentido | Bits |
|---|---|---|
| RUN | Entrada | 1 |
| STEP | Entrada | 1 |
| CLK | Salida | 1 |

## Diseño de la pieza

Compará distribuciones con la carga de un banco cercano y otro lejano. Anotá ancho de pulso, diferencia entre llegadas y período mínimo. Si internamente usás dos fases, distribuí las señales necesarias como parte del reloj.

## Conexión y compactación

Cambiar RUN en reposo y conmutar entre paso y continuo debe evitar pulsos dobles. La eliminación de rebotes o el acondicionamiento depende del dispositivo elegido.

## Prueba de aceptación

Contá 20 pulsaciones individuales y observá 20 capturas. En continuo compará un contador cercano con uno lejano. Aumentá período hasta que todas las capturas sean estables.

## Pedido para Codex

> Diseñá un reloj ajustable con paso manual para depurar la CPU; documentá cuánto margen deja para el módulo más lento.
