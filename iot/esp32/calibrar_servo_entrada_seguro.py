"""Calibrador Wi-Fi seguro y temporal para ENTRADA (GPIO18 / IR GPIO25).

No activa PWM al arrancar. Antes de ARMAR exige registrar explícitamente el
ángulo físico inicial. Cada comando mueve como máximo un grado y /liberar
desactiva PWM inmediatamente. No controla GPIO19.
"""

import gc
import socket
import time
import ujson

import network
from machine import PWM, Pin

from config import DEVICE_KEY, WIFI_PASSWORD, WIFI_SSID


SERVO_GPIO = 18
IR_GPIO = 25
IR_DETECTED_VALUE = 0
ANGULO_MINIMO = 120
ANGULO_MAXIMO = 175
PASO_MS = 25
SETTLE_MS = 300
PUERTO_HTTP = 8081
WIFI_RETRY_MS = 10_000
PWM_TIMEOUT_MS = 15_000

ir = Pin(IR_GPIO, Pin.IN)
Pin(SERVO_GPIO, Pin.OUT, value=0)
pwm = None
angulo_confirmado = None
ultimo_uso_pwm = None
ignorar_ir = False
ultimo_wifi = time.ticks_add(time.ticks_ms(), -WIFI_RETRY_MS)

wlan = network.WLAN(network.STA_IF)
wlan.active(True)


def ir_libre():
    return ir.value() != IR_DETECTED_VALUE


def mantener_wifi():
    global ultimo_wifi
    if wlan.isconnected():
        return
    ahora = time.ticks_ms()
    if time.ticks_diff(ahora, ultimo_wifi) < WIFI_RETRY_MS:
        return
    ultimo_wifi = ahora
    try:
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        print("Wi-Fi: intentando conectar")
    except OSError as error:
        print("Wi-Fi: error", error)


def liberar_pwm(motivo="solicitud manual"):
    global pwm, ultimo_uso_pwm, ignorar_ir
    if pwm is not None:
        try:
            pwm.duty_ns(0)
        except Exception:
            pass
        time.sleep_ms(25)
        pwm.deinit()
        pwm = None
    Pin(SERVO_GPIO, Pin.OUT, value=0)
    ultimo_uso_pwm = None
    ignorar_ir = False
    print("PWM ENTRADA LIBERADO:", motivo)


def aplicar_angulo(valor):
    global ultimo_uso_pwm
    pulse_us = 500 + (valor * 2000 // 180)
    pwm.duty_ns(pulse_us * 1000)
    ultimo_uso_pwm = time.ticks_ms()


def leer_peticion(cliente):
    datos = bytearray()
    limite = time.ticks_add(time.ticks_ms(), 1500)
    while b"\r\n\r\n" not in datos and time.ticks_diff(limite, time.ticks_ms()) > 0:
        bloque = cliente.recv(512)
        if not bloque:
            break
        datos.extend(bloque)
    cabecera, _, cuerpo = bytes(datos).partition(b"\r\n\r\n")
    largo = 0
    for linea in cabecera.split(b"\r\n")[1:]:
        if linea.lower().startswith(b"content-length:"):
            largo = int(linea.split(b":", 1)[1].strip())
    while len(cuerpo) < largo:
        bloque = cliente.recv(min(512, largo - len(cuerpo)))
        if not bloque:
            break
        cuerpo += bloque
    return cabecera, cuerpo[:largo]


def autorizado(cabecera):
    esperado = b"x-device-key: " + DEVICE_KEY.encode()
    return esperado.lower() in cabecera.lower()


def responder(cliente, codigo, mensaje):
    cuerpo = ujson.dumps(
        {
            "ok": codigo == 200,
            "mensaje": mensaje,
            "servo": "ENTRADA",
            "gpio": SERVO_GPIO,
            "ir_gpio": IR_GPIO,
            "ir_libre": ir_libre(),
            "angulo_confirmado": angulo_confirmado,
            "pwm_activo": pwm is not None,
        }
    )
    cuerpo_bytes = cuerpo.encode()
    cabecera = (
        "HTTP/1.1 %d OK\r\nContent-Type: application/json\r\n"
        "Content-Length: %d\r\nConnection: close\r\n\r\n%s"
        % (codigo, len(cuerpo_bytes), cuerpo)
    ).encode()
    cliente.send(cabecera)


def procesar(cliente, cabecera, cuerpo):
    global pwm, angulo_confirmado, ignorar_ir
    primera = cabecera.split(b"\r\n", 1)[0]

    if primera == b"GET /status HTTP/1.1":
        responder(cliente, 200, "estado")
        return
    if not autorizado(cabecera):
        responder(cliente, 401, "no autorizado")
        return
    if primera == b"POST /liberar HTTP/1.1":
        liberar_pwm()
        responder(cliente, 200, "PWM liberado")
        return
    if primera == b"POST /confirmar-inicial HTTP/1.1":
        if pwm is not None:
            responder(cliente, 409, "libera PWM antes de cambiar la referencia")
            return
        try:
            valor = int(ujson.loads(cuerpo or b"{}").get("angulo"))
        except Exception:
            responder(cliente, 422, "envía JSON: {\"angulo\": número}")
            return
        if valor < ANGULO_MINIMO or valor > ANGULO_MAXIMO:
            responder(cliente, 422, "ángulo fuera del rango 120-175")
            return
        angulo_confirmado = valor
        print("ENTRADA: posición inicial declarada", valor, "sin mover servo")
        responder(cliente, 200, "posición inicial registrada; todavía sin PWM")
        return
    if primera == b"POST /armar HTTP/1.1":
        if angulo_confirmado is None:
            responder(cliente, 409, "primero confirma la posición inicial")
            return
        try:
            forzar_ir = bool(ujson.loads(cuerpo or b"{}").get("forzar_ir", False))
        except Exception:
            forzar_ir = False
        if not forzar_ir and not ir_libre():
            responder(cliente, 409, "bloqueado: IR entrada detecta vehículo")
            return
        ignorar_ir = forzar_ir
        if pwm is None:
            pwm = PWM(Pin(SERVO_GPIO), freq=50)
            aplicar_angulo(angulo_confirmado)
            print("ENTRADA ARMADA en", angulo_confirmado)
        responder(cliente, 200, "PWM armado en la posición confirmada")
        return
    if primera in (b"POST /mas HTTP/1.1", b"POST /menos HTTP/1.1"):
        if pwm is None:
            responder(cliente, 409, "primero confirma posición y arma PWM")
            return
        if not ignorar_ir and not ir_libre():
            liberar_pwm("IR entrada detectó vehículo")
            responder(cliente, 409, "bloqueado por IR; PWM liberado")
            return
        delta = 1 if b"/mas" in primera else -1
        destino = angulo_confirmado + delta
        if destino < ANGULO_MINIMO or destino > ANGULO_MAXIMO:
            responder(cliente, 409, "límite seguro alcanzado")
            return
        aplicar_angulo(destino)
        time.sleep_ms(200)
        angulo_confirmado = destino
        print("ENTRADA paso de 1 grado ->", destino)
        responder(cliente, 200, "paso de 1 grado ejecutado")
        return
    if primera == b"POST /mover HTTP/1.1":
        if pwm is None:
            responder(cliente, 409, "primero confirma posición y arma PWM")
            return
        try:
            destino = int(ujson.loads(cuerpo or b"{}").get("angulo"))
        except Exception:
            responder(cliente, 422, "envía JSON: {\"angulo\": número}")
            return
        if destino < ANGULO_MINIMO or destino > ANGULO_MAXIMO:
            responder(cliente, 422, "ángulo fuera del rango 120-175")
            return
        paso = 1 if destino > angulo_confirmado else -1
        for ang in range(angulo_confirmado + paso, destino + paso, paso):
            if not ignorar_ir and not ir_libre():
                liberar_pwm("IR entrada detectó vehículo")
                responder(cliente, 409, "bloqueado por IR; PWM liberado")
                return
            aplicar_angulo(ang)
            angulo_confirmado = ang
            time.sleep_ms(PASO_MS)
        time.sleep_ms(SETTLE_MS)
        print("ENTRADA movimiento suave ->", destino)
        responder(cliente, 200, "movimiento suave completado")
        return
    responder(cliente, 404, "orden desconocida")


servidor = socket.socket()
servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
servidor.bind(("0.0.0.0", PUERTO_HTTP))
servidor.listen(1)
servidor.settimeout(0.25)

print("CALIBRADOR SEGURO ENTRADA: GPIO18 / IR25")
print("ARRANQUE PASIVO: sin PWM y sin movimientos")
print("Secuencia obligatoria: confirmar-inicial -> armar -> mas/menos -> liberar")

try:
    while True:
        mantener_wifi()
        if pwm is not None:
            if not ignorar_ir and not ir_libre():
                liberar_pwm("IR entrada detectó vehículo")
            elif time.ticks_diff(time.ticks_ms(), ultimo_uso_pwm) >= PWM_TIMEOUT_MS:
                liberar_pwm("tiempo de seguridad agotado")
        try:
            cliente, _ = servidor.accept()
        except OSError:
            continue
        try:
            cliente.settimeout(2)
            cabecera, cuerpo = leer_peticion(cliente)
            procesar(cliente, cabecera, cuerpo)
        except Exception as error:
            print("Error HTTP:", error)
        finally:
            cliente.close()
            gc.collect()
finally:
    liberar_pwm("programa detenido")
    servidor.close()
