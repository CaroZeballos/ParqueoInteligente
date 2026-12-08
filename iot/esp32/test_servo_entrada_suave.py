"""Prueba temporal en RAM únicamente del SERVO DE ENTRADA (GPIO18).

Movimiento suave y controlado de 15°: 90° -> 75° -> 90°.
NO mueve GPIO19 (salida) ni escribe en flash.
"""

import time
from machine import PWM, Pin

IR_ENTRADA = Pin(25, Pin.IN)
SERVO_ENTRADA = PWM(Pin(18), freq=50)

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
    print("IR ENTRADA (GPIO25) inicial:", IR_ENTRADA.value())
    print("Posicion inicial ENTRADA (GPIO18): 90°")
    mover_suave(SERVO_ENTRADA, ANG_CERRADO, ANG_CERRADO)
    time.sleep(1)

    print("Moviendo ENTRADA (GPIO18): 90° -> 75°")
    mover_suave(SERVO_ENTRADA, ANG_CERRADO, ANG_ABIERTO_SUAVE)
    time.sleep(2)

    print("Regresando ENTRADA (GPIO18): 75° -> 90°")
    mover_suave(SERVO_ENTRADA, ANG_ABIERTO_SUAVE, ANG_CERRADO)
    time.sleep(1)

    print("Prueba SERVO ENTRADA (GPIO18) finalizada.")
finally:
    SERVO_ENTRADA.deinit()
