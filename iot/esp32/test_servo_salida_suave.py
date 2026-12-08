"""Prueba temporal en RAM únicamente del SERVO DE SALIDA (GPIO19).

Movimiento suave y controlado de 15°: 90° -> 75° -> 90°.
NO mueve GPIO18 (entrada) ni escribe en flash.
"""

import time
from machine import PWM, Pin

IR_SALIDA = Pin(26, Pin.IN)
SERVO_SALIDA = PWM(Pin(19), freq=50)

ANG_CERRADO = 90
ANG_ABIERTO_SUAVE = 75
PASO_MS = 25


def mover_suave(pwm_obj, desde, hasta):
    paso = 1 if hasta > desde else -1
    for ang in range(desde, hasta + paso, paso):
        pulso_us = 500 + (ang * 2000 // 180)
        pwm_obj.duty_ns(pulso_us * 1000)
        time.sleep_ms(PASO_MS)


try:
    print("IR SALIDA (GPIO26) inicial:", IR_SALIDA.value())
    print("Posicion inicial SALIDA (GPIO19): 90°")
    mover_suave(SERVO_SALIDA, ANG_CERRADO, ANG_CERRADO)
    time.sleep(1)

    print("Moviendo SALIDA (GPIO19): 90° -> 75°")
    mover_suave(SERVO_SALIDA, ANG_CERRADO, ANG_ABIERTO_SUAVE)
    time.sleep(2)

    print("Regresando SALIDA (GPIO19): 75° -> 90°")
    mover_suave(SERVO_SALIDA, ANG_ABIERTO_SUAVE, ANG_CERRADO)
    time.sleep(1)

    print("Prueba SERVO SALIDA (GPIO19) finalizada.")
finally:
    SERVO_SALIDA.deinit()
