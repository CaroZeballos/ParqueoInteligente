"""Prueba temporal de los cinco HC-SR04 funcionales.

Las lecturas son secuenciales para reducir interferencias acústicas. Una
lectura inválida o un timeout se informa como DESCONOCIDO.
"""

import time
from machine import Pin, time_pulse_us


SENSOR_CONFIG = (
    ("P-06", 25, 27),
    ("P-07", 16, 34),
    ("P-08", 17, 35),
    ("P-09", 21, 32),
    ("P-10", 22, 33),
)

SENSORS = tuple(
    (code, Pin(trig_gpio, Pin.OUT, value=0), Pin(echo_gpio, Pin.IN))
    for code, trig_gpio, echo_gpio in SENSOR_CONFIG
)


def measure_distance_cm(trig, echo):
    trig.value(0)
    time.sleep_us(3)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    try:
        duration_us = time_pulse_us(echo, 1, 30000)
    except OSError:
        return None
    if duration_us < 0:
        return None
    distance_cm = duration_us * 0.0343 / 2
    if not 2 <= distance_cm <= 400:
        return None
    return round(distance_cm, 1)


print("Prueba HC-SR04 iniciada; Ctrl-C para detener")
while True:
    for code, trig, echo in SENSORS:
        distance = measure_distance_cm(trig, echo)
        if distance is None:
            print(code, "DESCONOCIDO (timeout o fuera de rango)")
        else:
            print(code, "%.1f cm" % distance)
        time.sleep_ms(120)
    print("---")
    time.sleep_ms(500)
