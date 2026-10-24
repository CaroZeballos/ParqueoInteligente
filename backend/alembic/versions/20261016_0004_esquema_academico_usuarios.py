"""Agrega usuarios, administradores, roles y registros de acceso.

Revision ID: 20261016_0004
Revises: 20261016_0003
"""
from collections.abc import Sequence
import uuid

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_0004"
down_revision: str | None = "20261016_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ADMIN_HASH = "pbkdf2_sha256$260000$0606caf7df8a1e190b71da9a500c2d6d$7ef9ff2b9bde36dbd96948cd8ad79313d1172c8147e0b067ab61d0908e97ea17"
USER_HASH = "pbkdf2_sha256$260000$ae8c491d83676cfbacd279d223e35b30$d80d97b498544b72dc51256dbaf31ed3d0d8c3885a5ee20ca2a39f26f380e2f9"


def upgrade() -> None:
    roles = op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=30), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
        sa.UniqueConstraint("nombre", name=op.f("uq_roles_nombre")),
    )
    op.bulk_insert(roles, [{"id": 1, "nombre": "administrador"}, {"id": 2, "nombre": "usuario"}])

    administrador = op.create_table(
        "administrador",
        sa.Column("id_administrador", sa.BigInteger(), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("correo", sa.String(length=150), nullable=False),
        sa.Column("id_autenticacion", sa.Uuid(), nullable=False),
        sa.Column("fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("password_hash", sa.String(length=200), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name=op.f("fk_administrador_role_id_roles")),
        sa.PrimaryKeyConstraint("id_administrador", name=op.f("pk_administrador")),
        sa.UniqueConstraint("correo", name=op.f("uq_administrador_correo")),
        sa.UniqueConstraint("id_autenticacion", name=op.f("uq_administrador_id_autenticacion")),
    )

    usuarios = op.create_table(
        "usuarios",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("qr_token", sa.String(length=255), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("correo", sa.String(length=150), nullable=False),
        sa.Column("password_hash", sa.String(length=200), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name=op.f("fk_usuarios_role_id_roles")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_usuarios")),
        sa.UniqueConstraint("correo", name=op.f("uq_usuarios_correo")),
        sa.UniqueConstraint("qr_token", name=op.f("uq_usuarios_qr_token")),
    )

    op.create_table(
        "registros_acceso",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=True),
        sa.Column("tipo_evento", sa.String(length=20), nullable=False),
        sa.Column("resultado", sa.String(length=20), nullable=False),
        sa.Column("fecha_hora", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], name=op.f("fk_registros_acceso_usuario_id_usuarios")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_registros_acceso")),
    )

    op.bulk_insert(administrador, [{
        "id_administrador": 1,
        "nombre": "Administrador ParkIoT",
        "correo": "admin@parkiot.com",
        "id_autenticacion": uuid.UUID("a0000000-0000-4000-8000-000000000001"),
        "password_hash": ADMIN_HASH,
        "role_id": 1,
    }])
    op.bulk_insert(usuarios, [{
        "id": uuid.UUID("b0000000-0000-4000-8000-000000000001"),
        "nombre": "Usuario ParkIoT",
        "qr_token": None,
        "activo": True,
        "correo": "usuario@parkiot.com",
        "password_hash": USER_HASH,
        "role_id": 2,
    }])

    op.add_column("espacios", sa.Column("estado", sa.String(length=15), server_default="desconocido", nullable=False))
    op.add_column("espacios", sa.Column("actualizado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.execute(sa.text("UPDATE espacios SET estado = estado_fisico, actualizado_en = updated_at"))

    op.add_column("lecturas_sensores", sa.Column("presencia", sa.Boolean(), nullable=True))
    op.add_column("lecturas_sensores", sa.Column("fecha_hora", sa.DateTime(timezone=True), nullable=True))
    op.execute(sa.text("UPDATE lecturas_sensores SET presencia = CASE WHEN lectura_valida AND distancia_cm IS NOT NULL THEN distancia_cm < 50 ELSE NULL END, fecha_hora = medida_en"))
    op.alter_column("lecturas_sensores", "fecha_hora", nullable=False)
    op.alter_column("lecturas_sensores", "id", existing_type=sa.Integer(), type_=sa.BigInteger(), existing_nullable=False)


def downgrade() -> None:
    op.alter_column("lecturas_sensores", "id", existing_type=sa.BigInteger(), type_=sa.Integer(), existing_nullable=False)
    op.drop_column("lecturas_sensores", "fecha_hora")
    op.drop_column("lecturas_sensores", "presencia")
    op.drop_column("espacios", "actualizado_en")
    op.drop_column("espacios", "estado")
    op.drop_table("registros_acceso")
    op.drop_table("usuarios")
    op.drop_table("administrador")
    op.drop_table("roles")
