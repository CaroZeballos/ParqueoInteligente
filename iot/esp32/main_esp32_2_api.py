"""Cliente Parkeooo para ESP32 #2 (5 espacios funcionales P-06 a P-10) en MicroPython.

Preserva los GPIO probados en test_integracion_local_esp32_2.py:
- HC-SR04: P-06(25,27), P-07(16,34), P-08(17,35), P-09(21,32), P-10(22,33)
- SN74HC595: SER=23, SRCLK=18, RCLK=19 (umbral base = 15.0 cm)
- LED directos P-06: rojo=GPIO14, verde=GPIO26

Incluye filtrado por mediana de 3 lecturas, histéresis (1.5 cm), confirmación
consecutiva anti-rebote, reporte de SIN LECTURA (nunca asume LIBRE) y envío
resiliente a POST /api/lecturas.
"""

import gc
import os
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
    SEND_INTERVAL_MS,
    WIFI_PASSWORD,
    WIFI_SSID,
)

OCCUPIED_THRESHOLD_CM = 15.0
HYSTERESIS_CM = 1.5
CONFIRM_CYCLES = 2
SAMPLES_PER_SENSOR = 3
WIFI_RETRY_INTERVAL_MS = 15000
NTP_RETRY_INTERVAL_MS = 30000

SER = Pin(23, Pin.OUT, value=0)
SRCLK = Pin(18, Pin.OUT, value=0)
RCLK = Pin(19, Pin.OUT, value=0)
P06_RED = Pin(14, Pin.OUT, value=1)
P06_GREEN = Pin(26, Pin.OUT, value=1)

SPACE_CONFIG = (
    (6, "P-06", 25, 27, None, None),
    (7, "P-07", 16, 34, 1, 0),
    (8, "P-08", 17, 35, 3, 2),
    (9, "P-09", 21, 32, 5, 4),
    (10, "P-10", 22, 33, 7, 6),
)

SPACES = tuple(
    {
        "id": space_id,
        "code": code,
        "trig": Pin(trig_gpio, Pin.OUT, value=0),
        "echo": Pin(echo_gpio, Pin.IN),
        "red_bit": red_bit,
        "green_bit": green_bit,
        "state": "SIN LECTURA",
        "occupied_streak": 0,
        "free_streak": 0,
        "invalid_streak": 0,
        "last_distance": None,
    }
    for space_id, code, trig_gpio, echo_gpio, red_bit, green_bit in SPACE_CONFIG
)

wlan = network.WLAN(network.STA_IF)
wlan.active(True)

try:
    socket.setdefaulttimeout(API_TIMEOUT_SECONDS)
except AttributeError:
    pass

boot_id = ubinascii.hexlify(unique_id()).decode() + "-" + ubinascii.hexlify(os.urandom(4)).decode()
sequence = 0
clock_synced = False
last_wifi_attempt = time.ticks_add(time.ticks_ms(), -WIFI_RETRY_INTERVAL_MS)
last_ntp_attempt = time.ticks_add(time.ticks_ms(), -NTP_RETRY_INTERVAL_MS)
last_send = time.ticks_ms()


def write_outputs(value):
    RCLK.value(0)
    for bit in range(7, -1, -1):
        SRCLK.value(0)
        SER.value((value >> bit) & 1)
        SRCLK.value(1)
    SRCLK.value(0)
    RCLK.value(1)
    RCLK.value(0)


def write_p06_leds(state):
    # Los LED de P-06 quedaron cableados como activos en nivel bajo:
    # 0 enciende y 1 apaga. Los GPIO y colores físicos no cambian.
    P06_RED.value(0 if state == "OCUPADO" else 1)
    P06_GREEN.value(0 if state == "LIBRE" else 1)


def measure_single_cm(trig, echo):
    trig.value(0)
    time.sleep_us(3)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    try:
        duration_us = time_pulse_us(echo, 1, 30000)
    except OSError:
        return None
    if duration_us < 0:
        return None
    distance_cm = duration_us * 0.0343 / 2
    if not 2 <= distance_cm <= 400:
        return None
    return round(distance_cm, 1)


def measure_filtered_cm(trig, echo):
    samples = []
    for i in range(SAMPLES_PER_SENSOR):
        d = measure_single_cm(trig, echo)
        if d is not None:
            samples.append(d)
        if i + 1 < SAMPLES_PER_SENSOR:
            time.sleep_ms(20)
    if not samples:
        return None
    samples.sort()
    return samples[len(samples) // 2]


def update_space_state(space, distance_cm):
    if distance_cm is None:
        space["occupied_streak"] = 0
        space["free_streak"] = 0
        space["invalid_streak"] += 1
        space["last_distance"] = None
        if space["invalid_streak"] >= CONFIRM_CYCLES:
            space["state"] = "SIN LECTURA"
        return

    space["invalid_streak"] = 0
    space["last_distance"] = distance_cm

    if space["state"] == "OCUPADO":
        candidate_occupied = distance_cm < (OCCUPIED_THRESHOLD_CM + HYSTERESIS_CM)
    else:
        candidate_occupied = distance_cm < OCCUPIED_THRESHOLD_CM

    if candidate_occupied:
        space["free_streak"] = 0
        space["occupied_streak"] += 1
        if space["occupied_streak"] >= CONFIRM_CYCLES:
            space["state"] = "OCUPADO"
    else:
        space["occupied_streak"] = 0
        space["free_streak"] += 1
        if space["free_streak"] >= CONFIRM_CYCLES:
            space["state"] = "LIBRE"


def maintain_wifi(now_ms):
    global last_wifi_attempt
    if wlan.isconnected():
        return True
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
    year, month, day, hour, minute, second, _, _ = time.gmtime()
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        year, month, day, hour, minute, second
    )


def send_reading(space):
    global sequence
    sequence += 1
    valid = space["state"] != "SIN LECTURA" and space["last_distance"] is not None
    payload = {
        "id_espacio": space["id"],
        "valor_distancia_cm": space["last_distance"] if valid else None,
        "lectura_valida": valid,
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


write_outputs(0)
write_p06_leds("SIN LECTURA")
try:
    while True:
        next_outputs = 0
        for space in SPACES:
            distance = measure_filtered_cm(space["trig"], space["echo"])
            update_space_state(space, distance)
            if space["code"] == "P-06":
                write_p06_leds(space["state"])
            elif space["state"] == "OCUPADO":
                next_outputs |= 1 << space["red_bit"]
            elif space["state"] == "LIBRE":
                next_outputs |= 1 << space["green_bit"]
            print(space["code"], space["last_distance"], space["state"])
            time.sleep_ms(70)

        write_outputs(next_outputs)

        now = time.ticks_ms()
        connected = maintain_wifi(now)
        synced = maintain_clock(now) if connected else False
        if connected and synced and time.ticks_diff(now, last_send) >= SEND_INTERVAL_MS:
            last_send = now
            for space in SPACES:
                send_reading(space)

        time.sleep_ms(350)
finally:
    write_outputs(0)
    write_p06_leds("SIN LECTURA")
