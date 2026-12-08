"""Agrega teléfono, tipo_usuario y relación usuario-vehículos/placas y acceso especial.

Revision ID: 20261130_0007
Revises: 20261130_0006
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0007"
down_revision: str | None = "20261130_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("telefono", sa.String(length=30), nullable=True))
    op.add_column(
        "usuarios",
        sa.Column("tipo_usuario", sa.String(length=30), server_default="VISITANTE", nullable=False),
    )
    op.alter_column(
        "usuarios",
        "correo",
        existing_type=sa.String(length=150),
        nullable=True,
    )

    op.add_column("vehiculos", sa.Column("usuario_id", sa.Uuid(), nullable=True))
    op.add_column(
        "vehiculos",
        sa.Column("activo", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    op.create_index(op.f("ix_vehiculos_usuario_id"), "vehiculos", ["usuario_id"], unique=False)
    op.create_foreign_key(
        op.f("fk_vehiculos_usuario_id_usuarios"),
        "vehiculos",
        "usuarios",
        ["usuario_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.add_column("accesos_especiales", sa.Column("usuario_id", sa.Uuid(), nullable=True))
    op.create_index(
        op.f("ix_accesos_especiales_usuario_id"),
        "accesos_especiales",
        ["usuario_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("fk_accesos_especiales_usuario_id_usuarios"),
        "accesos_especiales",
        "usuarios",
        ["usuario_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_accesos_especiales_usuario_id_usuarios"),
        "accesos_especiales",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_accesos_especiales_usuario_id"), table_name="accesos_especiales")
    op.drop_column("accesos_especiales", "usuario_id")

    op.drop_constraint(op.f("fk_vehiculos_usuario_id_usuarios"), "vehiculos", type_="foreignkey")
    op.drop_index(op.f("ix_vehiculos_usuario_id"), table_name="vehiculos")
    op.drop_column("vehiculos", "activo")
    op.drop_column("vehiculos", "usuario_id")

    op.alter_column(
        "usuarios",
        "correo",
        existing_type=sa.String(length=150),
        nullable=False,
    )
    op.drop_column("usuarios", "tipo_usuario")
    op.drop_column("usuarios", "telefono")
