/**
 * Firmware Parkeooo - ESP32 #1 (Espacios P-01 a P-06)
 *
 * Modos de compilación (configurados vía platformio.ini):
 *   PARKEOOO_MODE = 0 -> Operación local (6 HC-SR04 + 2x SN74HC595 + Serial)
 *   PARKEOOO_MODE = 1 -> Operación integrada con backend FastAPI (/api/lecturas)
 *   PARKEOOO_MODE = 2 -> Prueba progresiva 4.2: Comunicación serial
 *   PARKEOOO_MODE = 3 -> Prueba progresiva 4.3: Barrido de 16 bits SN74HC595
 *   PARKEOOO_MODE = 4 -> Prueba progresiva 4.4: Prueba individual de los 12 LEDs
 *   PARKEOOO_MODE = 5 -> Prueba progresiva 4.5: Lectura secuencial de los 6 HC-SR04
 */

#include <Arduino.h>
#include <cstdio>
#include <cstring>

#include "parkeooo_config.h"
#include "parkeooo_logic.h"

#ifndef PARKEOOO_MODE
#define PARKEOOO_MODE 0
#endif

#if PARKEOOO_MODE == 1
#include <Network.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <ctime>
#include <time.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#pragma message("ADVERTENCIA: Usando secrets.example.h; copia include/secrets.example.h a include/secrets.h")
#endif
#endif

using namespace parkeooo;

namespace {

#if PARKEOOO_MODE == 0 || PARKEOOO_MODE == 1
SpaceRuntime g_runtimes[NUM_SPACES];
uint16_t g_last_led_mask = 0xFFFFU;
#endif
#if PARKEOOO_MODE == 0 || PARKEOOO_MODE == 1 || PARKEOOO_MODE == 5
DetectionParams g_detection_params;
#endif

#if PARKEOOO_MODE == 1
unsigned long g_last_wifi_attempt_ms = 0;
unsigned long g_last_ntp_attempt_ms = 0;
unsigned long g_last_api_send_ms = 0;
bool g_ntp_synced = false;
uint32_t g_reading_sequence = 0;
char g_boot_id[32] = {0};
#endif

#if PARKEOOO_MODE != 2
void init_shift_registers() {
    pinMode(SHIFT_DATA_PIN, OUTPUT);
    pinMode(SHIFT_CLOCK_PIN, OUTPUT);
    pinMode(SHIFT_LATCH_PIN, OUTPUT);

    digitalWrite(SHIFT_DATA_PIN, LOW);
    digitalWrite(SHIFT_CLOCK_PIN, LOW);
    digitalWrite(SHIFT_LATCH_PIN, LOW);
}

void write_shift_registers(uint16_t mask) {
    // El primer byte enviado MSB-first atraviesa el Registro 1 (QH' -> SER) hasta el Registro 2.
    // El segundo byte queda almacenado en el Registro 1 (bits 0..7).
    digitalWrite(SHIFT_LATCH_PIN, LOW);
    shiftOut(SHIFT_DATA_PIN, SHIFT_CLOCK_PIN, MSBFIRST, cascade_reg2_byte(mask));
    shiftOut(SHIFT_DATA_PIN, SHIFT_CLOCK_PIN, MSBFIRST, cascade_reg1_byte(mask));
    digitalWrite(SHIFT_LATCH_PIN, HIGH);
    digitalWrite(SHIFT_LATCH_PIN, LOW);
}
#endif

#if PARKEOOO_MODE == 0 || PARKEOOO_MODE == 1 || PARKEOOO_MODE == 5
void init_ultrasonic_sensors() {
    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        pinMode(PARKING_SPACES[i].trig_gpio, OUTPUT);
        digitalWrite(PARKING_SPACES[i].trig_gpio, LOW);
        pinMode(PARKING_SPACES[i].echo_gpio, INPUT);
    }
}

bool measure_single_ping_cm(uint8_t trig_gpio, uint8_t echo_gpio, float& out_distance_cm) {
    digitalWrite(trig_gpio, LOW);
    delayMicroseconds(2);
    digitalWrite(trig_gpio, HIGH);
    delayMicroseconds(10);
    digitalWrite(trig_gpio, LOW);

    const unsigned long duration_us = pulseIn(echo_gpio, HIGH, ECHO_TIMEOUT_US);
    if (duration_us == 0) {
        return false;
    }

    const float distance_cm = (static_cast<float>(duration_us) * 0.0343f) * 0.5f;
    if (!is_distance_valid(distance_cm, g_detection_params)) {
        return false;
    }

    out_distance_cm = distance_cm;
    return true;
}

bool measure_filtered_distance_cm(uint8_t trig_gpio, uint8_t echo_gpio, float& out_distance_cm) {
    float samples[SAMPLES_PER_SENSOR] = {0.0f};
    uint8_t valid_count = 0;

    for (uint8_t s = 0; s < SAMPLES_PER_SENSOR; ++s) {
        float reading = 0.0f;
        if (measure_single_ping_cm(trig_gpio, echo_gpio, reading)) {
            samples[valid_count++] = reading;
        }
        if (s + 1 < SAMPLES_PER_SENSOR) {
            delay(INTER_SAMPLE_DELAY_MS);
        }
    }

    return median_distance(samples, valid_count, out_distance_cm);
}
#endif

#if PARKEOOO_MODE == 0 || PARKEOOO_MODE == 1
void print_serial_report() {
    const uint8_t free_count = count_available_spaces(g_runtimes);
    const uint8_t occupied_count = count_occupied_spaces(g_runtimes);
    const uint8_t no_reading_count = count_no_reading_spaces(g_runtimes);

    Serial.println(F("================================================"));
    Serial.printf("PARKEOOO (P-01..P-06) | Umbral: %.1f cm (hist: %.1f cm)\n",
                  g_detection_params.occupied_threshold_cm,
                  g_detection_params.hysteresis_cm);

    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        const SpaceRuntime& rt = g_runtimes[i];
        if (rt.has_valid_reading) {
            Serial.printf("  %s | %6.1f cm | %-11s\n",
                          PARKING_SPACES[i].code,
                          rt.last_valid_distance_cm,
                          state_to_string(rt.state));
        } else {
            Serial.printf("  %s |    ---    | %-11s\n",
                          PARKING_SPACES[i].code,
                          state_to_string(rt.state));
        }
    }

    Serial.printf("Disponibles: %u/%u | Ocupados: %u | Sin lectura: %u\n",
                  static_cast<unsigned>(free_count),
                  static_cast<unsigned>(NUM_SPACES),
                  static_cast<unsigned>(occupied_count),
                  static_cast<unsigned>(no_reading_count));
}

void run_measurement_cycle() {
    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        float distance_cm = 0.0f;
        const bool valid = measure_filtered_distance_cm(
            PARKING_SPACES[i].trig_gpio,
            PARKING_SPACES[i].echo_gpio,
            distance_cm);

        update_space_state(g_runtimes[i], valid, distance_cm, g_detection_params);

        // Pausa entre sensores para evitar ecos residuales cruzados (crosstalk acústico).
        delay(INTER_SENSOR_DELAY_MS);
    }

    const uint16_t mask = build_led_mask(PARKING_SPACES, g_runtimes);
    if (mask != g_last_led_mask) {
        write_shift_registers(mask);
        g_last_led_mask = mask;
    }

    print_serial_report();
}
#endif

#if PARKEOOO_MODE == 1
void init_boot_id() {
    const uint64_t chip_mac = ESP.getEfuseMac();
    std::snprintf(g_boot_id,
                  sizeof(g_boot_id),
                  "%08lx-%lu",
                  static_cast<unsigned long>(chip_mac & 0xFFFFFFFFULL),
                  static_cast<unsigned long>(millis()));
}

bool maintain_wifi(unsigned long now_ms) {
    if (WiFi.status() == WL_CONNECTED) {
        return true;
    }
    if (now_ms - g_last_wifi_attempt_ms < WIFI_RETRY_INTERVAL_MS) {
        return false;
    }
    g_last_wifi_attempt_ms = now_ms;
    Serial.println(F("[Wi-Fi] Conectando..."));
    WiFi.mode(WIFI_STA);
    WiFi.begin(PARKEOOO_WIFI_SSID, PARKEOOO_WIFI_PASSWORD);
    return false;
}

bool maintain_ntp(unsigned long now_ms) {
    if (WiFi.status() != WL_CONNECTED) {
        return false;
    }
    if (g_ntp_synced) {
        return true;
    }
    if (now_ms - g_last_ntp_attempt_ms < NTP_SYNC_RETRY_MS) {
        return false;
    }
    g_last_ntp_attempt_ms = now_ms;
    configTime(0, 0, "pool.ntp.org", "time.nist.gov");

    time_t now_epoch = 0;
    time(&now_epoch);
    if (now_epoch > 1700000000L) {
        g_ntp_synced = true;
        Serial.println(F("[NTP] Reloj UTC sincronizado"));
    } else {
        Serial.println(F("[NTP] Esperando sincronizacion..."));
    }
    return g_ntp_synced;
}

bool format_utc_iso8601(char* out_buf, size_t out_size) {
    time_t now_epoch = 0;
    time(&now_epoch);
    if (now_epoch <= 1700000000L) {
        return false;
    }
    struct tm utc_tm{};
    gmtime_r(&now_epoch, &utc_tm);
    const size_t n = std::strftime(out_buf, out_size, "%Y-%m-%dT%H:%M:%SZ", &utc_tm);
    return n > 0;
}

void send_all_readings_to_api() {
    char timestamp[32] = {0};
    if (!format_utc_iso8601(timestamp, sizeof(timestamp))) {
        Serial.println(F("[API] Timestamp NTP aun no disponible; se omite envio"));
        return;
    }

    char url[160] = {0};
    std::snprintf(url, sizeof(url), "%s/api/lecturas", PARKEOOO_BACKEND_URL);

    HTTPClient http;
    http.setTimeout(API_TIMEOUT_MS);

    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        g_reading_sequence++;

        char idempotency_key[96] = {0};
        std::snprintf(idempotency_key,
                      sizeof(idempotency_key),
                      "%s-%u-%lu",
                      g_boot_id,
                      static_cast<unsigned>(PARKING_SPACES[i].backend_id),
                      static_cast<unsigned long>(g_reading_sequence));

        char payload[224] = {0};
        const SpaceRuntime& rt = g_runtimes[i];
        const size_t len = format_reading_json(
            payload,
            sizeof(payload),
            PARKING_SPACES[i].backend_id,
            rt.has_valid_reading,
            rt.last_valid_distance_cm,
            timestamp,
            idempotency_key);

        if (len == 0) {
            continue;
        }

        if (!http.begin(url)) {
            Serial.printf("[API] Error iniciando HTTP para %s\n", PARKING_SPACES[i].code);
            continue;
        }
        http.addHeader("Content-Type", "application/json");
        http.addHeader("X-Device-ID", PARKEOOO_DEVICE_ID);
        http.addHeader("X-Device-Key", PARKEOOO_DEVICE_KEY);

        const int code = http.POST(reinterpret_cast<uint8_t*>(payload), len);
        if (code == 200 || code == 201) {
            Serial.printf("[API] %s -> OK (%d)\n", PARKING_SPACES[i].code, code);
        } else {
            Serial.printf("[API] %s -> Error HTTP %d\n", PARKING_SPACES[i].code, code);
        }
        http.end();
    }
}
#endif

#if PARKEOOO_MODE == 2
void run_serial_test_loop() {
    static uint32_t counter = 0;
    counter++;
    Serial.printf("[TEST SERIAL #%lu] ESP32 activo. Uptime: %lu ms\n",
                  static_cast<unsigned long>(counter),
                  millis());
    delay(1000);
}
#endif

#if PARKEOOO_MODE == 3
void run_shift_register_test_loop() {
    Serial.println(F("[TEST 74HC595] Barrido bit 0..15 (Reg1 Q0..Q7, luego Reg2 Q0..Q7)"));
    for (uint8_t bit = 0; bit < 16; ++bit) {
        const uint8_t reg = (bit < 8) ? 1 : 2;
        const uint8_t q = bit % 8;
        const uint16_t mask = static_cast<uint16_t>(1U << bit);
        Serial.printf("  Bit %2u -> Registro %u Q%u (mask=0x%04X)\n",
                      static_cast<unsigned>(bit),
                      static_cast<unsigned>(reg),
                      static_cast<unsigned>(q),
                      static_cast<unsigned>(mask));
        write_shift_registers(mask);
        delay(800);
    }
    Serial.println(F("  Encendiendo solo Registro 1 completo (0x00FF)"));
    write_shift_registers(0x00FFU);
    delay(1000);

    Serial.println(F("  Encendiendo solo Registro 2 completo (0xFF00)"));
    write_shift_registers(0xFF00U);
    delay(1000);

    write_shift_registers(0x0000U);
    Serial.println(F("  Todas las salidas apagadas (0x0000)"));
    delay(1000);
}
#endif

#if PARKEOOO_MODE == 4
void run_led_test_loop() {
    Serial.println(F("[TEST LEDs] Encendido individual de los 12 LEDs"));
    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        const uint16_t red_mask = static_cast<uint16_t>(1U << PARKING_SPACES[i].red_bit);
        Serial.printf("  %s ROJO  (bit %u, Reg %u Q%u)\n",
                      PARKING_SPACES[i].code,
                      static_cast<unsigned>(PARKING_SPACES[i].red_bit),
                      (PARKING_SPACES[i].red_bit < 8) ? 1U : 2U,
                      static_cast<unsigned>(PARKING_SPACES[i].red_bit % 8));
        write_shift_registers(red_mask);
        delay(1000);

        const uint16_t green_mask = static_cast<uint16_t>(1U << PARKING_SPACES[i].green_bit);
        Serial.printf("  %s VERDE (bit %u, Reg %u Q%u)\n",
                      PARKING_SPACES[i].code,
                      static_cast<unsigned>(PARKING_SPACES[i].green_bit),
                      (PARKING_SPACES[i].green_bit < 8) ? 1U : 2U,
                      static_cast<unsigned>(PARKING_SPACES[i].green_bit % 8));
        write_shift_registers(green_mask);
        delay(1000);
    }
    write_shift_registers(0x0000U);
    Serial.println(F("  LEDs apagados"));
    delay(1000);
}
#endif

#if PARKEOOO_MODE == 5
void run_sensor_test_loop() {
    Serial.println(F("[TEST HC-SR04] Lectura secuencial P-01..P-06"));
    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        float dist = 0.0f;
        const bool ok = measure_filtered_distance_cm(
            PARKING_SPACES[i].trig_gpio,
            PARKING_SPACES[i].echo_gpio,
            dist);
        if (ok) {
            Serial.printf("  %s (TRIG=%u, ECHO=%u) -> %.1f cm\n",
                          PARKING_SPACES[i].code,
                          static_cast<unsigned>(PARKING_SPACES[i].trig_gpio),
                          static_cast<unsigned>(PARKING_SPACES[i].echo_gpio),
                          dist);
        } else {
            Serial.printf("  %s (TRIG=%u, ECHO=%u) -> SIN LECTURA\n",
                          PARKING_SPACES[i].code,
                          static_cast<unsigned>(PARKING_SPACES[i].trig_gpio),
                          static_cast<unsigned>(PARKING_SPACES[i].echo_gpio));
        }
        delay(INTER_SENSOR_DELAY_MS);
    }
    Serial.println(F("---"));
    delay(500);
}
#endif

}  // namespace

void setup() {
    Serial.begin(115200);
    delay(300);
    Serial.println();
    Serial.printf("Parkeooo ESP32 #1 iniciado (PARKEOOO_MODE=%d)\n", PARKEOOO_MODE);

#if PARKEOOO_MODE != 2
    init_shift_registers();
    write_shift_registers(0x0000U);
#endif

#if PARKEOOO_MODE == 0 || PARKEOOO_MODE == 1 || PARKEOOO_MODE == 5
    init_ultrasonic_sensors();
#endif

#if PARKEOOO_MODE == 1
    init_boot_id();
    g_last_wifi_attempt_ms = millis() - WIFI_RETRY_INTERVAL_MS;
    g_last_ntp_attempt_ms = millis() - NTP_SYNC_RETRY_MS;
    g_last_api_send_ms = millis();
#endif
}

void loop() {
#if PARKEOOO_MODE == 0
    run_measurement_cycle();
    delay(LOOP_CYCLE_DELAY_MS);
#elif PARKEOOO_MODE == 1
    // Prioridad 1: Medición local y LEDs SIEMPRE funcionan, con o sin red.
    run_measurement_cycle();

    // Prioridad 2: Sincronización no bloqueante con FastAPI.
    const unsigned long now_ms = millis();
    const bool wifi_ok = maintain_wifi(now_ms);
    const bool ntp_ok = wifi_ok && maintain_ntp(now_ms);
    if (wifi_ok && ntp_ok && (now_ms - g_last_api_send_ms >= API_SEND_INTERVAL_MS)) {
        g_last_api_send_ms = now_ms;
        send_all_readings_to_api();
    }
    delay(LOOP_CYCLE_DELAY_MS);
#elif PARKEOOO_MODE == 2
    run_serial_test_loop();
#elif PARKEOOO_MODE == 3
    run_shift_register_test_loop();
#elif PARKEOOO_MODE == 4
    run_led_test_loop();
#elif PARKEOOO_MODE == 5
    run_sensor_test_loop();
#else
#error "PARKEOOO_MODE invalido (valores validos: 0..5)"
#endif
}
