"""Cliente de referencia Parkeooo para ESP32 con MicroPython.

Preserva la lectura local y el control de LEDs aunque Wi-Fi o la API fallen.
Copiar como main.py solo después de guardar una copia del firmware funcional.
"""

import gc
import socket
import time
import ubinascii

import network
import ntptime
import urequests
from machine import Pin, time_pulse_us, unique_id

from config import (
    API_TIMEOUT_SECONDS,
    BACKEND_URL,
    DEVICE_ID,
    DEVICE_KEY,
    IR_COOLDOWN_MS,
    IR_EVENT_RETRY_INTERVAL_MS,
    SEND_INTERVAL_MS,
    WIFI_PASSWORD,
    WIFI_SSID,
)

OCCUPIED_THRESHOLD_CM = 50.0
WIFI_RETRY_INTERVAL_MS = 5000
NTP_RETRY_INTERVAL_MS = 30000

PARKING_SPACES = (
    {
        "id": 1,
        "code": "P-01",
        "trig": Pin(19, Pin.OUT),
        "echo": Pin(18, Pin.IN),
        "red": Pin(22, Pin.OUT),
        "green": Pin(21, Pin.OUT),
    },
    {
        "id": 2,
        "code": "P-02",
        "trig": Pin(16, Pin.OUT),
        "echo": Pin(17, Pin.IN),
        "red": Pin(33, Pin.OUT),
        "green": Pin(32, Pin.OUT),
    },
)

IR = Pin(34, Pin.IN)
wlan = network.WLAN(network.STA_IF)
wlan.active(True)

try:
    socket.setdefaulttimeout(API_TIMEOUT_SECONDS)
except AttributeError:
    pass

boot_id = ubinascii.hexlify(unique_id()).decode() + "-" + str(time.ticks_ms())
sequence = 0
entry_event_sequence = 0
clock_synced = False
last_wifi_attempt = time.ticks_add(time.ticks_ms(), -WIFI_RETRY_INTERVAL_MS)
last_ntp_attempt = time.ticks_add(time.ticks_ms(), -NTP_RETRY_INTERVAL_MS)
last_send = time.ticks_ms()
ir_previously_detected = IR.value() == 0
last_ir_event = time.ticks_add(time.ticks_ms(), -IR_COOLDOWN_MS)
last_ir_retry = time.ticks_add(time.ticks_ms(), -IR_EVENT_RETRY_INTERVAL_MS)
pending_entry_events = []


def measure_distance(trig, echo):
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    try:
        duration = time_pulse_us(echo, 1, 30000)
        if duration < 0:
            return None
        return round((duration * 0.0343) / 2, 2)
    except OSError:
        return None


def update_leds(space, distance_cm):
    occupied = distance_cm is not None and distance_cm < OCCUPIED_THRESHOLD_CM
    if distance_cm is None:
        space["red"].value(0)
        space["green"].value(0)
    else:
        space["red"].value(1 if occupied else 0)
        space["green"].value(0 if occupied else 1)
    return occupied


def maintain_wifi(now_ms):
    global last_wifi_attempt
    if wlan.isconnected():
        return True
    if time.ticks_diff(now_ms, last_wifi_attempt) < WIFI_RETRY_INTERVAL_MS:
        return False
    last_wifi_attempt = now_ms
    try:
        wlan.disconnect()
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
    year, month, day, hour, minute, second, _, _ = time.gmtime()
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        year, month, day, hour, minute, second
    )


def send_reading(space, distance_cm):
    global sequence
    sequence += 1
    payload = {
        "id_espacio": space["id"],
        "valor_distancia_cm": distance_cm,
        "lectura_valida": distance_cm is not None,
        "timestamp": iso_timestamp(),
        "clave_idempotencia": "%s-%d-%d" % (boot_id, space["id"], sequence),
    }
    headers = {
        "Content-Type": "application/json",
        "X-Device-ID": DEVICE_ID,
        "X-Device-Key": DEVICE_KEY,
    }
    response = None
    try:
        response = urequests.post(
            BACKEND_URL.rstrip("/") + "/api/lecturas",
            json=payload,
            headers=headers,
        )
        if response.status_code not in (200, 201):
            print("API", space["code"], response.status_code, response.text)
        else:
            print("API", space["code"], "OK")
    except Exception as error:
        print("API no disponible para", space["code"], error)
    finally:
        if response is not None:
            response.close()
        gc.collect()


def create_entry_event_payload():
    global entry_event_sequence
    entry_event_sequence += 1
    return {
        "timestamp": iso_timestamp() if clock_synced else None,
        "clave_idempotencia": "%s-entrada-%d" % (boot_id, entry_event_sequence),
    }


def send_entry_event(payload):
    headers = {
        "Content-Type": "application/json",
        "X-Device-ID": DEVICE_ID,
        "X-Device-Key": DEVICE_KEY,
    }
    response = None
    try:
        response = urequests.post(
            BACKEND_URL.rstrip("/") + "/api/eventos-entrada",
            json=payload,
            headers=headers,
        )
        if response.status_code in (200, 201):
            print("API EVENTO ENTRADA OK")
            return True
        print("API EVENTO ENTRADA", response.status_code, response.text)
    except Exception as error:
        print("API no disponible para evento de entrada", error)
    finally:
        if response is not None:
            response.close()
        gc.collect()
    return False


while True:
    global_ir_detected = IR.value() == 0
    measurements = []
    for index, space in enumerate(PARKING_SPACES):
        distance = measure_distance(space["trig"], space["echo"])
        occupied = update_leds(space, distance)
        measurements.append((space, distance))
        print(space["code"], distance, "OCUPADO" if occupied else "LIBRE" if distance is not None else "DESCONOCIDO")
        if index == 0:
            time.sleep_ms(80)

    print("IR detectado:", global_ir_detected)

    now = time.ticks_ms()
    rising_edge = global_ir_detected and not ir_previously_detected
    if rising_edge and time.ticks_diff(now, last_ir_event) >= IR_COOLDOWN_MS:
        last_ir_event = now
        if len(pending_entry_events) < 20:
            pending_entry_events.append(create_entry_event_payload())
            print("IR: nueva entrada detectada")
        else:
            print("IR: cola de eventos llena")
    ir_previously_detected = global_ir_detected

    connected = maintain_wifi(now)
    synced = maintain_clock(now) if connected else False
    if connected and synced and time.ticks_diff(now, last_send) >= SEND_INTERVAL_MS:
        last_send = now
        for space, distance in measurements:
            send_reading(space, distance)

    if (
        connected
        and pending_entry_events
        and time.ticks_diff(now, last_ir_retry) >= IR_EVENT_RETRY_INTERVAL_MS
    ):
        last_ir_retry = now
        if send_entry_event(pending_entry_events[0]):
            pending_entry_events.pop(0)

    time.sleep_ms(500)
