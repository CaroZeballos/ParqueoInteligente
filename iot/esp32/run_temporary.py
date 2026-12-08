"""Ejecuta un script MicroPython en RAM sin copiarlo al ESP32.

Uso:
    python3 run_temporary.py /dev/cu.usbserial-0001 script.py 7

Requiere pyserial en la Mac. Interrumpe el programa actual, entra al raw REPL,
ejecuta durante el número de segundos indicado y envía Ctrl-C. No modifica los
archivos almacenados en la placa.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import serial


def read_for(connection: serial.Serial, seconds: float) -> bytes:
    deadline = time.monotonic() + seconds
    output = bytearray()
    while time.monotonic() < deadline:
        output.extend(connection.read(4096))
    return bytes(output)


def wait_for(connection: serial.Serial, marker: bytes, seconds: float) -> bytes:
    deadline = time.monotonic() + seconds
    output = bytearray()
    while time.monotonic() < deadline:
        output.extend(connection.read(4096))
        if marker in output:
            return bytes(output)
    raise TimeoutError("No se recibió %r. Salida: %r" % (marker, bytes(output)))


def execute_temporarily(port: str, script: Path, run_seconds: float) -> str:
    source = script.read_bytes()
    with serial.Serial(port, 115200, timeout=0.1, write_timeout=2) as connection:
        connection.dtr = False
        connection.rts = False
        time.sleep(0.8)

        # Abrir el puerto reinicia algunas placas. Repetimos Ctrl-C hasta que
        # boot.py/main.py terminen de arrancar y aparezca el prompt normal.
        startup = bytearray()
        prompt_deadline = time.monotonic() + 8
        while b">>>" not in startup and time.monotonic() < prompt_deadline:
            connection.write(b"\x03\x03")
            startup.extend(read_for(connection, 0.4))
        if b">>>" not in startup:
            raise TimeoutError("No se recibió el prompt normal. Salida: %r" % bytes(startup))
        connection.reset_input_buffer()

        connection.write(b"\x01")
        wait_for(connection, b"raw REPL; CTRL-B to exit", 3)
        connection.reset_input_buffer()

        connection.write(source)
        connection.write(b"\x04")
        output = bytearray(read_for(connection, run_seconds))
        connection.write(b"\x03")
        output.extend(read_for(connection, 0.8))
        connection.write(b"\x02")
        return output.decode("utf-8", "replace")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("port")
    parser.add_argument("script", type=Path)
    parser.add_argument("seconds", type=float, nargs="?", default=7)
    args = parser.parse_args()
    try:
        print(execute_temporarily(args.port, args.script, args.seconds))
    except (serial.SerialException, TimeoutError, OSError) as error:
        print("ERROR:", error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
