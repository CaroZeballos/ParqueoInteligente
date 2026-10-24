"""Registra eventos de paso detectados por el sensor infrarrojo.

Revision ID: 20261016_0003
Revises: 20261016_0002
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_0003"
down_revision: str | None = "20261016_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "eventos_entrada",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dispositivo_id", sa.Uuid(), nullable=False),
        sa.Column("ocurrido_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recibido_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("clave_idempotencia", sa.String(length=100), nullable=False),
        sa.ForeignKeyConstraint(
            ["dispositivo_id"],
            ["dispositivos.id"],
            name=op.f("fk_eventos_entrada_dispositivo_id_dispositivos"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_eventos_entrada")),
        sa.UniqueConstraint(
            "dispositivo_id",
            "clave_idempotencia",
            name="uq_evento_entrada_dispositivo_idempotencia",
        ),
    )
    op.create_index(
        op.f("ix_eventos_entrada_ocurrido_en"),
        "eventos_entrada",
        ["ocurrido_en"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_eventos_entrada_ocurrido_en"), table_name="eventos_entrada")
    op.drop_table("eventos_entrada")
