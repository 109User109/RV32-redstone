# 02 · Registro habilitado de 32 bits

**Módulo REG.** Dependencias: Independiente.

W=32 para datos; instanciable con otros anchos para estado. En el flanco activo, si EN=1, Q toma D. Con EN=0 conserva el valor. Q es legible durante todo el ciclo.

| Puerto | Sentido | Bits |
|---|---|---|
| D | Entrada | W |
| EN | Entrada | 1 |
| CLK | Entrada | 1 |
| Q | Salida | W |

W denota ancho parametrizable; K es el número de bits de dirección local.

## Diseño de la pieza

Diseñá primero una celda y después una fila entera con reloj y habilitación compartidos. Compará el paso de bits en dos orientaciones y buscá una cara útil para la salida.

## Conexión y compactación

Uní dos registros en cascada con reloj común. Si cambian A y B en el mismo flanco, B debe capturar el valor anterior de A. Medí el desfasaje entre el primer bit y el último.

## Prueba de aceptación

Alterná 0xAAAAAAAA y 0x55555555; cambiá D con EN=0, con reloj detenido y entre flancos. Comprobá los 32 bits y la retención tras 100 pulsos con EN=0.

## Pedido para Codex

> Diseñá un registro de 32 bits que se pueda apilar. Validá captura, retención y dos copias en cascada; documentá pines y margen de reloj.
