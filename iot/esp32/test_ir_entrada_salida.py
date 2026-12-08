"""Prueba manual de los sensores infrarrojos de entrada y salida."""

import time
from machine import Pin


IR_ENTRADA = Pin(25, Pin.IN)
IR_SALIDA = Pin(26, Pin.IN)

# En los módulos MH-B normalmente 0 = detección y 1 = libre.
DETECTED_VALUE = 0


def estado(value):
    return "VEHÍCULO DETECTADO" if value == DETECTED_VALUE else "LIBRE"


entrada_anterior = None
salida_anterior = None

print("Prueba IR iniciada. Presiona Ctrl+C para detener.")

try:
    while True:
        entrada = IR_ENTRADA.value()
        salida = IR_SALIDA.value()

        cambio_entrada = entrada_anterior is not None and entrada != entrada_anterior
        cambio_salida = salida_anterior is not None and salida != salida_anterior

        print(
            "ENTRADA GPIO25: %d - %s%s"
            % (entrada, estado(entrada), " - CAMBIO" if cambio_entrada else "")
        )
        print(
            "SALIDA  GPIO26: %d - %s%s"
            % (salida, estado(salida), " - CAMBIO" if cambio_salida else "")
        )
        print("---")

        entrada_anterior = entrada
        salida_anterior = salida
        time.sleep(0.5)

except KeyboardInterrupt:
    print("Prueba IR detenida.")
