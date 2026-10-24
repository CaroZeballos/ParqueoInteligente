"""Calibra los espacios físicos y registra los GPIO de sus LEDs.

Revision ID: 20261016_0002
Revises: 20261016_0001
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_0002"
down_revision: str | None = "20261016_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("espacios", sa.Column("led_rojo_gpio", sa.Integer(), nullable=True))
    op.add_column("espacios", sa.Column("led_verde_gpio", sa.Integer(), nullable=True))
    op.execute(
        sa.text(
            """
            UPDATE espacios
            SET umbral_ocupado_cm = 50.0,
                led_rojo_gpio = CASE id WHEN 1 THEN 22 WHEN 2 THEN 33 END,
                led_verde_gpio = CASE id WHEN 1 THEN 21 WHEN 2 THEN 32 END
            WHERE id IN (1, 2)
            """
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE espacios SET umbral_ocupado_cm = NULL WHERE id IN (1, 2)"
        )
    )
    op.drop_column("espacios", "led_verde_gpio")
    op.drop_column("espacios", "led_rojo_gpio")
