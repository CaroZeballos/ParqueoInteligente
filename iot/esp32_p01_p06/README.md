# Firmware ESP32 #1 (P-01 a P-06) — PlatformIO / Arduino C++

Firmware del módulo de seis parqueos (`P-01` a `P-06`) de **Parkeooo**, desarrollado con PlatformIO, Arduino Framework y C++ para coexistir con el backend FastAPI y el resto de nodos MicroPython (`iot/esp32/`).

## Revisión de seguridad eléctrica previa (OBLIGATORIO ANTES DE ENERGIZAR)

No energices el montaje sin comprobar físicamente con multímetro en continuidad/resistencia:

1. **Error crítico de cascada en PB2 (`C27 PB2` vs `H27 PB2`)**:
   - En un SN74HC595 DIP-16 instalado en `PB2` filas `25–32` (muesca hacia fila `25`, confirmado porque `LATCH 2` va a `H29` = pin 12 `RCLK` y `CLOCK 2` va a `H30` = pin 11 `SRCLK`):
     - El lado izquierdo (`A27..E27`) corresponde al **pin 3 (`Q3`, salida)**.
     - El lado derecho (`F27..J27`) corresponde al **pin 14 (`SER`, entrada serial de datos)**.
   - Si el cable de cascada desde `H42 PB1` (`QH'` del Registro 1) está conectado en `C27 PB2`, queda cortocircuitado contra `D27 PB2` (LED Verde de `P-06`) y contra la salida `Q3` del Registro 2, mientras `SER` (pin 14) queda sin señal.
   - **Corrección física requerida**: mover el extremo del cable de cascada de `C27 PB2` a la tira derecha de la fila 27 (por ejemplo **`H27 PB2`**, pin 14 `SER` del Registro 2). Dejar `D27 PB2` únicamente para el LED Verde de `P-06`.
2. **Separación de rieles 5 V y 3,3 V en PB1**:
   - El riel rojo izquierdo de `PB1` tiene **5 V (`VIN`)** para los sensores `HC-SR04`.
   - Ambos `SN74HC595` (incluido el Registro 1 en `PB1` filas `35–42`) deben alimentarse a **3,3 V** en pin 16 (`VCC`, fila `35` derecha) y pin 10 (`MR`, fila `41` derecha). Verifica con multímetro que no haya puente con el riel de 5 V.
3. **Divisores de tensión en señales `ECHO`**:
   - Verifica que los 6 pines `ECHO` (`GPIO34, 35, 32, 33, 27, 14`) reciban la señal atenuada a ~3,3 V y nunca 5 V directos.
4. **Masa común (`GND`)**:
   - Verifica continuidad entre `GND` del ESP32, `PB1`, `PB2`, `PB3`, pin 8 (`GND`) y pin 13 (`OE`) de ambos `SN74HC595`.

## Entornos de compilación y pruebas progresivas (`platformio.ini`)

| Paso | Entorno PlatformIO | Propósito |
| --- | --- | --- |
| 1 | `pio run -e test_serial` | Verifica compilación y comunicación serial a `115200` baudios sin activar hardware |
| 2 | `pio run -e test_shift_registers` | Recorre los 16 bits (`Reg1 Q0..Q7` y `Reg2 Q0..Q7`) uno por uno |
| 3 | `pio run -e test_leds` | Enciende uno a uno los 12 LEDs por nombre (`P-01 Rojo` .. `P-06 Verde`) |
| 4 | `pio run -e test_sensors` | Mide secuencialmente los 6 `HC-SR04` reportando distancia o `SIN LECTURA` |
| 5 | `pio run -e esp32_p01_p06_local` | Operación local completa (detección + histéresis + LEDs + monitor serial) |
| 6 | `pio run -e esp32_p01_p06_api` | Integración completa con Wi-Fi, NTP y `POST /api/lecturas` en FastAPI |

## Configuración para integración con FastAPI

1. Registra el dispositivo en el backend (desde `backend/`):
   ```bash
   python -m app.cli.register_device --identifier esp32-parqueos-1-6 --name "ESP32 Parqueos P-01 a P-06"
   ```
2. Copia `include/secrets.example.h` a `include/secrets.h` y completa `PARKEOOO_WIFI_SSID`, `PARKEOOO_WIFI_PASSWORD`, `PARKEOOO_BACKEND_URL` (IP local de la Mac), `PARKEOOO_DEVICE_ID` y `PARKEOOO_DEVICE_KEY`.
3. Asegúrate de tener aplicadas las migraciones de Alembic (`alembic upgrade head`) para que existan los espacios `P-01`..`P-10` con `sensor_instalado = true`.
