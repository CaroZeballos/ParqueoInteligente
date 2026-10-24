# Copia este archivo como config.py en el ESP32 y completa los valores locales.
# No subas config.py a Git.

WIFI_SSID = "REEMPLAZAR_CON_TU_WIFI"
WIFI_PASSWORD = "REEMPLAZAR_CON_TU_CLAVE_WIFI"

# Usa la IP local de la Mac. Nunca uses localhost ni 127.0.0.1 desde el ESP32.
BACKEND_URL = "http://IP_LOCAL_DE_LA_MAC:8000"

DEVICE_ID = "REEMPLAZAR_CON_DEVICE_ID"
DEVICE_KEY = "REEMPLAZAR_CON_DEVICE_KEY"

SEND_INTERVAL_MS = 3000
API_TIMEOUT_SECONDS = 2
IR_COOLDOWN_MS = 2000
IR_EVENT_RETRY_INTERVAL_MS = 3000
