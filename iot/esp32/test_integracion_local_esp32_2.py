"""Prueba local de cuatro sensores y ocho LEDs del ESP32 #2.

No usa Wi-Fi ni backend. El umbral inicial de 15 cm es provisional. Cuando
una lectura es inválida, apaga los dos LEDs del espacio.
"""

import time
from machine import Pin, time_pulse_us


OCCUPIED_THRESHOLD_CM = 15.0

SER = Pin(23, Pin.OUT, value=0)
SRCLK = Pin(18, Pin.OUT, value=0)
RCLK = Pin(19, Pin.OUT, value=0)

SPACE_CONFIG = (
    ("P-07", 16, 34, 1, 0),
    ("P-08", 17, 35, 3, 2),
    ("P-09", 21, 32, 5, 4),
    ("P-10", 22, 33, 7, 6),
)

SPACES = tuple(
    {
        "code": code,
        "trig": Pin(trig_gpio, Pin.OUT, value=0),
        "echo": Pin(echo_gpio, Pin.IN),
        "red_bit": red_bit,
        "green_bit": green_bit,
    }
    for code, trig_gpio, echo_gpio, red_bit, green_bit in SPACE_CONFIG
)


def write_outputs(value):
    RCLK.value(0)
    for bit in range(7, -1, -1):
        SRCLK.value(0)
        SER.value((value >> bit) & 1)
        SRCLK.value(1)
    SRCLK.value(0)
    RCLK.value(1)
    RCLK.value(0)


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


outputs = 0
write_outputs(outputs)
print("Integración local iniciada; umbral =", OCCUPIED_THRESHOLD_CM, "cm")
try:
    while True:
        next_outputs = 0
        for space in SPACES:
            distance = measure_distance_cm(space["trig"], space["echo"])
            if distance is None:
                state = "DESCONOCIDO"
            elif distance <= OCCUPIED_THRESHOLD_CM:
                state = "OCUPADO"
                next_outputs |= 1 << space["red_bit"]
            else:
                state = "LIBRE"
                next_outputs |= 1 << space["green_bit"]
            print(space["code"], distance, state)
            time.sleep_ms(120)
        outputs = next_outputs
        write_outputs(outputs)
        print("Salidas: 0b%08d" % int(bin(outputs)[2:]))
        print("---")
        time.sleep_ms(500)
finally:
    write_outputs(0)
    print("Prueba detenida: todas las salidas apagadas")
