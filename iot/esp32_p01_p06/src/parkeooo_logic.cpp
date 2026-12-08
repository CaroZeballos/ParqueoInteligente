#include "parkeooo_logic.h"

#include <cmath>
#include <cstdio>

namespace parkeooo {

const char* state_to_string(SpaceState state) {
    switch (state) {
        case SpaceState::FREE:
            return "LIBRE";
        case SpaceState::OCCUPIED:
            return "OCUPADO";
        case SpaceState::NO_READING:
        default:
            return "SIN LECTURA";
    }
}

bool is_distance_valid(float distance_cm, const DetectionParams& params) {
    if (std::isnan(distance_cm) || std::isinf(distance_cm)) {
        return false;
    }
    return distance_cm >= params.min_valid_cm && distance_cm <= params.max_valid_cm;
}

void update_space_state(
    SpaceRuntime& runtime,
    bool valid_reading,
    float distance_cm,
    const DetectionParams& params) {
    if (!valid_reading || !is_distance_valid(distance_cm, params)) {
        runtime.has_valid_reading = false;
        runtime.occupied_streak = 0;
        runtime.free_streak = 0;
        if (runtime.invalid_streak < 255) {
            runtime.invalid_streak++;
        }
        if (runtime.invalid_streak >= params.confirm_invalid_cycles) {
            runtime.state = SpaceState::NO_READING;
        }
        return;
    }

    runtime.invalid_streak = 0;
    runtime.has_valid_reading = true;
    runtime.last_valid_distance_cm = distance_cm;

    // Histéresis:
    // - Si ya está OCUPADO, solo se considera candidato a LIBRE cuando supera umbral + histéresis.
    // - Si está LIBRE o SIN LECTURA, pasa a candidato a OCUPADO cuando está por debajo del umbral.
    bool candidate_occupied = false;
    if (runtime.state == SpaceState::OCCUPIED) {
        candidate_occupied = distance_cm < (params.occupied_threshold_cm + params.hysteresis_cm);
    } else {
        candidate_occupied = distance_cm < params.occupied_threshold_cm;
    }

    if (candidate_occupied) {
        runtime.free_streak = 0;
        if (runtime.occupied_streak < 255) {
            runtime.occupied_streak++;
        }
        if (runtime.occupied_streak >= params.confirm_cycles) {
            runtime.state = SpaceState::OCCUPIED;
        }
    } else {
        runtime.occupied_streak = 0;
        if (runtime.free_streak < 255) {
            runtime.free_streak++;
        }
        if (runtime.free_streak >= params.confirm_cycles) {
            runtime.state = SpaceState::FREE;
        }
    }
}

uint16_t build_led_mask(
    const ParkingSpaceConfig configs[NUM_SPACES],
    const SpaceRuntime runtimes[NUM_SPACES]) {
    uint16_t mask = 0;
    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        if (runtimes[i].state == SpaceState::OCCUPIED) {
            mask |= static_cast<uint16_t>(1U << configs[i].red_bit);
        } else if (runtimes[i].state == SpaceState::FREE) {
            mask |= static_cast<uint16_t>(1U << configs[i].green_bit);
        }
        // SpaceState::NO_READING deja ambos LEDs apagados (0) para distinguirlo de LIBRE/OCUPADO.
    }
    return mask;
}

uint8_t count_available_spaces(const SpaceRuntime runtimes[NUM_SPACES]) {
    uint8_t count = 0;
    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        if (runtimes[i].state == SpaceState::FREE) {
            count++;
        }
    }
    return count;
}

uint8_t count_occupied_spaces(const SpaceRuntime runtimes[NUM_SPACES]) {
    uint8_t count = 0;
    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        if (runtimes[i].state == SpaceState::OCCUPIED) {
            count++;
        }
    }
    return count;
}

uint8_t count_no_reading_spaces(const SpaceRuntime runtimes[NUM_SPACES]) {
    uint8_t count = 0;
    for (uint8_t i = 0; i < NUM_SPACES; ++i) {
        if (runtimes[i].state == SpaceState::NO_READING) {
            count++;
        }
    }
    return count;
}

bool median_distance(const float* samples, uint8_t count, float& out_median) {
    if (samples == nullptr || count == 0 || count > 9) {
        return false;
    }
    float sorted[9];
    for (uint8_t i = 0; i < count; ++i) {
        sorted[i] = samples[i];
    }
    for (uint8_t i = 1; i < count; ++i) {
        float key = sorted[i];
        int j = static_cast<int>(i) - 1;
        while (j >= 0 && sorted[j] > key) {
            sorted[j + 1] = sorted[j];
            j--;
        }
        sorted[j + 1] = key;
    }
    if (count % 2 == 1) {
        out_median = sorted[count / 2];
    } else {
        out_median = (sorted[(count / 2) - 1] + sorted[count / 2]) * 0.5f;
    }
    return true;
}

size_t format_reading_json(
    char* buffer,
    size_t buffer_size,
    uint8_t space_id,
    bool valid_reading,
    float distance_cm,
    const char* iso_timestamp,
    const char* idempotency_key) {
    if (buffer == nullptr || buffer_size == 0 || iso_timestamp == nullptr || idempotency_key == nullptr) {
        return 0;
    }

    int written = 0;
    if (valid_reading) {
        written = std::snprintf(
            buffer,
            buffer_size,
            "{\"id_espacio\":%u,\"valor_distancia_cm\":%.2f,\"lectura_valida\":true,"
            "\"timestamp\":\"%s\",\"clave_idempotencia\":\"%s\"}",
            static_cast<unsigned>(space_id),
            static_cast<double>(distance_cm),
            iso_timestamp,
            idempotency_key);
    } else {
        written = std::snprintf(
            buffer,
            buffer_size,
            "{\"id_espacio\":%u,\"valor_distancia_cm\":null,\"lectura_valida\":false,"
            "\"timestamp\":\"%s\",\"clave_idempotencia\":\"%s\"}",
            static_cast<unsigned>(space_id),
            iso_timestamp,
            idempotency_key);
    }

    if (written < 0 || static_cast<size_t>(written) >= buffer_size) {
        buffer[0] = '\0';
        return 0;
    }
    return static_cast<size_t>(written);
}

}  // namespace parkeooo
