-- PREPARADO, NO EJECUTADO.
-- Cancela únicamente las órdenes históricas verificadas del 30-11-2026.
-- No borra registros y no genera movimientos físicos.
BEGIN;

UPDATE ordenes_barrera
SET estado = 'CANCELADA',
    confirmado_en = CURRENT_TIMESTAMP,
    detalle = LEFT(
        COALESCE(detalle, '') || ' | Cancelada antes de restaurar el controlador de barreras',
        255
    )
WHERE estado = 'PENDIENTE'
  AND id = ANY (ARRAY[4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14])
  AND creado_en < TIMESTAMPTZ '2026-12-01 00:00:00-04:00'
RETURNING id, puerta, comando, estado, confirmado_en;

COMMIT;
