# Integración ESP32

`main_api_example.py` es un cliente de referencia para integrar el firmware MicroPython ya probado con FastAPI. No reemplaza automáticamente el `main.py` existente.

1. Conserva una copia del firmware funcional actual.
2. Copia `config.example.py` como `config.py` en el ESP32.
3. Completa Wi-Fi, URL de la Mac y credenciales del dispositivo.
4. Sube `config.py` y `main_api_example.py` con MicroPico.
5. Cuando se haya validado, copia o renombra `main_api_example.py` como `main.py`.

La URL debe usar la IP de la Mac en la red local, por ejemplo `http://IP_LOCAL_DE_LA_MAC:8000`. `localhost` y `127.0.0.1` apuntarían al propio ESP32.

En la Mac, obtén normalmente la IP Wi-Fi con `ipconfig getifaddr en0`. Inicia FastAPI con `--host 0.0.0.0` para aceptar conexiones desde el ESP32.

El control de LEDs ocurre antes de cualquier intento de red. Las operaciones HTTP tienen timeout y los errores se capturan, por lo que una caída de Wi-Fi o de FastAPI no detiene permanentemente el ciclo local.

El sensor IR se cuenta únicamente en la transición `no detectado → detectado`. Un cooldown configurable evita rebotes y los eventos pendientes se reintentan con la misma clave de idempotencia cuando la API vuelve a estar disponible.

## Nuevo montaje: ESP32 #2, lado derecho

El firmware anterior de `main_api_example.py` corresponde al montaje de P-01 y
P-02 y no debe copiarse sobre el ESP32 #2. Para validar el nuevo cableado sin
Wi-Fi ni backend se incluyen pruebas independientes:

- `test_leds_esp32_2.py`: recorre Q0–Q7 del SN74HC595 y termina apagando todo.
- `test_sensores_esp32_2.py`: mide secuencialmente P-06–P-10.
- `test_integracion_local_esp32_2.py`: combina sensores y LEDs con un umbral
  provisional configurable de 15 cm.

Estas pruebas están diseñadas para ejecución temporal. No deben renombrarse a
`main.py` hasta verificar físicamente cada salida y cada sensor.
