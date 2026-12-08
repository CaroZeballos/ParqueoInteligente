"""Calibración manual y controlada del servo de ENTRADA en GPIO18.

No usa Wi-Fi ni backend. No mueve el servo hasta que la persona escriba ARMAR.
Después acepta únicamente pasos individuales de 1 grado, cada uno autorizado
manualmente. El rango inicial 80°–100° limita el riesgo de alcanzar extremos.

Ejecutar temporalmente, nunca instalar como main.py.
"""

import time
from machine import PWM, Pin


SERVO_GPIO = 18
IR_ENTRADA = Pin(25, Pin.IN)
IR_DETECTED_VALUE = 0

ANGULO_INICIAL = 90
ANGULO_MINIMO = 80
ANGULO_MAXIMO = 100
PASO_GRADOS = 1
PAUSA_PASO_MS = 200


def aplicar_angulo(pwm, angle):
    pulse_us = 500 + (angle * 2000 // 180)
    pwm.duty_ns(pulse_us * 1000)


def ir_libre():
    return IR_ENTRADA.value() != IR_DETECTED_VALUE


pwm = None
angulo = ANGULO_INICIAL

print("CALIBRACION ENTRADA GPIO18")
print("El servo NO se movera hasta escribir ARMAR.")
print("ARMAR enviara primero el ultimo angulo comandado: 90 grados.")
print("Luego usa - para bajar 1 grado o + para subir 1 grado.")
print("Cada tecla seguida de Enter autoriza UN solo paso.")
print("Escribe SALIR o presiona Ctrl+C para liberar PWM.")

try:
    while True:
        comando = input("calibracion> ").strip().upper()

        if comando == "SALIR":
            break

        if comando == "ARMAR":
            if pwm is not None:
                print("PWM ya esta activo en", angulo, "grados")
                continue
            if not ir_libre():
                print("BLOQUEADO: IR entrada detecta un obstaculo")
                continue
            pwm = PWM(Pin(SERVO_GPIO), freq=50)
            aplicar_angulo(pwm, angulo)
            time.sleep_ms(300)
            print("PWM activo en", angulo, "grados. Observa si hubo salto.")
            continue

        if comando not in ("-", "+"):
            print("Comando valido: ARMAR, -, + o SALIR")
            continue

        if pwm is None:
            print("Primero escribe ARMAR")
            continue

        if not ir_libre():
            print("BLOQUEADO: IR entrada detecta un obstaculo")
            continue

        delta = -PASO_GRADOS if comando == "-" else PASO_GRADOS
        destino = angulo + delta
        if not ANGULO_MINIMO <= destino <= ANGULO_MAXIMO:
            print("BLOQUEADO: limite de calibracion", ANGULO_MINIMO, "a", ANGULO_MAXIMO)
            continue

        aplicar_angulo(pwm, destino)
        time.sleep_ms(PAUSA_PASO_MS)
        angulo = destino
        print("Angulo comandado:", angulo, "grados")

finally:
    if pwm is not None:
        pwm.deinit()
    print("PWM liberado. Ultimo angulo comandado:", angulo)
