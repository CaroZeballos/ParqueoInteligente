# PARKEOOO (ParkIoT) — Sistema Inteligente de Estacionamiento IoT

Sistema integral de monitoreo, control de acceso vehicular, cobro y analítica en tiempo real basado en **dos microcontroladores ESP32 (MicroPython)** con alimentación propia, **lectura automática de códigos QR por doble cámara USB**, backend transaccional en **FastAPI + PostgreSQL** y aplicación web multi-rol en **Vue 3 + Tailwind CSS + Chart.js**.

---

## Tabla de contenidos

1. [Arquitectura y maquetado del proyecto (alimentación propia)](#1-arquitectura-y-maquetado-del-proyecto-alimentación-propia)
2. [Mapa de hardware y pines GPIO](#2-mapa-de-hardware-y-pines-gpio)
3. [Protocolo de comunicación y seguridad](#3-protocolo-de-comunicación-y-seguridad)
4. [Aporte ingenieril](#4-aporte-ingenieril)
5. [Estructura del repositorio](#5-estructura-del-repositorio)
6. [Instalación, ejecución y pruebas](#6-instalación-ejecución-y-pruebas)

---

## 1. Arquitectura y maquetado del proyecto (alimentación propia)

```mermaid
flowchart LR
    subgraph Maqueta["Maqueta IoT Autónoma (Wi-Fi 2.4 GHz · Alimentación 5 V propia)"]
        E2["ESP32 #2 (esp32-parqueos-7-10)<br/>5x HC-SR04 (P-06 a P-10)<br/>SN74HC595 + LEDs P-06"]
        E3["ESP32 #3 (esp32-barreras)<br/>Shield 30 pines (Xiaomi 5 V / 3 A)<br/>2x IR (GPIO25/26) + 2x SG90 (GPIO18/19)"]
    end

    subgraph Servidor["Servidor Central (FastAPI + PostgreSQL + Vite/Vue)"]
        API["Backend FastAPI (:8005)<br/>REST API + Reglas de Negocio"]
        DB[("PostgreSQL<br/>Espacios, Sesiones, Pagos, Usuarios")]
        WEB["Frontend Vue 3 (:5173)<br/>Panel Admin + Portal Usuario + 2 Cámaras QR"]
    end

    E2 -->|"POST /api/lecturas (JSON)"| API
    E3 -->|"POST /api/eventos-entrada · /ir-estado"| API
    E3 <-->|"GET pendientes / POST confirmar"| API
    API <--> DB
    WEB <-->|"REST + Bearer Token"| API
```

### Alimentación de energía propia y operación sin conexión USB al computador
Ambos nodos ESP32 ejecutan `main.py` directamente desde su memoria flash y se conectan de forma autónoma por Wi-Fi (`2.4 GHz`) sin requerir cables de datos hacia la laptop:

* **Nodo de barreras (`esp32-barreras`):** montado sobre un **shield expansor de 30 pines** con el jumper regulador en **5 V**, alimentado exclusivamente mediante cargador **Xiaomi `5 V / 3 A`** por el puerto USB-C del shield (eliminando retornos de corriente hacia la Mac y caídas de tensión al accionar los servomotores SG90).
* **Nodo de estacionamientos (`esp32-parqueos-7-10`):** alimentado de manera independiente a **`5 V`** para alimentar el ESP32, los 5 sensores ultrasónicos HC-SR04, el registro de desplazamiento SN74HC595 y los indicadores LED locales.

---

## 2. Mapa de hardware y pines GPIO

### ESP32 #2 — Sensado de plazas y señalización LED (`iot/esp32/main_esp32_2_api.py`)
Opera con 5 espacios funcionales habilitados (`P-06` a `P-10`, umbral ocupado `< 15.0 cm`):

| Componente / Espacio | Trigger GPIO | Echo GPIO | Señalización LED |
| :--- | :---: | :---: | :--- |
| **P-06** | `GPIO25` | `GPIO27` | Directo activo en bajo: Rojo `GPIO14`, Verde `GPIO26` |
| **P-07** | `GPIO16` | `GPIO34` | `SN74HC595` (`Q1` rojo, `Q0` verde) |
| **P-08** | `GPIO17` | `GPIO35` | `SN74HC595` (`Q3` rojo, `Q2` verde) |
| **P-09** | `GPIO21` | `GPIO32` | `SN74HC595` (`Q5` rojo, `Q4` verde) |
| **P-10** | `GPIO22` | `GPIO33` | `SN74HC595` (`Q7` rojo, `Q6` verde) |
| Bus `SN74HC595` | `SER=GPIO23` | `SRCLK=GPIO18` | `RCLK=GPIO19` |

### ESP32 #3 — Control de acceso IR y barreras (`iot/esp32/main_esp32_3_barreras_api.py`)

| Puerta | Sensor IR (activo en `0`) | Servomotor SG90 (PWM 50 Hz) | Ángulos calibrados | Secuencia segura |
| :--- | :---: | :---: | :---: | :--- |
| **Entrada** | `GPIO25` | `GPIO18` | `170°` cerrada ↔ `120°` abierta | Abre `5 s`, cierra suave y silencia IR `10 s` post-cierre |
| **Salida** | `GPIO26` | `GPIO19` | `120°` cerrada ↔ `170°` abierta | Abre `5 s`, cierra suave y silencia IR `10 s` post-cierre |

---

## 3. Protocolo de comunicación y seguridad

### Selección del protocolo de comunicación: **HTTP/REST + JSON sobre Wi-Fi (TCP/IP)** + **NTP**
Se seleccionó **HTTP/REST sobre Wi-Fi (`TCP/IP`)** hacia FastAPI (`--host 0.0.0.0 --port 8005`) combinado con sincronización horaria **NTP** (`ntptime.settime()`) por las siguientes razones técnicas:

1. **Integración transaccional directa con PostgreSQL:** cada lectura, evento IR, escaneo QR y orden de barrera recibe validación de esquema estricta (`Pydantic`) y confirmación síncrona mediante códigos HTTP (`200`, `201`, `401`, `409`, `422`) sin requerir un broker intermedio adicional para operaciones de cobro o autorización.
2. **Resiliencia ante desconexiones:** el firmware mantiene el control local de LEDs y la seguridad física de servos antes de intentar la red, aplica timeouts de socket y reconexión automática Wi-Fi/NTP.
3. **Control estricto de idempotencia:** cada lectura y evento incluye `clave_idempotencia` única (`uq_lectura_dispositivo_idempotencia` en PostgreSQL) y desambiguación automática por marca temporal ante reinicios en frío del microcontrolador.

### Controles de seguridad implementados

| Capa | Mecanismo implementado en el código |
| :--- | :--- |
| **Autenticación IoT** | Cabeceras `X-Device-ID` + `X-Device-Key` verificadas contra hash **SHA-256** almacenado en PostgreSQL mediante comparación en tiempo constante (`hmac.compare_digest` en [`backend/app/core/security.py`](backend/app/core/security.py)). |
| **Autenticación de usuarios** | Contraseñas cifradas con **PBKDF2-SHA256 (`260,000` iteraciones + salt aleatorio de 16 bytes)** y sesiones firmadas con tokens **HMAC-SHA256** con expiración (`exp`). |
| **Autorización y privacidad (RBAC)** | Separación estricta entre `administrador` y `usuario` (`require_admin` y `require_authenticated_actor` en [`backend/app/api/dependencies.py`](backend/app/api/dependencies.py)). Los conductores solo ven sus propias placas, cobros e historial (`/api/mi-cuenta/*`) y nunca placas ajenas ni controles administrativos. |
| **Integridad temporal** | Validación de deriva horaria (`max_clock_skew_seconds = 300 s`) y normalización UTC en [`backend/app/api/readings.py`](backend/app/api/readings.py). |
| **Seguridad física de barreras** | Arranque pasivo sin PWM (`Pin(..., Pin.OUT, value=0)`), descarte automático (`CANCELADA`) de órdenes previas pendientes al reiniciar, movimiento gradual paso a paso (`1° / 25 ms`), liberación limpia a `0 V` (`duty_ns(0)` → `deinit()` → `LOW`) para evitar tirones, y ventana de `10 s` post-cierre antes de rearmar la detección IR. |

---

## 4. Aporte ingenieril

1. **Procesamiento en el borde (Edge Computing en ESP32 #2):** filtrado por **mediana de 3 muestras**, **histéresis de `1.5 cm`** alrededor del umbral de `15.0 cm`, confirmación en **`2` ciclos consecutivos** y reporte explícito de `SIN LECTURA` (`lectura_valida: false`) en caso de eco fallido (nunca asume `LIBRE` por error de lectura).
2. **Doble cámara USB UVC con detección automática de QR:** integración en navegador (`getUserMedia` + `BarcodeDetector` en [`src/components/CamaraQRScanner.vue`](src/components/CamaraQRScanner.vue)) con exclusión mutua de dispositivos entre Entrada y Salida y activación automática cuando los sensores IR (`GPIO25`/`GPIO26`) detectan presencia vehicular.
3. **Motor operativo y financiero en tiempo real ([`backend/app/services/parking_ops.py`](backend/app/services/parking_ops.py)):**
   * Asociación automática vehículo–espacio con **auto-recuperación ante lecturas transitorias** (desvinculación al quedar libre aunque pase por estado `desconocido`, y reasignación al espacio realmente ocupado).
   * Cobro automático para visitantes (`5.00 Bs/h` en fracciones de `30 min`) y exención automática para `PERSONAL_AUTORIZADO` / acceso especial sincronizado desde la gestión de usuarios y placas.
   * Separación explícita entre **`MODO REAL`** y **`MODO DEMOSTRACIÓN`**.
4. **Analítica horaria del día ([`src/components/TimelineOcupacionHoy.vue`](src/components/TimelineOcupacionHoy.vue)):** timeline interactivo con `Chart.js` (`00:00` hasta la hora actual) calculado sobre sesiones y lecturas reales en PostgreSQL para identificar la hora pico del día.
5. **Portal completo para conductores no administradores (`/app/*`):** dashboard personal con espacio asignado y tarifa estimada en vivo, autogestión de placas en PostgreSQL, historial filtrado y edición de perfil.

---

## 5. Estructura del repositorio

```text
parkeo/
├── backend/                     # FastAPI, SQLAlchemy, Alembic y Pytest
│   ├── app/
│   │   ├── api/                 # Endpoints REST (auth, lecturas, operacion, usuarios, mi_cuenta)
│   │   ├── core/                # Configuración y criptografía (PBKDF2, SHA-256, HMAC)
│   │   ├── models/              # Modelos PostgreSQL (Espacios, Sesiones, Pagos, Dispositivos, Usuarios)
│   │   ├── schemas/             # Validación estricta Pydantic
│   │   └── services/            # Lógica de ocupación, cobros, timeline y sincronización
│   ├── alembic/                 # Migraciones versionadas de PostgreSQL
│   └── tests/                   # Suite automatizada Pytest (36 pruebas)
├── iot/
│   └── esp32/                   # Firmware MicroPython y utilidades de calibración segura
│       ├── main_esp32_2_api.py          # Nodo ESP32 #2 (P-06 a P-10 + LEDs)
│       ├── main_esp32_3_barreras_api.py # Nodo ESP32 #3 (IR + Servos + API)
│       └── config.example.py            # Plantilla de configuración (sin credenciales reales)
└── src/                         # Frontend Vue 3 + Vite + Tailwind + Chart.js
    ├── components/              # Navbar, Sidebar, CamaraQRScanner, TimelineOcupacionHoy
    ├── composables/             # useOperacion, useEspacios, useMiCuenta
    └── views/                   # Dashboard Admin, Portal Usuario, Accesos QR, Pagos, Usuarios, Historial
```

---

## 6. Instalación, ejecución y pruebas

### Backend (FastAPI + PostgreSQL)
```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # Configura DATABASE_URL local
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8005
```

### Frontend (Vue 3 + Vite)
```bash
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

### Verificación automatizada
```bash
# Pruebas unitarias e integración backend
cd backend && .venv/bin/pytest -q

# Compilación de producción frontend
npm run build
```
