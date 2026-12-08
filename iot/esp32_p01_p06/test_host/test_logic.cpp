#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>

#include "parkeooo_config.h"
#include "parkeooo_logic.h"

using namespace parkeooo;

static void test_cascade_bit_mapping() {
    SpaceRuntime runtimes[NUM_SPACES];

    // Todos ocupados: P-01..P-04 -> bits 0,2,4,6 (Reg1); P-05..P-06 -> bits 8,10 (Reg2)
    for (auto& rt : runtimes) {
        rt.state = SpaceState::OCCUPIED;
    }
    const uint16_t all_red = build_led_mask(PARKING_SPACES, runtimes);
    assert(cascade_reg1_byte(all_red) == 0b01010101);  // Q0,Q2,Q4,Q6 de Reg1
    assert(cascade_reg2_byte(all_red) == 0b00000101);  // Q0,Q2 de Reg2

    // Todos libres: P-01..P-04 -> bits 1,3,5,7 (Reg1); P-05..P-06 -> bits 9,11 (Reg2)
    for (auto& rt : runtimes) {
        rt.state = SpaceState::FREE;
    }
    const uint16_t all_green = build_led_mask(PARKING_SPACES, runtimes);
    assert(cascade_reg1_byte(all_green) == 0b10101010);  // Q1,Q3,Q5,Q7 de Reg1
    assert(cascade_reg2_byte(all_green) == 0b00001010);  // Q1,Q3 de Reg2

    // Sin lectura apaga ambos LEDs de ese parqueo
    runtimes[5].state = SpaceState::NO_READING;  // P-06 sin lectura
    const uint16_t p6_off = build_led_mask(PARKING_SPACES, runtimes);
    assert(cascade_reg2_byte(p6_off) == 0b00000010);  // Solo P-05 verde (bit 9 -> Reg2 Q1)
}

static void test_hysteresis_and_debounce() {
    SpaceRuntime rt;
    DetectionParams params;  // threshold=10.0, hysteresis=1.5, confirm=2

    // 1 lectura libre no cambia aún de NO_READING
    update_space_state(rt, true, 25.0f, params);
    assert(rt.state == SpaceState::NO_READING);

    // 2da lectura libre consecutiva -> LIBRE
    update_space_state(rt, true, 25.0f, params);
    assert(rt.state == SpaceState::FREE);

    // Pico aislado < 10 cm no cambia inmediatamente a OCUPADO
    update_space_state(rt, true, 8.0f, params);
    assert(rt.state == SpaceState::FREE);

    // 2da lectura < 10 cm -> OCUPADO
    update_space_state(rt, true, 8.5f, params);
    assert(rt.state == SpaceState::OCCUPIED);

    // Variación pequeña sobre el umbral (10.5 cm < 10.0 + 1.5 cm) mantiene OCUPADO por histéresis
    update_space_state(rt, true, 10.5f, params);
    update_space_state(rt, true, 11.0f, params);
    assert(rt.state == SpaceState::OCCUPIED);

    // Superando umbral + histéresis (12.0 >= 11.5) durante 2 ciclos -> LIBRE
    update_space_state(rt, true, 12.0f, params);
    assert(rt.state == SpaceState::OCCUPIED);
    update_space_state(rt, true, 12.2f, params);
    assert(rt.state == SpaceState::FREE);
}

static void test_invalid_readings_never_become_free() {
    SpaceRuntime rt;
    DetectionParams params;

    update_space_state(rt, false, 0.0f, params);
    update_space_state(rt, false, 0.0f, params);
    assert(rt.state == SpaceState::NO_READING);

    // Distancia fuera de rango (< 2 cm o > 400 cm) también es inválida
    update_space_state(rt, true, 0.5f, params);
    update_space_state(rt, true, 450.0f, params);
    assert(rt.state == SpaceState::NO_READING);
}

static void test_median_and_json_format() {
    const float samples[3] = {15.0f, 8.2f, 9.5f};
    float med = 0.0f;
    assert(median_distance(samples, 3, med));
    assert(std::fabs(med - 9.5f) < 0.001f);

    char buf[224] = {0};
    const size_t n1 = format_reading_json(
        buf, sizeof(buf), 6, true, 9.5f, "2026-11-30T15:00:00Z", "esp32-1-6-1");
    assert(n1 > 0);
    assert(std::strcmp(
               buf,
               "{\"id_espacio\":6,\"valor_distancia_cm\":9.50,\"lectura_valida\":true,"
               "\"timestamp\":\"2026-11-30T15:00:00Z\",\"clave_idempotencia\":\"esp32-1-6-1\"}") == 0);

    const size_t n2 = format_reading_json(
        buf, sizeof(buf), 3, false, 0.0f, "2026-11-30T15:00:00Z", "esp32-1-3-2");
    assert(n2 > 0);
    assert(std::strcmp(
               buf,
               "{\"id_espacio\":3,\"valor_distancia_cm\":null,\"lectura_valida\":false,"
               "\"timestamp\":\"2026-11-30T15:00:00Z\",\"clave_idempotencia\":\"esp32-1-3-2\"}") == 0);
}

int main() {
    test_cascade_bit_mapping();
    test_hysteresis_and_debounce();
    test_invalid_readings_never_become_free();
    test_median_and_json_format();
    std::printf("OK: todas las pruebas de logica Parkeooo P-01..P-06 pasaron.\n");
    return 0;
}
