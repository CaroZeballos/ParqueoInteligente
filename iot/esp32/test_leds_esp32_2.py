"""Prueba temporal de los ocho LEDs del lado derecho.

Ejecutar en el ESP32 #2 con MicroPython. No usa Wi-Fi ni backend y deja todas
las salidas apagadas al terminar.
"""

import time
from machine import Pin


SER = Pin(23, Pin.OUT, value=0)
SRCLK = Pin(18, Pin.OUT, value=0)
RCLK = Pin(19, Pin.OUT, value=0)

LEDS = (
    ("P-07 rojo", 0),
    ("P-07 verde", 1),
    ("P-08 rojo", 2),
    ("P-08 verde", 3),
    ("P-09 rojo", 4),
    ("P-09 verde", 5),
    ("P-10 rojo", 6),
    ("P-10 verde", 7),
)


def write_outputs(value):
    """Envía un byte al SN74HC595; el bit 0 corresponde a Q0."""
    RCLK.value(0)
    for bit in range(7, -1, -1):
        SRCLK.value(0)
        SER.value((value >> bit) & 1)
        SRCLK.value(1)
    SRCLK.value(0)
    RCLK.value(1)
    RCLK.value(0)


def run():
    print("Prueba SN74HC595: Q0 a Q7")
    write_outputs(0)
    time.sleep_ms(500)
    try:
        for label, output in LEDS:
            print("Encendido:", label, "Q%d" % output)
            write_outputs(1 << output)
            time.sleep_ms(1000)
    finally:
        write_outputs(0)
        print("Prueba terminada: todas las salidas apagadas")


run()
