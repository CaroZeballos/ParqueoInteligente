from collections.abc import Generator
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.security import hash_device_key, hash_password
from app.db.session import get_db
from app.main import app
from app.models.base import Base
from app.models.device import Device
from app.models.auth import Administrator, Role, User
from app.models.space import LogicalState, PhysicalState, Space

TEST_DEVICE_ID = "esp32-pruebas"
TEST_DEVICE_KEY = "clave-de-pruebas-no-real"


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)
    with TestingSession() as session:
        session.add_all(
            [
                Space(id=i, code=f"P-{i:02d}", physical_state=PhysicalState.UNKNOWN,
                      logical_state=LogicalState.AVAILABLE, distance_cm=None,
                      occupied_threshold_cm=50.0 if i <= 2 else None,
                      sensor_installed=i <= 2,
                      physical_sensor_number={1: 2, 2: 1}.get(i),
                      trig_gpio={1: 19, 2: 16}.get(i),
                      echo_gpio={1: 18, 2: 17}.get(i),
                      red_led_gpio={1: 22, 2: 33}.get(i),
                      green_led_gpio={1: 21, 2: 32}.get(i),
                      proximity_order=i)
                for i in range(1, 6)
            ]
        )
        session.add(
            Device(
                identifier=TEST_DEVICE_ID,
                name="Dispositivo de pruebas",
                key_hash=hash_device_key(TEST_DEVICE_KEY),
                active=True,
            )
        )
        session.add_all([Role(id=1, name="administrador"), Role(id=2, name="usuario")])
        session.add(
            Administrator(
                id=1,
                name="Administrador ParkIoT",
                email="admin@parkiot.com",
                authentication_id=uuid.UUID("a0000000-0000-4000-8000-000000000001"),
                password_hash=hash_password("Admin123!"),
                role_id=1,
            )
        )
        session.add(
            User(
                id=uuid.UUID("b0000000-0000-4000-8000-000000000001"),
                name="Usuario ParkIoT",
                email="usuario@parkiot.com",
                qr_token=None,
                active=True,
                password_hash=hash_password("Usuario123!"),
                role_id=2,
            )
        )
        session.commit()
        yield session
    Base.metadata.drop_all(engine)


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    test_settings = Settings(
        database_url="sqlite+pysqlite:///:memory:",
        sensor_reading_fresh_seconds=30,
        max_sensor_distance_cm=500.0,
    )

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def device_headers() -> dict[str, str]:
    return {"X-Device-ID": TEST_DEVICE_ID, "X-Device-Key": TEST_DEVICE_KEY}


@pytest.fixture
def valid_reading_payload() -> dict:
    return {
        "id_espacio": 1,
        "valor_distancia_cm": 20.5,
        "lectura_valida": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "clave_idempotencia": "lectura-test-0001",
    }
