#pragma once

#include <cstddef>
#include <cstdint>

#include "parkeooo_config.h"

namespace parkeooo {

enum class SpaceState : uint8_t {
    NO_READING = 0,
    FREE = 1,
    OCCUPIED = 2,
};

struct SpaceRuntime {
    SpaceState state = SpaceState::NO_READING;
    float last_valid_distance_cm = 0.0f;
    bool has_valid_reading = false;
    uint8_t occupied_streak = 0;
    uint8_t free_streak = 0;
    uint8_t invalid_streak = 0;
};

struct DetectionParams {
    float occupied_threshold_cm = DEFAULT_OCCUPIED_THRESHOLD_CM;
    float hysteresis_cm = DEFAULT_HYSTERESIS_CM;
    float min_valid_cm = MIN_VALID_DISTANCE_CM;
    float max_valid_cm = MAX_VALID_DISTANCE_CM;
    uint8_t confirm_cycles = CONFIRM_STATE_CYCLES;
    uint8_t confirm_invalid_cycles = CONFIRM_INVALID_CYCLES;
};

const char* state_to_string(SpaceState state);

bool is_distance_valid(float distance_cm, const DetectionParams& params);

// Actualiza el estado de un parqueo aplicando umbral, histéresis y filtro anti-rebote.
// Una lectura inválida incrementa la racha de error y pasa a NO_READING sin asumirse LIBRE.
void update_space_state(
    SpaceRuntime& runtime,
    bool valid_reading,
    float distance_cm,
    const DetectionParams& params);

// Construye la máscara de 16 bits para la cascada:
// - bits 0..7   -> Registro 1 (Q0..Q7)
// - bits 8..15  -> Registro 2 (Q0..Q7)
uint16_t build_led_mask(
    const ParkingSpaceConfig configs[NUM_SPACES],
    const SpaceRuntime runtimes[NUM_SPACES]);

// Primer byte que se debe enviar MSB-first para que viaje al Registro 2 (bits 8..15).
inline uint8_t cascade_reg2_byte(uint16_t mask) {
    return static_cast<uint8_t>((mask >> 8) & 0xFFU);
}

// Segundo byte que se debe enviar MSB-first para que permanezca en el Registro 1 (bits 0..7).
inline uint8_t cascade_reg1_byte(uint16_t mask) {
    return static_cast<uint8_t>(mask & 0xFFU);
}

uint8_t count_available_spaces(const SpaceRuntime runtimes[NUM_SPACES]);
uint8_t count_occupied_spaces(const SpaceRuntime runtimes[NUM_SPACES]);
uint8_t count_no_reading_spaces(const SpaceRuntime runtimes[NUM_SPACES]);

// Calcula la mediana de un arreglo pequeño de lecturas válidas (ordenando en copia local).
// Retorna false si count == 0.
bool median_distance(const float* samples, uint8_t count, float& out_median);

// Formatea el JSON esperado por POST /api/lecturas del backend FastAPI.
// Retorna el número de caracteres escritos (sin contar '\0'), o 0 si el buffer es insuficiente.
size_t format_reading_json(
    char* buffer,
    size_t buffer_size,
    uint8_t space_id,
    bool valid_reading,
    float distance_cm,
    const char* iso_timestamp,
    const char* idempotency_key);

}  // namespace parkeooo
