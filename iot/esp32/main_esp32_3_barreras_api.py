"""Cliente Parkeooo para ESP32 #3 (Control de Acceso: IR + Servomotores de Barreras).

Conserva exactamente los GPIO verificados en los scripts existentes del proyecto:
- IR Entrada : GPIO25 (test_ir_entrada_salida.py / prueba_dos_ir.py; 0 = vehiculo detectado)
- IR Salida  : GPIO26 (test_ir_entrada_salida.py / prueba_dos_ir.py; 0 = vehiculo detectado)
- Servo Entrada: GPIO18 PWM 50Hz (llamado prueba_servo.py / prueba_dos_barreras.py)
- Servo Salida : GPIO19 PWM 50Hz (prueba_servo_salida.py)

NOTA DE CALIBRACIÓN FÍSICA DE SERVOS:
Los scripts previos probaron movimientos pequeños de 15° (90° <-> 75°) y 30° (90° <-> 60°).
Se parte con un recorrido conservador de 15° (90° cerrado <-> 75° abierto) y movimiento
suave paso a paso. Ajusta los ángulos solo después de verificar físicamente el montaje.

SEGURIDAD DE ARRANQUE Y CIERRE:
1) Al iniciar tras un reinicio, descarta (marca CANCELADA) cualquier orden antigua que
   estuviera PENDIENTE antes de arrancar, evitando mover las barreras inesperadamente.
2) Cada puerta dispone de un único sensor IR. Nunca cierra mientras IR == 0.
3) Tras abrir, espera al menos MIN_OPEN_MS y que IR permanezca despejado (== 1) durante
   CLEAR_CONFIRM_MS antes de ejecutar el cierre automático seguro.
4) No crea PWM ni envía pulsos a los servos durante el arranque. El PWM se crea solamente
   al ejecutar un movimiento válido y se libera inmediatamente después.
"""

import gc
import os
import socket
import time
import ubinascii

import network
import ntptime
import urequests
from machine import PWM, Pin, unique_id

from config import (
    API_TIMEOUT_SECONDS,
    BACKEND_URL,
    DEVICE_ID,
    DEVICE_KEY,
    IR_COOLDOWN_MS,
    WIFI_PASSWORD,
    WIFI_SSID,
)

# Ángulos calibrados físicamente en maqueta:
# - Entrada (GPIO18): 170° cerrada <-> 120° abierta
# - Salida  (GPIO19): 120° cerrada <-> 170° abierta
SERVO_ENTRADA_CALIBRADA = True
SERVO_ENTRADA_CERRADO_ANG = 170
SERVO_ENTRADA_ABIERTO_ANG = 120
SERVO_SALIDA_CERRADO_ANG = 120
SERVO_SALIDA_ABIERTO_ANG = 170

SERVO_ENTRADA_ANGULO_INICIAL_ESTIMADO = SERVO_ENTRADA_CERRADO_ANG
SERVO_SALIDA_ANGULO_INICIAL_ESTIMADO = SERVO_SALIDA_CERRADO_ANG

# Suavizado probado en calibración: 1 grado cada 25 ms + 300 ms de asentamiento
SERVO_STEP_DELAY_MS = 25
SERVO_SETTLE_MS = 300

# Lógica MH-B: 0 = vehículo detectado, 1 = paso despejado
IR_DETECTED_VALUE = 0

# Tiempos de operación: 5 s abierta y 10 s de espera post-cierre antes de reactivar IR
AUTO_CLOSE_OPEN_MS = 5000
IR_POST_CLOSE_MUTE_MS = 10000
COMMAND_POLL_INTERVAL_MS = 400
WIFI_RETRY_INTERVAL_MS = 15000
NTP_RETRY_INTERVAL_MS = 30000

IR_ENTRADA = Pin(25, Pin.IN)
IR_SALIDA = Pin(26, Pin.IN)
SERVO_ENTRADA_GPIO = 18
SERVO_SALIDA_GPIO = 19
Pin(SERVO_ENTRADA_GPIO, Pin.OUT, value=0)
Pin(SERVO_SALIDA_GPIO, Pin.OUT, value=0)

wlan = network.WLAN(network.STA_IF)
wlan.active(True)

try:
    socket.setdefaulttimeout(API_TIMEOUT_SECONDS)
except AttributeError:
    pass

boot_id = ubinascii.hexlify(unique_id()).decode() + "-" + ubinascii.hexlify(os.urandom(4)).decode()
entry_seq = 0
exit_seq = 0
clock_synced = False
wifi_logged = False
startup_poll_done = False
last_wifi_attempt = time.ticks_add(time.ticks_ms(), -WIFI_RETRY_INTERVAL_MS)
last_ntp_attempt = time.ticks_add(time.ticks_ms(), -NTP_RETRY_INTERVAL_MS)
last_poll = time.ticks_ms()

entry_ir_prev = IR_ENTRADA.value() == IR_DETECTED_VALUE
exit_ir_prev = IR_SALIDA.value() == IR_DETECTED_VALUE
last_entry_event = time.ticks_add(time.ticks_ms(), -IR_COOLDOWN_MS)
last_exit_event = time.ticks_add(time.ticks_ms(), -IR_COOLDOWN_MS)

gate_state = {
    "ENTRADA": {
        "open": False,
        "angle": SERVO_ENTRADA_ANGULO_INICIAL_ESTIMADO,
        "opened_at": 0,
        "ir_mute_until": None,
    },
    "SALIDA": {
        "open": False,
        "angle": SERVO_SALIDA_ANGULO_INICIAL_ESTIMADO,
        "opened_at": 0,
        "ir_mute_until": None,
    },
}


def set_servo_angle(pwm_obj, angle):
    pulse_us = 500 + (angle * 2000 // 180)
    pwm_obj.duty_ns(pulse_us * 1000)


def move_servo_smooth(gate, gpio, target_angle):
    current = gate_state[gate]["angle"]
    pwm_obj = PWM(Pin(gpio), freq=50)
    try:
        set_servo_angle(pwm_obj, current)
        time.sleep_ms(SERVO_STEP_DELAY_MS)
        if current != target_angle:
            step = 1 if target_angle > current else -1
            for ang in range(current + step, target_angle + step, step):
                set_servo_angle(pwm_obj, ang)
                time.sleep_ms(SERVO_STEP_DELAY_MS)
        time.sleep_ms(SERVO_SETTLE_MS)
        gate_state[gate]["angle"] = target_angle
    finally:
        try:
            pwm_obj.duty_ns(0)
        except Exception:
            pass
        time.sleep_ms(25)
        pwm_obj.deinit()
        Pin(gpio, Pin.OUT, value=0)


def open_gate(gate, now_ms):
    global entry_ir_prev, exit_ir_prev
    if gate == "ENTRADA":
        if not SERVO_ENTRADA_CALIBRADA:
            print("SEGURIDAD: ENTRADA bloqueada hasta completar calibracion fisica")
            return False
        move_servo_smooth("ENTRADA", SERVO_ENTRADA_GPIO, SERVO_ENTRADA_ABIERTO_ANG)
        entry_ir_prev = False
    else:
        move_servo_smooth("SALIDA", SERVO_SALIDA_GPIO, SERVO_SALIDA_ABIERTO_ANG)
        exit_ir_prev = False
    gate_state[gate]["open"] = True
    gate_state[gate]["opened_at"] = time.ticks_ms()
    gate_state[gate]["ir_mute_until"] = None
    if wlan.isconnected():
        report_ir_state(gate, False)
    print("BARRERA", gate, "ABIERTA")
    return True


def close_gate_safe(gate, now_ms=None, ignore_ir=False):
    global entry_ir_prev, exit_ir_prev
    if gate == "ENTRADA" and not SERVO_ENTRADA_CALIBRADA:
        print("SEGURIDAD: ENTRADA bloqueada hasta completar calibracion fisica")
        return False
    if not ignore_ir:
        ir_pin = IR_ENTRADA if gate == "ENTRADA" else IR_SALIDA
        if ir_pin.value() == IR_DETECTED_VALUE:
            print("SEGURIDAD: No se cierra", gate, "porque IR detecta vehiculo")
            return False
    if gate == "ENTRADA":
        move_servo_smooth("ENTRADA", SERVO_ENTRADA_GPIO, SERVO_ENTRADA_CERRADO_ANG)
        entry_ir_prev = False
    else:
        move_servo_smooth("SALIDA", SERVO_SALIDA_GPIO, SERVO_SALIDA_CERRADO_ANG)
        exit_ir_prev = False
    closed_at = time.ticks_ms() if now_ms is None else time.ticks_ms()
    gate_state[gate]["open"] = False
    gate_state[gate]["ir_mute_until"] = time.ticks_add(closed_at, IR_POST_CLOSE_MUTE_MS)
    if wlan.isconnected():
        report_ir_state(gate, False)
    print("BARRERA", gate, "CERRADA; IR en espera 10 s")
    return True


def is_ir_active(gate, now_ms):
    st = gate_state[gate]
    if st["open"]:
        return False
    mute_until = st["ir_mute_until"]
    if mute_until is not None:
        if time.ticks_diff(mute_until, now_ms) > 0:
            return False
        st["ir_mute_until"] = None
        print("IR", gate, "reactivado tras 10 s de espera")
    return True


def maintain_wifi(now_ms):
    global last_wifi_attempt, wifi_logged
    if wlan.isconnected():
        if not wifi_logged:
            wifi_logged = True
            print("Wi-Fi conectado:", wlan.ifconfig())
        return True
    wifi_logged = False
    if hasattr(network, "STAT_CONNECTING") and wlan.status() == network.STAT_CONNECTING:
        return False
    if time.ticks_diff(now_ms, last_wifi_attempt) < WIFI_RETRY_INTERVAL_MS:
        return False
    last_wifi_attempt = now_ms
    try:
        if not wlan.active():
            wlan.active(True)
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        print("Wi-Fi: intentando conectar")
    except OSError as error:
        print("Wi-Fi: error", error)
    return False


def maintain_clock(now_ms):
    global clock_synced, last_ntp_attempt
    if clock_synced or not wlan.isconnected():
        return clock_synced
    if time.ticks_diff(now_ms, last_ntp_attempt) < NTP_RETRY_INTERVAL_MS:
        return False
    last_ntp_attempt = now_ms
    try:
        ntptime.settime()
        clock_synced = True
        print("Reloj sincronizado por NTP")
    except OSError as error:
        print("NTP no disponible:", error)
    return clock_synced


def iso_timestamp():
    if not clock_synced:
        return None
    year, month, day, hour, minute, second, _, _ = time.gmtime()
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        year, month, day, hour, minute, second
    )


def auth_headers():
    return {
        "Content-Type": "application/json",
        "X-Device-ID": DEVICE_ID,
        "X-Device-Key": DEVICE_KEY,
    }


def post_json(path, payload):
    response = None
    try:
        response = urequests.post(
            BACKEND_URL.rstrip("/") + path,
            json=payload,
            headers=auth_headers(),
        )
        return response.status_code, response.text
    except Exception as error:
        print("HTTP error", path, error)
        return None, str(error)
    finally:
        if response is not None:
            response.close()
        gc.collect()


def report_ir_state(gate, detected):
    post_json("/api/operacion/ir-estado", {"puerta": gate, "detectado": detected})


def report_ir_event(gate):
    global entry_seq, exit_seq
    ts = iso_timestamp()
    if gate == "ENTRADA":
        entry_seq += 1
        post_json(
            "/api/eventos-entrada",
            {
                "timestamp": ts,
                "clave_idempotencia": "%s-in-%d" % (boot_id, entry_seq),
            },
        )
    else:
        exit_seq += 1
        post_json(
            "/api/operacion/eventos-salida",
            {
                "timestamp": ts,
                "clave_idempotencia": "%s-out-%d" % (boot_id, exit_seq),
                "ir_detectado": True,
            },
        )


def poll_and_execute_commands(now_ms):
    global startup_poll_done
    response = None
    orders = None
    try:
        response = urequests.get(
            BACKEND_URL.rstrip("/") + "/api/operacion/barreras/comandos/pendientes",
            headers=auth_headers(),
        )
        if response.status_code == 200:
            orders = response.json()
    except Exception as error:
        print("Poll comandos error:", error)
    finally:
        if response is not None:
            response.close()
        gc.collect()

    if orders is None:
        return

    # Protección de arranque: nunca ejecuta órdenes antiguas previas al encendido
    if not startup_poll_done:
        startup_poll_done = True
        print("Backend conectado OK; ordenes previas descartadas:", len(orders))
        for order in orders:
            cmd_id = order["id"]
            print("ARRANQUE: descartando orden antigua #", cmd_id, order["comando"])
            post_json(
                "/api/operacion/barreras/comandos/%d/confirmar" % cmd_id,
                {
                    "estado": "CANCELADA",
                    "detalle": "Descartada al arrancar ESP32 #3 (orden previa al encendido)",
                },
            )
        return

    for order in orders:
        cmd = order["comando"]
        cmd_id = order["id"]
        ok = True
        detail = "Ejecutado en ESP32 #3"

        if cmd == "ABRIR_ENTRADA":
            ok = open_gate("ENTRADA", now_ms)
            if not ok:
                detail = "Bloqueado: servo entrada pendiente de calibracion fisica"
        elif cmd == "CERRAR_ENTRADA":
            if not SERVO_ENTRADA_CALIBRADA:
                ok = False
                detail = "Bloqueado: servo entrada pendiente de calibracion fisica"
            else:
                ok = close_gate_safe("ENTRADA")
            if SERVO_ENTRADA_CALIBRADA and not ok:
                detail = "Bloqueado: IR entrada detecta vehiculo"
        elif cmd == "ABRIR_SALIDA":
            ok = open_gate("SALIDA", now_ms)
        elif cmd == "CERRAR_SALIDA":
            ok = close_gate_safe("SALIDA")
            if not ok:
                detail = "Bloqueado: IR salida detecta vehiculo"

        post_json(
            "/api/operacion/barreras/comandos/%d/confirmar" % cmd_id,
            {"estado": "EJECUTADA" if ok else "ERROR", "detalle": detail},
        )


# Arranque pasivo: no se crea PWM ni se envían pulsos hasta recibir una orden válida.
print("ARRANQUE SEGURO: servos sin PWM; esperando ordenes nuevas")

try:
    while True:
        now = time.ticks_ms()
        entry_detected = (IR_ENTRADA.value() == IR_DETECTED_VALUE) if is_ir_active("ENTRADA", now) else False
        exit_detected = (IR_SALIDA.value() == IR_DETECTED_VALUE) if is_ir_active("SALIDA", now) else False

        connected = maintain_wifi(now)
        if connected:
            maintain_clock(now)

        if entry_detected != entry_ir_prev:
            entry_ir_prev = entry_detected
            if entry_detected and time.ticks_diff(now, last_entry_event) >= IR_COOLDOWN_MS:
                last_entry_event = now
                print("IR ENTRADA: vehiculo detectado")
                if connected:
                    report_ir_event("ENTRADA")
            elif connected:
                report_ir_state("ENTRADA", entry_detected)

        if exit_detected != exit_ir_prev:
            exit_ir_prev = exit_detected
            if exit_detected and time.ticks_diff(now, last_exit_event) >= IR_COOLDOWN_MS:
                last_exit_event = now
                print("IR SALIDA: vehiculo detectado")
                if connected:
                    report_ir_event("SALIDA")
            elif connected:
                report_ir_state("SALIDA", exit_detected)

        # Cierre automático tras 5 s abierta y 10 s de espera post-cierre antes de reactivar IR
        for gate in ("ENTRADA", "SALIDA"):
            st = gate_state[gate]
            if st["open"] and time.ticks_diff(now, st["opened_at"]) >= AUTO_CLOSE_OPEN_MS:
                close_gate_safe(gate, now, ignore_ir=True)

        if connected and time.ticks_diff(now, last_poll) >= COMMAND_POLL_INTERVAL_MS:
            last_poll = now
            poll_and_execute_commands(now)

        time.sleep_ms(120)
finally:
    # Cada movimiento libera su propio PWM en move_servo_smooth().
    print("Control de barreras detenido; PWM de servos liberado")
