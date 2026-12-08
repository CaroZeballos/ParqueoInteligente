"""Prueba manual temporal de los 10 LED de P-06 a P-10.

No usa Wi-Fi, sensores, backend ni servomotores. No debe guardarse como
``main.py``. Enciende un solo LED por vez y apaga todo incluso con Ctrl+C.

P-07..P-10 usan el SN74HC595 existente. P-06 usa salidas directas únicamente
si la persona confirma físicamente que ambos LED tienen resistencia de 330 ohm.
"""

from machine import Pin


# SN74HC595 de P-07 a P-10.
SER = Pin(23, Pin.OUT, value=0)
SRCLK = Pin(18, Pin.OUT, value=0)
RCLK = Pin(19, Pin.OUT, value=0)

# LED directos de P-06. Ambos deben tener resistencia serie de 330 ohm.
P06_VERDE = Pin(26, Pin.OUT, value=0)
P06_ROJO = Pin(14, Pin.OUT, value=0)


LEDS_74HC595 = (
    ("P-07 VERDE", 0),
    ("P-07 ROJO", 1),
    ("P-08 VERDE", 2),
    ("P-08 ROJO", 3),
    ("P-09 VERDE", 4),
    ("P-09 ROJO", 5),
    ("P-10 VERDE", 6),
    ("P-10 ROJO", 7),
)


def escribir_74hc595(valor):
    """Envía un byte; bit 0 corresponde a Q0 y bit 7 a Q7."""
    RCLK.value(0)
    for bit in range(7, -1, -1):
        SRCLK.value(0)
        SER.value((valor >> bit) & 1)
        SRCLK.value(1)
    SRCLK.value(0)
    RCLK.value(1)
    RCLK.value(0)


def apagar_todos():
    escribir_74hc595(0)
    P06_VERDE.value(0)
    P06_ROJO.value(0)


def probar_bit(nombre, bit):
    input("ENTER para encender solamente %s (Q%d)..." % (nombre, bit))
    apagar_todos()
    escribir_74hc595(1 << bit)
    input("Confirma visualmente %s; ENTER para apagar..." % nombre)
    apagar_todos()


def probar_pin(nombre, pin, gpio):
    input("ENTER para encender solamente %s (GPIO%d)..." % (nombre, gpio))
    apagar_todos()
    pin.value(1)
    input("Confirma visualmente %s; ENTER para apagar..." % nombre)
    apagar_todos()


def ejecutar():
    apagar_todos()
    print("PRUEBA TEMPORAL DE 10 LED - TODOS APAGADOS")
    print("Ctrl+C detiene la prueba y apaga todas las salidas.")

    for nombre, bit in LEDS_74HC595:
        probar_bit(nombre, bit)

    confirmacion = input(
        "Escribe P06 CONECTADO solo si GPIO26/GPIO14 tienen LED con 330 ohm: "
    ).strip().upper()
    if confirmacion == "P06 CONECTADO":
        probar_pin("P-06 VERDE", P06_VERDE, 26)
        probar_pin("P-06 ROJO", P06_ROJO, 14)
    else:
        print("P-06 omitido: conexión y resistencias no confirmadas.")


try:
    ejecutar()
finally:
    apagar_todos()
    print("PRUEBA FINALIZADA - TODOS LOS LED APAGADOS")
