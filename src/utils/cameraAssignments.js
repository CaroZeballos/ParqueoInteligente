export const CAMERA_ROLES = {
  ENTRADA: {
    code: 'ENTRADA',
    storageKey: 'parkeooo_camara_ENTRADA',
    expectedName: 'GENERAL WEBCAM',
    expectedHint: 'Cámara USB de Entrada (GENERAL WEBCAM)',
    matchPattern: /general\s*webcam|1b3f:2002/i,
    forbiddenPattern: /c920|hd\s*pro\s*webcam|logitech|046d:082d|facetime|macbook/i,
  },
  SALIDA: {
    code: 'SALIDA',
    storageKey: 'parkeooo_camara_SALIDA',
    expectedName: 'HD Pro Webcam C920',
    expectedHint: 'Logitech HD 1080p (HD Pro Webcam C920)',
    matchPattern: /c920|hd\s*pro\s*webcam|logitech|046d:082d/i,
    forbiddenPattern: /general\s*webcam|1b3f:2002|facetime|macbook/i,
  },
}

export function getRoleConfig(roleCode) {
  return CAMERA_ROLES[roleCode] || CAMERA_ROLES.ENTRADA
}

export function matchesExpectedCamera(roleCode, label = '') {
  const cfg = getRoleConfig(roleCode)
  return cfg.matchPattern.test(label)
}

export function isForbiddenCameraForRole(roleCode, label = '') {
  if (!label) return false
  const cfg = getRoleConfig(roleCode)
  return cfg.forbiddenPattern.test(label)
}

export function loadSavedCamera(roleCode, storage = globalThis?.localStorage) {
  if (!storage) return null
  try {
    const raw = storage.getItem(getRoleConfig(roleCode).storageKey)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function saveCameraAssignment(roleCode, device, manualConfirmed = false, storage = globalThis?.localStorage) {
  if (!storage || !device?.deviceId) return null
  const record = {
    deviceId: device.deviceId,
    label: device.label || '',
    manualConfirmed: Boolean(manualConfirmed),
    savedAt: new Date().toISOString(),
  }
  try {
    storage.setItem(getRoleConfig(roleCode).storageKey, JSON.stringify(record))
  } catch {
    // Ignorar si el almacenamiento está restringido
  }
  return record
}

/**
 * Resuelve qué cámara física corresponde a ENTRADA o SALIDA sin intercambiarlas nunca.
 * - Prioriza coincidencia exacta por deviceId guardado si su etiqueta sigue siendo válida.
 * - Si el hub USB cambia los deviceId al reconectarse, reasigna estrictamente por nombre de hardware.
 * - Si faltan etiquetas (sin permisos aún) o hay ambigüedad, no adivina ni intercambia.
 */
export function resolveCameraForRole(roleCode, videoInputs = [], saved = null, excludedDeviceId = '') {
  const hasLabels = videoInputs.some((d) => Boolean(d.label && d.label.trim()))

  if (!hasLabels) {
    if (saved?.deviceId) {
      const stillPresent = videoInputs.find(
        (d) => d.deviceId === saved.deviceId && d.deviceId !== excludedDeviceId,
      )
      if (stillPresent) {
        return {
          status: 'saved_pending_label',
          device: stillPresent,
          reason: 'Usando ID guardado; pendiente de confirmar nombre tras permiso.',
        }
      }
    }
    return {
      status: 'needs_permission',
      device: null,
      reason: 'Concede permiso de cámara en Chrome para identificar las cámaras USB por nombre.',
    }
  }

  // 1. Verificar ID guardado solo si no apunta a una cámara prohibida para este rol
  if (saved?.deviceId) {
    const byId = videoInputs.find(
      (d) => d.deviceId === saved.deviceId && d.deviceId !== excludedDeviceId,
    )
    if (byId && !isForbiddenCameraForRole(roleCode, byId.label)) {
      if (matchesExpectedCamera(roleCode, byId.label) || saved.manualConfirmed) {
        return { status: 'matched', device: byId, via: 'saved_id' }
      }
    }
  }

  // 2. Reidentificar por nombre real del hardware (robusto ante reconexiones del hub USB)
  const matchingByName = videoInputs.filter(
    (d) => d.deviceId !== excludedDeviceId && matchesExpectedCamera(roleCode, d.label),
  )

  if (matchingByName.length === 1) {
    return { status: 'matched', device: matchingByName[0], via: 'label_match' }
  }

  if (matchingByName.length > 1) {
    return {
      status: 'ambiguous',
      device: null,
      candidates: matchingByName,
      reason: `Se detectaron ${matchingByName.length} cámaras coincidentes con ${getRoleConfig(roleCode).expectedName}. Confirma manualmente cuál usar.`,
    }
  }

  // 3. No encontrada: nunca usar la cámara de la otra puerta ni la integrada automáticamente
  return {
    status: 'missing',
    device: null,
    candidates: videoInputs.filter(
      (d) => d.deviceId !== excludedDeviceId && !isForbiddenCameraForRole(roleCode, d.label),
    ),
    reason: `No se detectó ${getRoleConfig(roleCode).expectedName} para ${roleCode}. Revisa el hub USB.`,
  }
}
