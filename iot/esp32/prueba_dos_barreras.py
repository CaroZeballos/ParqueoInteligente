from machine import Pin, PWM
from time import sleep

servo = PWM(Pin(18), freq=50)

def mover(angulo):
    pulso = 500 + (angulo * 2000 // 180)
    servo.duty_ns(pulso * 1000)

try:
    print("Posicion 90")
    mover(90)
    sleep(3)

    print("Posicion 60")
    mover(60)
    sleep(3)

    print("Regresando a 90")
    mover(90)
    sleep(3)

finally:
    servo.deinit()

print("Prueba terminada")