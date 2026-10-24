import argparse
import getpass
import sys

from sqlalchemy import select

from app.core.security import hash_device_key
from app.db.session import SessionLocal
from app.models.device import Device


def main() -> None:
    parser = argparse.ArgumentParser(description="Registra un dispositivo de Parkeooo")
    parser.add_argument("--identifier", required=True, help="Identificador estable del dispositivo")
    parser.add_argument("--name", required=True, help="Nombre descriptivo")
    args = parser.parse_args()

    key = getpass.getpass("Clave del dispositivo (mínimo 16 caracteres): ")
    confirmation = getpass.getpass("Repite la clave: ")
    if key != confirmation:
        sys.exit("Las claves no coinciden")
    if len(key) < 16:
        sys.exit("La clave debe tener al menos 16 caracteres")

    with SessionLocal.begin() as db:
        if db.scalar(select(Device).where(Device.identifier == args.identifier)):
            sys.exit("Ya existe un dispositivo con ese identificador")
        db.add(
            Device(
                identifier=args.identifier,
                name=args.name,
                key_hash=hash_device_key(key),
                active=True,
            )
        )
    print(f"Dispositivo registrado: {args.identifier}")


if __name__ == "__main__":
    main()
