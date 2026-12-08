"""Habilita P-06 como quinto espacio físico sin eliminar historial.

Revision ID: 20261207_0008
Revises: 20261130_0007
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261207_0008"
down_revision: str | None = "20261130_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE espacios
            SET sensor_instalado = TRUE,
                numero_sensor_fisico = 6,
                trig_gpio = 25,
                echo_gpio = 27,
                led_rojo_gpio = 14,
                led_verde_gpio = 26,
                umbral_ocupado_cm = 15.0,
                estado_fisico = 'desconocido',
                estado = 'desconocido',
                distancia_cm = NULL,
                ultima_lectura_en = NULL
            WHERE id = 6
            """
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE espacios
            SET sensor_instalado = FALSE,
                estado_fisico = 'fuera_de_servicio',
                estado = 'fuera_de_servicio',
                distancia_cm = NULL,
                ultima_lectura_en = NULL
            WHERE id = 6
            """
        )
    )
