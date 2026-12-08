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
        space_specs = [
            (1, 1, 16, 34, 10.0, False, PhysicalState.OUT_OF_SERVICE),
            (2, 2, 17, 35, 10.0, False, PhysicalState.OUT_OF_SERVICE),
            (3, 3, 21, 32, 10.0, False, PhysicalState.OUT_OF_SERVICE),
            (4, 4, 22, 33, 10.0, False, PhysicalState.OUT_OF_SERVICE),
            (5, 5, 25, 27, 10.0, False, PhysicalState.OUT_OF_SERVICE),
            (6, 6, 25, 27, 15.0, True, PhysicalState.UNKNOWN),
            (7, 7, 16, 34, 15.0, True, PhysicalState.UNKNOWN),
            (8, 8, 17, 35, 15.0, True, PhysicalState.UNKNOWN),
            (9, 9, 21, 32, 15.0, True, PhysicalState.UNKNOWN),
            (10, 10, 22, 33, 15.0, True, PhysicalState.UNKNOWN),
        ]
        session.add_all(
            [
                Space(
                    id=space_id,
                    code=f"P-{space_id:02d}",
                    physical_state=initial_state,
                    logical_state=LogicalState.AVAILABLE,
                    distance_cm=None,
                    occupied_threshold_cm=threshold,
                    sensor_installed=installed,
                    physical_sensor_number=sensor_num,
                    trig_gpio=trig_gpio,
                    echo_gpio=echo_gpio,
                    red_led_gpio=None,
                    green_led_gpio=None,
                    proximity_order=space_id,
                )
                for space_id, sensor_num, trig_gpio, echo_gpio, threshold, installed, initial_state in space_specs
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
        "id_espacio": 7,
        "valor_distancia_cm": 8.5,
        "lectura_valida": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "clave_idempotencia": "lectura-test-0001",
    }
