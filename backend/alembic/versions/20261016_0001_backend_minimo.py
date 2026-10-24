"""Crea espacios, dispositivos y lecturas de sensores.

Revision ID: 20261016_0001
Revises:
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

physical_state = sa.Enum(
    "libre", "ocupado", "desconocido", "fuera_de_servicio",
    name="estado_fisico", native_enum=False,
)
logical_state = sa.Enum(
    "disponible", "reservado", "asignado",
    name="estado_logico", native_enum=False,
)


def upgrade() -> None:
    spaces = op.create_table(
        "espacios",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(length=10), nullable=False),
        sa.Column("estado_fisico", physical_state, nullable=False),
        sa.Column("estado_logico", logical_state, nullable=False),
        sa.Column("distancia_cm", sa.Float(), nullable=True),
        sa.Column("umbral_ocupado_cm", sa.Float(), nullable=True),
        sa.Column("sensor_instalado", sa.Boolean(), nullable=False),
        sa.Column("numero_sensor_fisico", sa.Integer(), nullable=True),
        sa.Column("trig_gpio", sa.Integer(), nullable=True),
        sa.Column("echo_gpio", sa.Integer(), nullable=True),
        sa.Column("orden_proximidad", sa.Integer(), nullable=False),
        sa.Column("ultima_lectura_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "umbral_ocupado_cm IS NULL OR umbral_ocupado_cm > 0",
            name=op.f("ck_espacios_umbral_ocupado_positivo"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_espacios")),
        sa.UniqueConstraint("codigo", name=op.f("uq_espacios_codigo")),
        sa.UniqueConstraint("orden_proximidad", name=op.f("uq_espacios_orden_proximidad")),
    )
    op.bulk_insert(
        spaces,
        [
            {"id": 1, "codigo": "P-01", "estado_fisico": "desconocido", "estado_logico": "disponible", "distancia_cm": None, "umbral_ocupado_cm": None, "sensor_instalado": True, "numero_sensor_fisico": 2, "trig_gpio": 19, "echo_gpio": 18, "orden_proximidad": 1, "ultima_lectura_en": None},
            {"id": 2, "codigo": "P-02", "estado_fisico": "desconocido", "estado_logico": "disponible", "distancia_cm": None, "umbral_ocupado_cm": None, "sensor_instalado": True, "numero_sensor_fisico": 1, "trig_gpio": 16, "echo_gpio": 17, "orden_proximidad": 2, "ultima_lectura_en": None},
            {"id": 3, "codigo": "P-03", "estado_fisico": "desconocido", "estado_logico": "disponible", "distancia_cm": None, "umbral_ocupado_cm": None, "sensor_instalado": False, "numero_sensor_fisico": None, "trig_gpio": None, "echo_gpio": None, "orden_proximidad": 3, "ultima_lectura_en": None},
            {"id": 4, "codigo": "P-04", "estado_fisico": "desconocido", "estado_logico": "disponible", "distancia_cm": None, "umbral_ocupado_cm": None, "sensor_instalado": False, "numero_sensor_fisico": None, "trig_gpio": None, "echo_gpio": None, "orden_proximidad": 4, "ultima_lectura_en": None},
            {"id": 5, "codigo": "P-05", "estado_fisico": "desconocido", "estado_logico": "disponible", "distancia_cm": None, "umbral_ocupado_cm": None, "sensor_instalado": False, "numero_sensor_fisico": None, "trig_gpio": None, "echo_gpio": None, "orden_proximidad": 5, "ultima_lectura_en": None},
        ],
    )

    op.create_table(
        "dispositivos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("identificador", sa.String(length=100), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("credencial_hash", sa.String(length=64), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("ultima_comunicacion_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dispositivos")),
        sa.UniqueConstraint("identificador", name=op.f("uq_dispositivos_identificador")),
    )

    op.create_table(
        "lecturas_sensores",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("espacio_id", sa.Integer(), nullable=False),
        sa.Column("dispositivo_id", sa.Uuid(), nullable=False),
        sa.Column("distancia_cm", sa.Float(), nullable=True),
        sa.Column("lectura_valida", sa.Boolean(), nullable=False),
        sa.Column("medida_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recibida_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("clave_idempotencia", sa.String(length=100), nullable=False),
        sa.ForeignKeyConstraint(["dispositivo_id"], ["dispositivos.id"], name=op.f("fk_lecturas_sensores_dispositivo_id_dispositivos"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["espacio_id"], ["espacios.id"], name=op.f("fk_lecturas_sensores_espacio_id_espacios"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lecturas_sensores")),
        sa.UniqueConstraint("dispositivo_id", "clave_idempotencia", name="uq_lectura_dispositivo_idempotencia"),
    )


def downgrade() -> None:
    op.drop_table("lecturas_sensores")
    op.drop_table("dispositivos")
    op.drop_table("espacios")
