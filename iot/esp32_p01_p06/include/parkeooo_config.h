#pragma once

#include <cstdint>

namespace parkeooo {

// Pines del ESP32 hacia los dos registros SN74HC595 en cascada
constexpr uint8_t SHIFT_DATA_PIN = 23;   // SER (Registro 1 pin 14, H37 PB1)
constexpr uint8_t SHIFT_CLOCK_PIN = 18;  // SRCLK compartido (pin 11)
constexpr uint8_t SHIFT_LATCH_PIN = 19;  // RCLK compartido (pin 12)

constexpr uint8_t NUM_SPACES = 6;

// Parámetros configurables de detección (maqueta)
constexpr float DEFAULT_OCCUPIED_THRESHOLD_CM = 10.0f;
constexpr float DEFAULT_HYSTERESIS_CM = 1.5f;
constexpr float MIN_VALID_DISTANCE_CM = 2.0f;
constexpr float MAX_VALID_DISTANCE_CM = 400.0f;

// Cantidad de ciclos consistentes necesarios para cambiar de estado (evita falsos cambios)
constexpr uint8_t CONFIRM_STATE_CYCLES = 2;
constexpr uint8_t CONFIRM_INVALID_CYCLES = 2;

// Temporización ultrasónica y de ciclo
constexpr unsigned long ECHO_TIMEOUT_US = 30000UL;
constexpr uint8_t SAMPLES_PER_SENSOR = 3;
constexpr unsigned long INTER_SAMPLE_DELAY_MS = 20UL;
constexpr unsigned long INTER_SENSOR_DELAY_MS = 65UL;
constexpr unsigned long LOOP_CYCLE_DELAY_MS = 400UL;

// Temporización de red / API FastAPI
constexpr unsigned long WIFI_RETRY_INTERVAL_MS = 5000UL;
constexpr unsigned long NTP_SYNC_RETRY_MS = 15000UL;
constexpr unsigned long API_SEND_INTERVAL_MS = 3000UL;
constexpr uint16_t API_TIMEOUT_MS = 2000;

struct ParkingSpaceConfig {
    uint8_t backend_id;  // ID en tabla espacios (1..6 para P-01..P-06)
    const char* code;    // Código legible ("P-01".."P-06")
    uint8_t trig_gpio;   // GPIO de disparo del HC-SR04
    uint8_t echo_gpio;   // GPIO de eco (con divisor de tensión 5V -> 3.3V)
    uint8_t red_bit;     // Bit en la cascada de 16 bits (0..7 = Reg1 Q0..Q7, 8..15 = Reg2 Q0..Q7)
    uint8_t green_bit;   // Bit en la cascada de 16 bits
};

// Mapeo físico documentado para P-01..P-06 y los dos SN74HC595 en cascada:
// Reg 1 (PB1 filas 35-42): Q0=G36(bit 0), Q1=D35(bit 1), Q2=D36(bit 2), Q3=D37(bit 3),
//                          Q4=D38(bit 4), Q5=D39(bit 5), Q6=D40(bit 6), Q7=D41(bit 7)
// Reg 2 (PB2 filas 25-32): Q0=G26(bit 8), Q1=D25(bit 9), Q2=D26(bit 10), Q3=D27(bit 11)
constexpr ParkingSpaceConfig PARKING_SPACES[NUM_SPACES] = {
    {1, "P-01", 16, 34, 0, 1},
    {2, "P-02", 17, 35, 2, 3},
    {3, "P-03", 21, 32, 4, 5},
    {4, "P-04", 22, 33, 6, 7},
    {5, "P-05", 25, 27, 8, 9},
    {6, "P-06", 26, 14, 10, 11},
};

}  // namespace parkeooo
