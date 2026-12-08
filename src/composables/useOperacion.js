import { onMounted, onUnmounted, ref } from 'vue'
import { apiRequest } from '../services/api'

export function useOperacion(pollIntervalMs = 2500) {
  const estado = ref(null)
  const cargando = ref(true)
  const error = ref('')
  let timer = null

  async function cargarEstado() {
    try {
      estado.value = await apiRequest('/operacion/estado')
      error.value = ''
    } catch (err) {
      error.value = err.message || 'No se pudo consultar el estado operativo.'
    } finally {
      cargando.value = false
    }
  }

  async function cambiarModo(modo) {
    await apiRequest('/operacion/configuracion', {
      method: 'PATCH',
      body: JSON.stringify({ modo_operacion: modo }),
    })
    await cargarEstado()
  }

  async function actualizarTarifa(payload) {
    await apiRequest('/operacion/configuracion', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    await cargarEstado()
  }

  async function escanearQREntrada(qrTexto, origen = 'WEB_CAMARA', esSimulacion = false) {
    const res = await apiRequest('/operacion/entrada/qr', {
      method: 'POST',
      body: JSON.stringify({
        qr_texto: qrTexto,
        origen,
        es_simulacion: esSimulacion,
      }),
    })
    await cargarEstado()
    return res
  }

  async function escanearQRSalida(qrTexto, origen = 'WEB_CAMARA', esSimulacion = false) {
    const res = await apiRequest('/operacion/salida/qr', {
      method: 'POST',
      body: JSON.stringify({
        qr_texto: qrTexto,
        origen,
        es_simulacion: esSimulacion,
      }),
    })
    await cargarEstado()
    return res
  }

  async function asignarEspacio(sesionId, espacioId) {
    const res = await apiRequest(`/operacion/sesiones/${sesionId}/asignar-espacio`, {
      method: 'POST',
      body: JSON.stringify({ espacio_id: espacioId }),
    })
    await cargarEstado()
    return res
  }

  async function confirmarPago(pagoId, confirmadoPor = 'Administrador Parkeooo') {
    const res = await apiRequest(`/operacion/pagos/${pagoId}/confirmar`, {
      method: 'POST',
      body: JSON.stringify({ confirmado_por: confirmadoPor }),
    })
    await cargarEstado()
    return res
  }

  async function finalizarSalida(sesionId) {
    const res = await apiRequest(`/operacion/salida/finalizar/${sesionId}`, {
      method: 'POST',
    })
    await cargarEstado()
    return res
  }

  async function agregarAccesoEspecial(payload) {
    const res = await apiRequest('/operacion/accesos-especiales', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    await cargarEstado()
    return res
  }

  async function eliminarAccesoEspecial(id) {
    await apiRequest(`/operacion/accesos-especiales/${id}`, {
      method: 'DELETE',
    })
    await cargarEstado()
  }

  async function enviarOrdenBarrera(comando, sesionId = null, forzarCierre = false) {
    const res = await apiRequest('/operacion/barreras/comandos', {
      method: 'POST',
      body: JSON.stringify({
        comando,
        sesion_id: sesionId,
        forzar_cierre: forzarCierre,
      }),
    })
    await cargarEstado()
    return res
  }

  async function simularOrdenBarrera(orderId) {
    const res = await apiRequest(`/operacion/barreras/comandos/${orderId}/simular`, {
      method: 'POST',
    })
    await cargarEstado()
    return res
  }

  async function actualizarEstadoCamara(codigo, conectada, origen = 'WEB_CAMARA', ultimoError = null) {
    await apiRequest('/operacion/camaras/estado', {
      method: 'POST',
      body: JSON.stringify({
        codigo,
        conectada,
        origen,
        ultimo_error: ultimoError,
      }),
    })
    await cargarEstado()
  }

  async function simularSensorDemo(espacioId, distanciaCm, lecturaValida = true) {
    const res = await apiRequest('/operacion/demo/sensor', {
      method: 'POST',
      body: JSON.stringify({
        espacio_id: espacioId,
        distancia_cm: distanciaCm,
        lectura_valida: lecturaValida,
      }),
    })
    await cargarEstado()
    return res
  }

  async function simularIRDemo(puerta, detectado) {
    await apiRequest('/operacion/demo/ir', {
      method: 'POST',
      body: JSON.stringify({ puerta, detectado }),
    })
    await cargarEstado()
  }

  onMounted(() => {
    cargarEstado()
    timer = window.setInterval(cargarEstado, pollIntervalMs)
  })

  onUnmounted(() => {
    if (timer !== null) {
      window.clearInterval(timer)
    }
  })

  return {
    estado,
    cargando,
    error,
    cargarEstado,
    cambiarModo,
    actualizarTarifa,
    escanearQREntrada,
    escanearQRSalida,
    asignarEspacio,
    confirmarPago,
    finalizarSalida,
    agregarAccesoEspecial,
    eliminarAccesoEspecial,
    enviarOrdenBarrera,
    simularOrdenBarrera,
    actualizarEstadoCamara,
    simularSensorDemo,
    simularIRDemo,
  }
}
