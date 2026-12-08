"""Integra sesiones, vehículos, pagos, acceso especial, barreras y cámaras para los 4 espacios funcionales (P-07 a P-10).

Revision ID: 20261130_0006
Revises: 20261130_0005
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261130_0006"
down_revision: str | None = "20261130_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "espacios",
        "estado",
        existing_type=sa.String(length=15),
        type_=sa.String(length=25),
        existing_nullable=False,
    )
    # Deshabilita P-01..P-06 (sin lectura / tablero LED pendiente) dejando únicamente P-07..P-10 activos
    op.execute(
        sa.text(
            """
            UPDATE espacios
            SET sensor_instalado = FALSE,
                estado_fisico = 'fuera_de_servicio',
                estado = 'fuera_de_servicio',
                distancia_cm = NULL
            WHERE id BETWEEN 1 AND 6
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE espacios
            SET sensor_instalado = TRUE,
                umbral_ocupado_cm = 15.0
            WHERE id BETWEEN 7 AND 10
            """
        )
    )

    op.create_table(
        "vehiculos",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("placa", sa.String(length=20), nullable=False),
        sa.Column("tipo_usuario", sa.String(length=20), server_default="visitante", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehiculos")),
        sa.UniqueConstraint("placa", name=op.f("uq_vehiculos_placa")),
    )
    op.create_index(op.f("ix_vehiculos_placa"), "vehiculos", ["placa"], unique=True)

    op.create_table(
        "accesos_especiales",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("placa", sa.String(length=20), nullable=False),
        sa.Column("nombre_titular", sa.String(length=100), nullable=False),
        sa.Column("categoria", sa.String(length=40), server_default="permanente", nullable=False),
        sa.Column("activo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("notas", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_accesos_especiales")),
        sa.UniqueConstraint("placa", name=op.f("uq_accesos_especiales_placa")),
    )
    op.create_index(op.f("ix_accesos_especiales_placa"), "accesos_especiales", ["placa"], unique=True)

    op.create_table(
        "sesiones_estacionamiento",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("vehiculo_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("placa", sa.String(length=20), nullable=False),
        sa.Column("espacio_id", sa.Integer(), nullable=True),
        sa.Column("tipo_usuario", sa.String(length=20), nullable=False),
        sa.Column("estado", sa.String(length=40), nullable=False),
        sa.Column("modo_operacion", sa.String(length=15), server_default="REAL", nullable=False),
        sa.Column("hora_entrada", sa.DateTime(timezone=True), nullable=False),
        sa.Column("hora_solicitud_salida", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hora_salida", sa.DateTime(timezone=True), nullable=True),
        sa.Column("tiempo_minutos", sa.Integer(), nullable=True),
        sa.Column("requiere_confirmacion_espacio", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("asignacion_manual", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("qr_entrada_raw", sa.String(length=255), nullable=True),
        sa.Column("qr_salida_raw", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["espacio_id"], ["espacios.id"], name=op.f("fk_sesiones_estacionamiento_espacio_id_espacios"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["vehiculo_id"], ["vehiculos.id"], name=op.f("fk_sesiones_estacionamiento_vehiculo_id_vehiculos"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sesiones_estacionamiento")),
    )
    op.create_index(op.f("ix_sesiones_estacionamiento_placa"), "sesiones_estacionamiento", ["placa"], unique=False)
    op.create_index(op.f("ix_sesiones_estacionamiento_estado"), "sesiones_estacionamiento", ["estado"], unique=False)
    op.create_index(
        "uq_sesion_activa_placa",
        "sesiones_estacionamiento",
        ["placa"],
        unique=True,
        sqlite_where=sa.text("estado NOT IN ('FINALIZADA', 'CANCELADA')"),
        postgresql_where=sa.text("estado NOT IN ('FINALIZADA', 'CANCELADA')"),
    )

    op.create_table(
        "pagos",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("sesion_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("placa", sa.String(length=20), nullable=False),
        sa.Column("espacio_codigo", sa.String(length=10), nullable=True),
        sa.Column("tiempo_minutos", sa.Integer(), nullable=False),
        sa.Column("tarifa_hora_bs", sa.Float(), nullable=False),
        sa.Column("monto_bs", sa.Float(), nullable=False),
        sa.Column("moneda", sa.String(length=10), server_default="Bs", nullable=False),
        sa.Column("estado", sa.String(length=20), server_default="PENDIENTE", nullable=False),
        sa.Column("modo_operacion", sa.String(length=15), server_default="REAL", nullable=False),
        sa.Column("confirmado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmado_por", sa.String(length=150), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["sesion_id"], ["sesiones_estacionamiento.id"], name=op.f("fk_pagos_sesion_id_sesiones_estacionamiento"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pagos")),
        sa.UniqueConstraint("sesion_id", name=op.f("uq_pagos_sesion_id")),
    )
    op.create_index(op.f("ix_pagos_placa"), "pagos", ["placa"], unique=False)
    op.create_index(op.f("ix_pagos_estado"), "pagos", ["estado"], unique=False)

    op.create_table(
        "eventos_salida",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("dispositivo_id", sa.Uuid(), nullable=True),
        sa.Column("sesion_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("placa", sa.String(length=20), nullable=True),
        sa.Column("resultado", sa.String(length=40), server_default="detectado", nullable=False),
        sa.Column("modo_operacion", sa.String(length=15), server_default="REAL", nullable=False),
        sa.Column("ocurrido_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recibido_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("clave_idempotencia", sa.String(length=100), nullable=True),
        sa.ForeignKeyConstraint(["dispositivo_id"], ["dispositivos.id"], name=op.f("fk_eventos_salida_dispositivo_id_dispositivos"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["sesion_id"], ["sesiones_estacionamiento.id"], name=op.f("fk_eventos_salida_sesion_id_sesiones_estacionamiento"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_eventos_salida")),
        sa.UniqueConstraint("dispositivo_id", "clave_idempotencia", name="uq_evento_salida_dispositivo_idempotencia"),
    )
    op.create_index(op.f("ix_eventos_salida_ocurrido_en"), "eventos_salida", ["ocurrido_en"], unique=False)

    op.create_table(
        "ordenes_barrera",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("puerta", sa.String(length=20), nullable=False),
        sa.Column("comando", sa.String(length=30), nullable=False),
        sa.Column("sesion_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("estado", sa.String(length=20), server_default="PENDIENTE", nullable=False),
        sa.Column("modo_operacion", sa.String(length=15), server_default="REAL", nullable=False),
        sa.Column("detalle", sa.String(length=255), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("confirmado_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["sesion_id"], ["sesiones_estacionamiento.id"], name=op.f("fk_ordenes_barrera_sesion_id_sesiones_estacionamiento"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ordenes_barrera")),
    )
    op.create_index(op.f("ix_ordenes_barrera_puerta"), "ordenes_barrera", ["puerta"], unique=False)
    op.create_index(op.f("ix_ordenes_barrera_estado"), "ordenes_barrera", ["estado"], unique=False)

    cameras = op.create_table(
        "estado_camaras",
        sa.Column("codigo", sa.String(length=20), nullable=False),
        sa.Column("conectada", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("origen", sa.String(length=30), server_default="DESCONECTADA", nullable=False),
        sa.Column("ultima_placa", sa.String(length=20), nullable=True),
        sa.Column("ultimo_error", sa.String(length=255), nullable=True),
        sa.Column("ultima_lectura_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ultimo_latido_en", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("codigo", name=op.f("pk_estado_camaras")),
    )
    op.bulk_insert(
        cameras,
        [
            {"codigo": "ENTRADA", "conectada": False, "origen": "DESCONECTADA"},
            {"codigo": "SALIDA", "conectada": False, "origen": "DESCONECTADA"},
        ],
    )

    config = op.create_table(
        "configuracion_sistema",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("modo_operacion", sa.String(length=15), server_default="REAL", nullable=False),
        sa.Column("tarifa_por_hora_bs", sa.Float(), server_default="5.0", nullable=False),
        sa.Column("fraccion_cobro_minutos", sa.Integer(), server_default="30", nullable=False),
        sa.Column("minutos_gracia", sa.Integer(), server_default="0", nullable=False),
        sa.Column("moneda", sa.String(length=10), server_default="Bs", nullable=False),
        sa.Column("ir_entrada_detectado", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("ir_salida_detectado", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("ir_actualizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_configuracion_sistema")),
    )
    op.bulk_insert(
        config,
        [
            {
                "id": 1,
                "modo_operacion": "REAL",
                "tarifa_por_hora_bs": 5.0,
                "fraccion_cobro_minutos": 30,
                "minutos_gracia": 0,
                "moneda": "Bs",
                "ir_entrada_detectado": False,
                "ir_salida_detectado": False,
            }
        ],
    )


def downgrade() -> None:
    op.drop_table("configuracion_sistema")
    op.drop_table("estado_camaras")
    op.drop_index(op.f("ix_ordenes_barrera_estado"), table_name="ordenes_barrera")
    op.drop_index(op.f("ix_ordenes_barrera_puerta"), table_name="ordenes_barrera")
    op.drop_table("ordenes_barrera")
    op.drop_index(op.f("ix_eventos_salida_ocurrido_en"), table_name="eventos_salida")
    op.drop_table("eventos_salida")
    op.drop_index(op.f("ix_pagos_estado"), table_name="pagos")
    op.drop_index(op.f("ix_pagos_placa"), table_name="pagos")
    op.drop_table("pagos")
    op.drop_index("uq_sesion_activa_placa", table_name="sesiones_estacionamiento")
    op.drop_index(op.f("ix_sesiones_estacionamiento_estado"), table_name="sesiones_estacionamiento")
    op.drop_index(op.f("ix_sesiones_estacionamiento_placa"), table_name="sesiones_estacionamiento")
    op.drop_table("sesiones_estacionamiento")
    op.drop_index(op.f("ix_accesos_especiales_placa"), table_name="accesos_especiales")
    op.drop_table("accesos_especiales")
    op.drop_index(op.f("ix_vehiculos_placa"), table_name="vehiculos")
    op.drop_table("vehiculos")
    op.execute(
        sa.text(
            """
            UPDATE espacios
            SET sensor_instalado = TRUE,
                estado_fisico = 'desconocido',
                estado = 'desconocido'
            WHERE id BETWEEN 1 AND 6
            """
        )
    )
