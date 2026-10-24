# Backend de Parkeooo

API mínima para recibir lecturas de los sensores físicos y consultar el estado de los espacios.

## Requisitos

- Python 3.11 o posterior.
- PostgreSQL 14 o posterior.

## Preparación en macOS

Desde la carpeta `backend`:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Crea una base PostgreSQL y edita `DATABASE_URL` en `.env` con el usuario, contraseña, host y base locales. No uses el valor ilustrativo de `.env.example` como contraseña real.

Aplica las migraciones:

```bash
alembic upgrade head
```

Las migraciones crean cinco espacios. P-01 y P-02 quedan marcados con sensor instalado, umbral calibrado de 50 cm y su mapeo físico de sensores y LEDs. P-03, P-04 y P-05 permanecen sin sensor y en estado físico `desconocido`.

## Ejecución

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Direcciones locales:

- API: `http://127.0.0.1:8000/api`
- Salud: `http://127.0.0.1:8000/api/health`
- OpenAPI: `http://127.0.0.1:8000/docs`

El ESP32 debe usar `http://IP_LOCAL_DE_LA_MAC:8000`; no puede usar `localhost` ni `127.0.0.1`. En macOS normalmente puedes obtener la IP Wi-Fi con:

```bash
ipconfig getifaddr en0
```

## Pruebas

```bash
pytest -q
```

Las pruebas utilizan SQLite en memoria y no modifican la base PostgreSQL de desarrollo.

## Registrar un dispositivo

La migración no crea credenciales. Para registrar el ESP32 o un puente autorizado, ejecuta:

```bash
python -m app.cli.register_device --identifier esp32-entrada --name "ESP32 de entrada"
```

La clave se solicita de forma interactiva, no se muestra y solo se almacena su hash SHA-256. El cliente debe enviar el identificador y la clave mediante `X-Device-ID` y `X-Device-Key`.

## Enviar una lectura

```bash
curl -X POST http://127.0.0.1:8000/api/lecturas \
  -H 'Content-Type: application/json' \
  -H 'X-Device-ID: esp32-entrada' \
  -H 'X-Device-Key: REEMPLAZAR_CON_LA_CLAVE_LOCAL' \
  -d '{
    "id_espacio": 1,
    "valor_distancia_cm": 42.5,
    "lectura_valida": true,
    "timestamp": "2026-10-16T10:00:00Z",
    "clave_idempotencia": "esp32-entrada-arranque1-secuencia1"
  }'
```

Para un fallo de medición se debe enviar `lectura_valida: false` y `valor_distancia_cm: null`.

## Registrar una entrada del sensor IR

```bash
curl -X POST http://127.0.0.1:8000/api/eventos-entrada \
  -H 'Content-Type: application/json' \
  -H 'X-Device-ID: esp32-entrada' \
  -H 'X-Device-Key: REEMPLAZAR_CON_LA_CLAVE_LOCAL' \
  -d '{
    "timestamp": "2026-10-16T10:00:00Z",
    "clave_idempotencia": "esp32-entrada-evento-1"
  }'
```

`timestamp` puede ser `null` si el ESP32 todavía no sincronizó NTP; en ese caso se utiliza la hora UTC de recepción del servidor. La cantidad del día se consulta con `GET /api/estadisticas`. El límite diario se calcula con `STATISTICS_TIMEZONE`, cuyo valor predeterminado es `America/La_Paz`.

## Reglas implementadas

- Autenticación independiente para dispositivos.
- Idempotencia única por dispositivo y clave.
- Las lecturas antiguas se conservan, pero no sobrescriben una lectura más reciente.
- Una lectura inválida establece el estado físico en `desconocido`.
- P-01 y P-02 usan la regla calibrada: `< 50 cm` es `ocupado` y `>= 50 cm` es `libre`.
- Una lectura vencida se devuelve como `desconocido` y sin distancia vigente.
- No se aceptan lecturas para espacios sin sensor instalado.
- No se genera telemetría simulada.
- Los eventos IR son idempotentes por dispositivo y clave.
