from machine import Pin, PWM
from time import sleep

servo = PWM(Pin(18), freq=50)

def mover(angulo):
    pulso = 500 + (angulo * 2000 // 180)
    servo.duty_ns(pulso * 1000)

try:
    mover(90)
    sleep(2)

    mover(75)
    sleep(2)

    mover(90)
    sleep(2)

finally:
    servo.deinit()