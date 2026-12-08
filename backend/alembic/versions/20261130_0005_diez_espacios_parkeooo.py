"""Habilita los 10 espacios (P-01 a P-10) con sensores HC-SR04 y umbrales calibrados.

Revision ID: 20261130_0005
Revises: 20261016_0004
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0005"
down_revision: str | None = "20261016_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Actualiza P-01..P-05 según el montaje real del ESP32 #1 (LEDs migrados a SN74HC595)
    updates_1_to_5 = [
        (1, 10.0, True, 1, 16, 34),
        (2, 10.0, True, 2, 17, 35),
        (3, 10.0, True, 3, 21, 32),
        (4, 10.0, True, 4, 22, 33),
        (5, 10.0, True, 5, 25, 27),
    ]
    for space_id, threshold, installed, sensor_num, trig, echo in updates_1_to_5:
        op.execute(
            sa.text(
                """
                UPDATE espacios
                SET umbral_ocupado_cm = :threshold,
                    sensor_instalado = :installed,
                    numero_sensor_fisico = :sensor_num,
                    trig_gpio = :trig,
                    echo_gpio = :echo,
                    led_rojo_gpio = NULL,
                    led_verde_gpio = NULL
                WHERE id = :space_id
                """
            ).bindparams(
                space_id=space_id,
                threshold=threshold,
                installed=installed,
                sensor_num=sensor_num,
                trig=trig,
                echo=echo,
            )
        )

    spaces_table = sa.table(
        "espacios",
        sa.column("id", sa.Integer),
        sa.column("codigo", sa.String),
        sa.column("estado_fisico", sa.String),
        sa.column("estado_logico", sa.String),
        sa.column("estado", sa.String),
        sa.column("distancia_cm", sa.Float),
        sa.column("umbral_ocupado_cm", sa.Float),
        sa.column("sensor_instalado", sa.Boolean),
        sa.column("numero_sensor_fisico", sa.Integer),
        sa.column("trig_gpio", sa.Integer),
        sa.column("echo_gpio", sa.Integer),
        sa.column("led_rojo_gpio", sa.Integer),
        sa.column("led_verde_gpio", sa.Integer),
        sa.column("orden_proximidad", sa.Integer),
        sa.column("ultima_lectura_en", sa.DateTime(timezone=True)),
    )

    op.bulk_insert(
        spaces_table,
        [
            {"id": 6, "codigo": "P-06", "estado_fisico": "desconocido", "estado_logico": "disponible", "estado": "desconocido", "distancia_cm": None, "umbral_ocupado_cm": 10.0, "sensor_instalado": True, "numero_sensor_fisico": 6, "trig_gpio": 26, "echo_gpio": 14, "led_rojo_gpio": None, "led_verde_gpio": None, "orden_proximidad": 6, "ultima_lectura_en": None},
            {"id": 7, "codigo": "P-07", "estado_fisico": "desconocido", "estado_logico": "disponible", "estado": "desconocido", "distancia_cm": None, "umbral_ocupado_cm": 15.0, "sensor_instalado": True, "numero_sensor_fisico": 7, "trig_gpio": 16, "echo_gpio": 34, "led_rojo_gpio": None, "led_verde_gpio": None, "orden_proximidad": 7, "ultima_lectura_en": None},
            {"id": 8, "codigo": "P-08", "estado_fisico": "desconocido", "estado_logico": "disponible", "estado": "desconocido", "distancia_cm": None, "umbral_ocupado_cm": 15.0, "sensor_instalado": True, "numero_sensor_fisico": 8, "trig_gpio": 17, "echo_gpio": 35, "led_rojo_gpio": None, "led_verde_gpio": None, "orden_proximidad": 8, "ultima_lectura_en": None},
            {"id": 9, "codigo": "P-09", "estado_fisico": "desconocido", "estado_logico": "disponible", "estado": "desconocido", "distancia_cm": None, "umbral_ocupado_cm": 15.0, "sensor_instalado": True, "numero_sensor_fisico": 9, "trig_gpio": 21, "echo_gpio": 32, "led_rojo_gpio": None, "led_verde_gpio": None, "orden_proximidad": 9, "ultima_lectura_en": None},
            {"id": 10, "codigo": "P-10", "estado_fisico": "desconocido", "estado_logico": "disponible", "estado": "desconocido", "distancia_cm": None, "umbral_ocupado_cm": 15.0, "sensor_instalado": True, "numero_sensor_fisico": 10, "trig_gpio": 22, "echo_gpio": 33, "led_rojo_gpio": None, "led_verde_gpio": None, "orden_proximidad": 10, "ultima_lectura_en": None},
        ],
    )


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM espacios WHERE id IN (6, 7, 8, 9, 10)"))
    op.execute(
        sa.text(
            """
            UPDATE espacios
            SET umbral_ocupado_cm = CASE id WHEN 1 THEN 50.0 WHEN 2 THEN 50.0 ELSE NULL END,
                sensor_instalado = CASE WHEN id IN (1, 2) THEN TRUE ELSE FALSE END,
                numero_sensor_fisico = CASE id WHEN 1 THEN 2 WHEN 2 THEN 1 ELSE NULL END,
                trig_gpio = CASE id WHEN 1 THEN 19 WHEN 2 THEN 16 ELSE NULL END,
                echo_gpio = CASE id WHEN 1 THEN 18 WHEN 2 THEN 17 ELSE NULL END,
                led_rojo_gpio = CASE id WHEN 1 THEN 22 WHEN 2 THEN 33 ELSE NULL END,
                led_verde_gpio = CASE id WHEN 1 THEN 21 WHEN 2 THEN 32 ELSE NULL END
            WHERE id IN (1, 2, 3, 4, 5)
            """
        )
    )
