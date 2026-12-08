#pragma once

// Copia este archivo como include/secrets.h antes de compilar el entorno esp32_p01_p06_api.
// Nunca subas include/secrets.h al repositorio Git.

#define PARKEOOO_WIFI_SSID "REEMPLAZAR_CON_TU_WIFI"
#define PARKEOOO_WIFI_PASSWORD "REEMPLAZAR_CON_TU_CLAVE_WIFI"

// Usa la IP local de la Mac donde corre FastAPI (ej. ipconfig getifaddr en0).
// Nunca uses localhost ni 127.0.0.1 desde el ESP32.
#define PARKEOOO_BACKEND_URL "http://192.168.1.100:8000"

// Credenciales registradas con:
// python -m app.cli.register_device --identifier esp32-parqueos-1-6 --name "ESP32 Parqueos P-01 a P-06"
#define PARKEOOO_DEVICE_ID "esp32-parqueos-1-6"
#define PARKEOOO_DEVICE_KEY "REEMPLAZAR_CON_DEVICE_KEY"
