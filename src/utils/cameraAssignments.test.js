import assert from 'node:assert/strict'
import test from 'node:test'
import {
  isForbiddenCameraForRole,
  loadSavedCamera,
  resolveCameraForRole,
  saveCameraAssignment,
} from './cameraAssignments.js'

function createMemoryStorage() {
  const map = new Map()
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
  }
}

const SAMPLE_DEVICES = [
  { deviceId: 'mac-id-1', label: 'MacBook Pro Camera (Built-in)' },
  { deviceId: 'usb-c920-1', label: 'HD Pro Webcam C920 (046d:082d)' },
  { deviceId: 'usb-gen-1', label: 'GENERAL WEBCAM (1b3f:2002)' },
]

test('asigna GENERAL WEBCAM a ENTRADA y C920 a SALIDA sin intercambiarlas', () => {
  const entrada = resolveCameraForRole('ENTRADA', SAMPLE_DEVICES, null, '')
  const salida = resolveCameraForRole('SALIDA', SAMPLE_DEVICES, null, '')

  assert.equal(entrada.status, 'matched')
  assert.equal(entrada.device.deviceId, 'usb-gen-1')

  assert.equal(salida.status, 'matched')
  assert.equal(salida.device.deviceId, 'usb-c920-1')
})

test('persiste asignacion y re-identifica por nombre si cambia el deviceId al reconectar el hub USB', () => {
  const storage = createMemoryStorage()
  saveCameraAssignment('ENTRADA', SAMPLE_DEVICES[2], false, storage)
  saveCameraAssignment('SALIDA', SAMPLE_DEVICES[1], false, storage)

  const rotatedDevices = [
    { deviceId: 'mac-id-1', label: 'MacBook Pro Camera (Built-in)' },
    { deviceId: 'usb-gen-reconnected-99', label: 'GENERAL WEBCAM (1b3f:2002)' },
    { deviceId: 'usb-c920-reconnected-77', label: 'HD Pro Webcam C920 (046d:082d)' },
  ]

  const entrada = resolveCameraForRole('ENTRADA', rotatedDevices, loadSavedCamera('ENTRADA', storage), '')
  const salida = resolveCameraForRole('SALIDA', rotatedDevices, loadSavedCamera('SALIDA', storage), '')

  assert.equal(entrada.status, 'matched')
  assert.equal(entrada.device.deviceId, 'usb-gen-reconnected-99')
  assert.equal(salida.status, 'matched')
  assert.equal(salida.device.deviceId, 'usb-c920-reconnected-77')
})

test('nunca intercambia cámaras si la esperada está desconectada o si un ID guardado apunta a la cámara prohibida', () => {
  assert.equal(isForbiddenCameraForRole('ENTRADA', 'HD Pro Webcam C920 (046d:082d)'), true)
  assert.equal(isForbiddenCameraForRole('SALIDA', 'GENERAL WEBCAM (1b3f:2002)'), true)

  const onlyC920 = [
    { deviceId: 'mac-id-1', label: 'MacBook Pro Camera (Built-in)' },
    { deviceId: 'usb-c920-1', label: 'HD Pro Webcam C920 (046d:082d)' },
  ]
  const entradaMissing = resolveCameraForRole(
    'ENTRADA',
    onlyC920,
    { deviceId: 'usb-c920-1', label: 'HD Pro Webcam C920 (046d:082d)' },
    'usb-c920-1',
  )
  assert.equal(entradaMissing.status, 'missing')
  assert.equal(entradaMissing.device, null)
})

test('solicita confirmacion si existen dos camaras con nombre ambiguo', () => {
  const ambiguous = [
    { deviceId: 'gen-a', label: 'GENERAL WEBCAM (1b3f:2002)' },
    { deviceId: 'gen-b', label: 'GENERAL WEBCAM (1b3f:2002)' },
  ]
  const res = resolveCameraForRole('ENTRADA', ambiguous, null, '')
  assert.equal(res.status, 'ambiguous')
  assert.equal(res.candidates.length, 2)
})
