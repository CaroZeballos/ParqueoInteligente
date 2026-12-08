from machine import Pin
from time import sleep

# Sensores infrarrojos
ir_entrada = Pin(25, Pin.IN)
ir_salida = Pin(26, Pin.IN)

print("================================")
print("   PARKEOOO - PRUEBA SENSORES")
print("================================")

while True:

    entrada = ir_entrada.value()
    salida = ir_salida.value()

    # La mayoria de sensores MH-B
    # detectan obstaculos con valor 0

    if entrada == 0:
        estado_entrada = "VEHICULO DETECTADO"
    else:
        estado_entrada = "LIBRE"

    if salida == 0:
        estado_salida = "VEHICULO DETECTADO"
    else:
        estado_salida = "LIBRE"

    print("-----------------------------")
    print("ENTRADA:", estado_entrada)
    print("SALIDA: ", estado_salida)

    sleep(0.5)