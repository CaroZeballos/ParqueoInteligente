import { onMounted, onUnmounted, ref } from 'vue'
import { apiRequest } from '../services/api'

export function useEspacios(pollIntervalMs = 4000) {
  const espacios = ref([])
  const cargando = ref(true)
  const error = ref('')
  let timer = null

  async function cargarEspacios() {
    try {
      espacios.value = await apiRequest('/espacios')
      error.value = ''
    } catch (requestError) {
      error.value = requestError.message || 'No se pudo conectar con el backend.'
    } finally {
      cargando.value = false
    }
  }

  onMounted(() => {
    cargarEspacios()
    timer = window.setInterval(cargarEspacios, pollIntervalMs)
  })

  onUnmounted(() => {
    if (timer !== null) {
      window.clearInterval(timer)
    }
  })

  return { espacios, cargando, error, cargarEspacios }
}
