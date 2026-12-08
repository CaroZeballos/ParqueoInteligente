"""Calibrador Wi-Fi temporal y seguro para la barrera de ENTRADA.

No activa PWM al arrancar y no realiza movimientos automáticos. Controla solo
GPIO18. Cada orden de movimiento requiere una petición HTTP autenticada.
"""

import gc
import socket
import time

import network
import urequests
from machine import PWM, Pin

from config import BACKEND_URL, DEVICE_ID, DEVICE_KEY, WIFI_PASSWORD, WIFI_SSID


SERVO_GPIO = 18
IR_ENTRADA = Pin(25, Pin.IN)
IR_SALIDA = Pin(26, Pin.IN)
IR_DETECTED_VALUE = 0

ANGULO_INICIAL = 90
ANGULO_MINIMO = 80
ANGULO_MAXIMO = 125
PUERTO_HTTP = 8081
WIFI_RETRY_MS = 10_000
BACKEND_CHECK_MS = 30_000

pwm = None
angulo = ANGULO_INICIAL
ultimo_wifi = time.ticks_add(time.ticks_ms(), -WIFI_RETRY_MS)
ultimo_backend = time.ticks_add(time.ticks_ms(), -BACKEND_CHECK_MS)
ir_entrada_reportado = None
ir_salida_reportado = None

wlan = network.WLAN(network.STA_IF)
wlan.active(True)


def ir_libre():
    return IR_ENTRADA.value() != IR_DETECTED_VALUE


def aplicar_angulo(valor):
    pulse_us = 500 + (valor * 2000 // 180)
    pwm.duty_ns(pulse_us * 1000)


def liberar_pwm():
    global pwm
    if pwm is not None:
        pwm.deinit()
        pwm = None
    print("PWM LIBERADO")


def mantener_wifi():
    global ultimo_wifi
    if wlan.isconnected():
        return True
    ahora = time.ticks_ms()
    if time.ticks_diff(ahora, ultimo_wifi) < WIFI_RETRY_MS:
        return False
    ultimo_wifi = ahora
    try:
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        print("Wi-Fi: intentando conectar")
    except OSError as error:
        print("Wi-Fi: error", error)
    return False


def comprobar_backend():
    global ultimo_backend
    ahora = time.ticks_ms()
    if not wlan.isconnected() or time.ticks_diff(ahora, ultimo_backend) < BACKEND_CHECK_MS:
        return
    ultimo_backend = ahora
    respuesta = None
    try:
        respuesta = urequests.get(BACKEND_URL.rstrip("/") + "/api/health")
        print("Backend /api/health:", respuesta.status_code)
    except Exception as error:
        print("Backend no disponible:", error)
    finally:
        if respuesta is not None:
            respuesta.close()
        gc.collect()


def reportar_ir(puerta, detectado):
    respuesta = None
    try:
        respuesta = urequests.post(
            BACKEND_URL.rstrip("/") + "/api/operacion/ir-estado",
            json={"puerta": puerta, "detectado": detectado},
            headers={
                "Content-Type": "application/json",
                "X-Device-ID": DEVICE_ID,
                "X-Device-Key": DEVICE_KEY,
            },
        )
        if respuesta.status_code == 200:
            print("IR", puerta, "reportado:", "DETECTADO" if detectado else "LIBRE")
            return True
        print("IR", puerta, "rechazado por backend:", respuesta.status_code)
    except Exception as error:
        print("Error reportando IR", puerta, error)
    finally:
        if respuesta is not None:
            respuesta.close()
        gc.collect()
    return False


def actualizar_ir_backend():
    global ir_entrada_reportado, ir_salida_reportado
    if not wlan.isconnected():
        return
    entrada = IR_ENTRADA.value() == IR_DETECTED_VALUE
    salida = IR_SALIDA.value() == IR_DETECTED_VALUE
    if entrada != ir_entrada_reportado and reportar_ir("ENTRADA", entrada):
        ir_entrada_reportado = entrada
    if salida != ir_salida_reportado and reportar_ir("SALIDA", salida):
        ir_salida_reportado = salida


def autorizado(peticion):
    cabecera = b"x-device-key: " + DEVICE_KEY.encode()
    return cabecera.lower() in peticion.lower()


def respuesta_json(cliente, codigo, cuerpo):
    texto = (
        "{\"ok\":%s,\"mensaje\":\"%s\",\"pwm_activo\":%s,"
        "\"angulo_comandado\":%d,\"ir_libre\":%s}"
        % (
            "true" if codigo == 200 else "false",
            cuerpo,
            "true" if pwm is not None else "false",
            angulo,
            "true" if ir_libre() else "false",
        )
    )
    cliente.send(
        "HTTP/1.1 %d OK\r\nContent-Type: application/json\r\n"
        "Content-Length: %d\r\nConnection: close\r\n\r\n%s"
        % (codigo, len(texto), texto)
    )


def procesar(cliente, peticion):
    global pwm, angulo
    primera_linea = peticion.split(b"\r\n", 1)[0]

    if primera_linea == b"GET /status HTTP/1.1":
        respuesta_json(cliente, 200, "estado")
        return

    if not autorizado(peticion):
        respuesta_json(cliente, 401, "no autorizado")
        return

    if primera_linea == b"POST /liberar HTTP/1.1":
        liberar_pwm()
        respuesta_json(cliente, 200, "PWM liberado")
        return

    if primera_linea == b"POST /armar HTTP/1.1":
        if pwm is not None:
            respuesta_json(cliente, 200, "PWM ya estaba activo")
            return
        if not ir_libre():
            respuesta_json(cliente, 409, "bloqueado por IR entrada")
            return
        pwm = PWM(Pin(SERVO_GPIO), freq=50)
        aplicar_angulo(angulo)
        print("ARMAR: primer pulso comandado a", angulo, "grados")
        respuesta_json(cliente, 200, "PWM armado")
        return

    if primera_linea in (b"POST /menos HTTP/1.1", b"POST /mas HTTP/1.1"):
        if pwm is None:
            respuesta_json(cliente, 409, "primero ARMAR")
            return
        if not ir_libre():
            respuesta_json(cliente, 409, "bloqueado por IR entrada")
            return
        delta = -1 if b"/menos" in primera_linea else 1
        destino = angulo + delta
        if destino < ANGULO_MINIMO or destino > ANGULO_MAXIMO:
            respuesta_json(cliente, 409, "limite 80 a 125 grados")
            return
        aplicar_angulo(destino)
        time.sleep_ms(200)
        angulo = destino
        print("Paso autorizado; angulo comandado:", angulo)
        respuesta_json(cliente, 200, "paso ejecutado")
        return

    respuesta_json(cliente, 404, "orden desconocida")


servidor = socket.socket()
servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
servidor.bind(("0.0.0.0", PUERTO_HTTP))
servidor.listen(1)
servidor.settimeout(0.5)

print("CALIBRADOR WIFI TEMPORAL DE ENTRADA")
print("ARRANQUE SEGURO: GPIO18 sin PWM; GPIO19 sin uso")
print("No hay movimientos automaticos")

try:
    while True:
        conectado_antes = wlan.isconnected()
        if mantener_wifi() and not conectado_antes:
            print("Wi-Fi conectado:", wlan.ifconfig())
        comprobar_backend()
        actualizar_ir_backend()
        try:
            cliente, _ = servidor.accept()
        except OSError:
            continue
        try:
            cliente.settimeout(1)
            peticion = cliente.recv(1024)
            procesar(cliente, peticion)
        except Exception as error:
            print("Error HTTP:", error)
        finally:
            cliente.close()
finally:
    liberar_pwm()
    servidor.close()
