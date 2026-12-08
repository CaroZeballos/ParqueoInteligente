"""Prueba inicial controlada y secuencial de las barreras en ESP32 #3.

NO ejecutar ni subir hasta confirmar físicamente:
1) Alimentación adecuada de 5 V para los servomotores.
2) GND común entre la fuente de 5 V, los servos y el ESP32.
3) Brazos de las barreras libres de obstáculos.

Realiza movimientos pequeños y suaves de 15° (90° -> 75° -> 90°), primero en
ENTRADA (GPIO18) y después en SALIDA (GPIO19), leyendo también IR (GPIO25/26).
"""

import time
from machine import PWM, Pin

IR_ENTRADA = Pin(25, Pin.IN)
IR_SALIDA = Pin(26, Pin.IN)
SERVO_ENTRADA = PWM(Pin(18), freq=50)
SERVO_SALIDA = PWM(Pin(19), freq=50)

ANG_CERRADO = 90
ANG_PRUEBA_SUAVE = 75
PASO_MS = 25


def mover_suave(pwm_obj, desde, hasta):
    paso = 1 if hasta > desde else -1
    for ang in range(desde, hasta + paso, paso):
        pulso_us = 500 + (ang * 2000 // 180)
        pwm_obj.duty_ns(pulso_us * 1000)
        time.sleep_ms(PASO_MS)


try:
    print("Estado IR inicial -> ENTRADA(GPIO25):", IR_ENTRADA.value(), "SALIDA(GPIO26):", IR_SALIDA.value())

    print("1) Probando SERVO ENTRADA (GPIO18): 90 -> 75 -> 90")
    mover_suave(SERVO_ENTRADA, ANG_CERRADO, ANG_PRUEBA_SUAVE)
    time.sleep(2)
    mover_suave(SERVO_ENTRADA, ANG_PRUEBA_SUAVE, ANG_CERRADO)
    time.sleep(1)

    print("2) Probando SERVO SALIDA (GPIO19): 90 -> 75 -> 90")
    mover_suave(SERVO_SALIDA, ANG_CERRADO, ANG_PRUEBA_SUAVE)
    time.sleep(2)
    mover_suave(SERVO_SALIDA, ANG_PRUEBA_SUAVE, ANG_CERRADO)
    time.sleep(1)

    print("Prueba controlada completada sin errores.")
finally:
    SERVO_ENTRADA.deinit()
    SERVO_SALIDA.deinit()
