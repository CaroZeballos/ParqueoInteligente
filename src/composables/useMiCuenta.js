import { onMounted, onUnmounted, ref } from 'vue'
import { apiRequest } from '../services/api'

export function useMiCuenta(pollIntervalMs = 0) {
  const cuenta = ref(null)
  const cargando = ref(true)
  const error = ref('')
  let timer = null

  async function cargarMiCuenta() {
    try {
      cuenta.value = await apiRequest('/mi-cuenta/resumen')
      error.value = ''
    } catch (err) {
      error.value = err.message || 'No se pudo cargar la información de tu cuenta.'
    } finally {
      cargando.value = false
    }
  }

  async function actualizarPerfil(payload) {
    const res = await apiRequest('/mi-cuenta/perfil', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    cuenta.value = res
    try {
      const raw = localStorage.getItem('parkiot_session')
      if (raw) {
        const parsed = JSON.parse(raw)
        parsed.nombre = res.nombre
        localStorage.setItem('parkiot_session', JSON.stringify(parsed))
      }
    } catch {
      // Ignorar si no existe sesión local editable
    }
    return res
  }

  async function agregarPlaca(placa) {
    const res = await apiRequest('/mi-cuenta/placas', {
      method: 'POST',
      body: JSON.stringify({ placa }),
    })
    await cargarMiCuenta()
    return res
  }

  async function actualizarPlaca(vehicleId, payload) {
    const res = await apiRequest(`/mi-cuenta/placas/${vehicleId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    await cargarMiCuenta()
    return res
  }

  async function desactivarPlaca(vehicleId) {
    const res = await apiRequest(`/mi-cuenta/placas/${vehicleId}`, {
      method: 'DELETE',
    })
    await cargarMiCuenta()
    return res
  }

  onMounted(() => {
    cargarMiCuenta()
    if (pollIntervalMs > 0) {
      timer = window.setInterval(cargarMiCuenta, pollIntervalMs)
    }
  })

  onUnmounted(() => {
    if (timer !== null) {
      window.clearInterval(timer)
    }
  })

  return {
    cuenta,
    cargando,
    error,
    cargarMiCuenta,
    actualizarPerfil,
    agregarPlaca,
    actualizarPlaca,
    desactivarPlaca,
  }
}
