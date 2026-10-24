import { onMounted, onUnmounted, ref } from 'vue'
import { apiRequest } from '../services/api'

export function useEstadisticas(pollIntervalMs = 4000) {
  const vehiculosHoy = ref(0)
  const errorEstadisticas = ref('')
  let timer = null

  async function cargarEstadisticas() {
    try {
      const data = await apiRequest('/estadisticas')
      vehiculosHoy.value = data.vehiculos_hoy
      errorEstadisticas.value = ''
    } catch (requestError) {
      errorEstadisticas.value = requestError.message || 'No se pudieron consultar las estadísticas.'
    }
  }

  onMounted(() => {
    cargarEstadisticas()
    timer = window.setInterval(cargarEstadisticas, pollIntervalMs)
  })

  onUnmounted(() => {
    if (timer !== null) {
      window.clearInterval(timer)
    }
  })

  return { vehiculosHoy, errorEstadisticas, cargarEstadisticas }
}
