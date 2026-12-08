<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import CamaraQRScanner from '../components/CamaraQRScanner.vue'
import { useOperacion } from '../composables/useOperacion'

const {
  estado,
  cargando,
  error,
  escanearQREntrada,
  escanearQRSalida,
  confirmarPago,
  finalizarSalida,
  enviarOrdenBarrera,
  simularOrdenBarrera,
  actualizarEstadoCamara,
  simularIRDemo,
} = useOperacion()

const mensaje = ref('')
const errorAccion = ref('')
const deviceEntradaId = ref('')
const deviceSalidaId = ref('')
const labelEntrada = ref('')
const labelSalida = ref('')
const refCamEntrada = ref(null)
const refCamSalida = ref(null)
const pagoSalida = ref(null)
const confirmandoPago = ref(false)
const popupPuerta = ref(null)
const popupVideoRef = ref(null)
const activandoPopup = ref(false)
const errorPopup = ref('')

const adminNombre = computed(() => {
  try {
    const sesion = JSON.parse(localStorage.getItem('parkiot_session') || 'null')
    return sesion?.nombre || sesion?.correo || 'Administrador Parkeooo'
  } catch {
    return 'Administrador Parkeooo'
  }
})

const popupTitulo = computed(() =>
  popupPuerta.value === 'ENTRADA' ? 'Vehículo detectado en ENTRADA' : 'Vehículo detectado en SALIDA',
)

function referenciaCamara(puerta) {
  return puerta === 'ENTRADA' ? refCamEntrada.value : refCamSalida.value
}

async function mostrarCamaraPorIR(puerta) {
  popupPuerta.value = puerta
  errorPopup.value = ''
  activandoPopup.value = true
  await nextTick()
  try {
    const camara = referenciaCamara(puerta)
    if (!camara?.camaraActiva) {
      await camara?.iniciarCamara()
    }
    await nextTick()
    const stream = camara?.obtenerStream?.()
    if (stream && popupVideoRef.value) {
      popupVideoRef.value.srcObject = stream
      await popupVideoRef.value.play()
    } else {
      errorPopup.value = 'Chrome requiere activar o seleccionar la cámara manualmente.'
    }
  } catch (err) {
    errorPopup.value = err.message || 'No se pudo activar la cámara.'
  } finally {
    activandoPopup.value = false
  }
}

function cerrarPopupCamara() {
  if (popupVideoRef.value) popupVideoRef.value.srcObject = null
  popupPuerta.value = null
  errorPopup.value = ''
}

watch(
  () => estado.value?.configuracion?.ir_entrada_detectado,
  (detectado, anterior) => {
    if (detectado === true && anterior !== true) mostrarCamaraPorIR('ENTRADA')
  },
)

onMounted(() => {
  const puertaPendiente = sessionStorage.getItem('parkeooo_ir_popup_puerta')
  if (puertaPendiente === 'ENTRADA' || puertaPendiente === 'SALIDA') {
    sessionStorage.removeItem('parkeooo_ir_popup_puerta')
    mostrarCamaraPorIR(puertaPendiente)
  }
})

watch(
  () => estado.value?.configuracion?.ir_salida_detectado,
  (detectado, anterior) => {
    if (detectado === true && anterior !== true) mostrarCamaraPorIR('SALIDA')
  },
)

function onDispositivoCambiado({ codigo, deviceId, label }) {
  if (codigo === 'ENTRADA') {
    deviceEntradaId.value = deviceId || ''
    labelEntrada.value = label || ''
  } else {
    deviceSalidaId.value = deviceId || ''
    labelSalida.value = label || ''
  }
}

async function conectarAmbasCamaras() {
  mensaje.value = ''
  errorAccion.value = ''
  if (refCamEntrada.value) {
    await refCamEntrada.value.iniciarCamara()
  }
  // Breve pausa para evitar contención al abrir dos flujos UVC en el mismo hub USB
  await new Promise((resolve) => setTimeout(resolve, 350))
  if (refCamSalida.value) {
    await refCamSalida.value.iniciarCamara()
  }
}

function detenerAmbasCamaras() {
  refCamEntrada.value?.detenerCamara(true)
  refCamSalida.value?.detenerCamara(true)
}

const modo = computed(() => estado.value?.configuracion?.modo_operacion || 'REAL')
const camaraEntrada = computed(() => (estado.value?.camaras || []).find((c) => c.codigo === 'ENTRADA'))
const camaraSalida = computed(() => (estado.value?.camaras || []).find((c) => c.codigo === 'SALIDA'))
const entradas = computed(() => estado.value?.sesiones_recientes || [])
const salidas = computed(() =>
  (estado.value?.sesiones_recientes || []).filter((s) =>
    s.hora_solicitud_salida || ['ESPERANDO_PAGO', 'SALIDA_AUTORIZADA', 'FINALIZADA'].includes(s.estado),
  ),
)

function formatFechaHora(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('es-BO', { hour12: false })
}

async function onQREntrada({ qrTexto, origen, esSimulacion }) {
  mensaje.value = ''
  errorAccion.value = ''
  try {
    const res = await escanearQREntrada(qrTexto, origen, esSimulacion)
    cerrarPopupCamara()
    mensaje.value = res.mensaje
    refCamEntrada.value?.confirmarRegistro({
      ok: true,
      mensaje: res.mensaje,
      placa: res.sesion?.placa,
      sesionId: res.sesion?.id,
      orden: res.orden_barrera?.comando,
    })
  } catch (err) {
    errorAccion.value = err.message
    refCamEntrada.value?.confirmarRegistro({ ok: false, mensaje: err.message })
  }
}

async function onQRSalida({ qrTexto, origen, esSimulacion }) {
  mensaje.value = ''
  errorAccion.value = ''
  try {
    const res = await escanearQRSalida(qrTexto, origen, esSimulacion)
    cerrarPopupCamara()
    mensaje.value = res.mensaje
    refCamSalida.value?.confirmarRegistro({
      ok: true,
      mensaje: res.mensaje,
      placa: res.sesion?.placa,
      sesionId: res.sesion?.id,
      orden: res.orden_barrera?.comando,
    })
    if (res.sesion?.pago?.estado === 'PENDIENTE') {
      pagoSalida.value = {
        ...res.sesion.pago,
        sesionId: res.sesion.id,
        horaEntrada: res.sesion.hora_entrada,
        tiempoMinutos: res.sesion.tiempo_minutos,
      }
    } else if (res.orden_barrera?.comando === 'ABRIR_SALIDA' && res.sesion?.id) {
      await finalizarSalida(res.sesion.id)
      mensaje.value = `${res.mensaje}. Salida finalizada y espacio liberado.`
      refCamSalida.value?.confirmarRegistro({
        ok: true,
        mensaje: mensaje.value,
        placa: res.sesion.placa,
        sesionId: res.sesion.id,
        orden: res.orden_barrera.comando,
      })
    }
  } catch (err) {
    errorAccion.value = err.message
    refCamSalida.value?.confirmarRegistro({ ok: false, mensaje: err.message })
  }
}

async function onConfirmarPagoSalida() {
  if (!pagoSalida.value || confirmandoPago.value) return
  confirmandoPago.value = true
  errorAccion.value = ''
  try {
    const res = await confirmarPago(pagoSalida.value.id, adminNombre.value)
    await finalizarSalida(res.sesion.id)
    mensaje.value = `${res.mensaje}. Salida finalizada y espacio liberado.`
    refCamSalida.value?.confirmarRegistro({
      ok: true,
      mensaje: mensaje.value,
      placa: res.sesion?.placa,
      sesionId: res.sesion?.id,
      orden: res.orden_barrera?.comando,
    })
    pagoSalida.value = null
  } catch (err) {
    errorAccion.value = err.message
  } finally {
    confirmandoPago.value = false
  }
}

async function onEstadoCamara({ codigo, conectada, origen, error: camErr }) {
  try {
    await actualizarEstadoCamara(codigo, conectada, origen, camErr)
  } catch {
    // Silencioso si API no responde momentáneamente
  }
}

async function onSimularIR({ puerta, detectado }) {
  try {
    await simularIRDemo(puerta, detectado)
  } catch (err) {
    errorAccion.value = err.message
  }
}

async function onComandoBarrera(comando) {
  mensaje.value = ''
  errorAccion.value = ''
  try {
    const res = await enviarOrdenBarrera(comando)
    mensaje.value = `Orden ${res.comando} enviada (#${res.id}).`
  } catch (err) {
    errorAccion.value = err.message
  }
}

async function onSimularOrden(orderId) {
  mensaje.value = ''
  errorAccion.value = ''
  try {
    const res = await simularOrdenBarrera(orderId)
    mensaje.value = `Orden ${res.comando} marcada como ${res.estado}.`
  } catch (err) {
    errorAccion.value = err.message
  }
}

async function onFinalizarSalida(sesionId) {
  mensaje.value = ''
  errorAccion.value = ''
  try {
    const res = await finalizarSalida(sesionId)
    mensaje.value = `Salida finalizada para ${res.placa}.`
  } catch (err) {
    errorAccion.value = err.message
  }
}
</script>

<template>
  <ContenidoPanel
    titulo="Accesos QR, Cámaras y Barreras"
    descripcion="Lectura QR de entrada y salida, control seguro de servomotores y registro de movimientos."
  >
    <p v-if="cargando" class="text-sm text-stone-500">Cargando módulo de accesos…</p>
    <p v-if="error" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ error }}</p>
    <p v-if="mensaje" class="mb-4 rounded-xl bg-emerald-50 p-3 text-sm font-medium text-emerald-800">{{ mensaje }}</p>
    <p v-if="errorAccion" class="mb-4 rounded-xl bg-red-50 p-3 text-sm font-medium text-red-700">{{ errorAccion }}</p>

    <div v-if="estado" class="space-y-8">
      <!-- Cámaras -->
      <section class="space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#E8DFD9] bg-[#FAF8F6] px-4 py-3 text-xs">
          <div>
            <p class="font-bold text-[#29282B]">
              Asignación fija de cámaras USB (guardada automáticamente)
            </p>
            <p class="mt-0.5 text-[#5E5558]">
              <strong>ENTRADA:</strong> {{ labelEntrada || 'GENERAL WEBCAM' }} ·
              <strong>SALIDA:</strong> {{ labelSalida || 'Logitech HD Pro Webcam C920' }}
            </p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <span
              class="rounded-full px-2.5 py-1 text-[11px] font-bold"
              :class="refCamEntrada?.camaraActiva && refCamSalida?.camaraActiva ? 'bg-[#EDF4EE] text-[#64816C]' : 'bg-stone-200 text-stone-700'"
            >
              {{ refCamEntrada?.camaraActiva && refCamSalida?.camaraActiva ? 'Ambas activas simultáneamente' : 'Modo individual / esperando conexión' }}
            </span>
            <button
              type="button"
              class="rounded-xl bg-[#481C2B] px-3 py-2 text-xs font-semibold text-white hover:bg-[#603044]"
              @click="conectarAmbasCamaras"
            >
              Conectar ambas cámaras
            </button>
            <button
              type="button"
              class="rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs font-semibold text-[#29282B] hover:bg-stone-100"
              @click="detenerAmbasCamaras"
            >
              Detener ambas
            </button>
          </div>
        </div>

        <div class="grid gap-4 lg:grid-cols-2">
          <CamaraQRScanner
            ref="refCamEntrada"
            titulo="Cámara de Entrada · GENERAL WEBCAM"
            codigo="ENTRADA"
            :modo-operacion="modo"
            :camara-estado="camaraEntrada"
            :ir-detectado="estado.configuracion.ir_entrada_detectado"
            :dispositivo-excluido="deviceSalidaId"
            @qr-detectado="onQREntrada"
            @estado-camara="onEstadoCamara"
            @simular-ir="onSimularIR"
            @dispositivo-cambiado="onDispositivoCambiado"
          />
          <CamaraQRScanner
            ref="refCamSalida"
            titulo="Cámara de Salida · Logitech HD 1080p (C920)"
            codigo="SALIDA"
            :modo-operacion="modo"
            :camara-estado="camaraSalida"
            :ir-detectado="estado.configuracion.ir_salida_detectado"
            :dispositivo-excluido="deviceEntradaId"
            @qr-detectado="onQRSalida"
            @estado-camara="onEstadoCamara"
            @simular-ir="onSimularIR"
            @dispositivo-cambiado="onDispositivoCambiado"
          />
        </div>
      </section>

      <!-- Control de Barreras -->
      <section class="rounded-2xl border border-[#E8DFD9] bg-[#FAF8F6] p-5">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="font-bold text-[#29282B]">Control de Barreras (ESP32 #3: Servos GPIO18 / GPIO19)</h2>
            <p class="text-xs text-[#817579]">
              El cierre se bloquea automáticamente si el sensor IR detecta un vehículo en el paso.
            </p>
          </div>
          <div class="flex flex-wrap gap-2">
            <button type="button" class="rounded-xl bg-[#64816C] px-3 py-2 text-xs font-bold text-white" @click="onComandoBarrera('ABRIR_ENTRADA')">ABRIR_ENTRADA</button>
            <button type="button" class="rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs font-bold text-[#29282B]" @click="onComandoBarrera('CERRAR_ENTRADA')">CERRAR_ENTRADA</button>
            <button type="button" class="rounded-xl bg-[#481C2B] px-3 py-2 text-xs font-bold text-white" @click="onComandoBarrera('ABRIR_SALIDA')">ABRIR_SALIDA</button>
            <button type="button" class="rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs font-bold text-[#29282B]" @click="onComandoBarrera('CERRAR_SALIDA')">CERRAR_SALIDA</button>
          </div>
        </div>

        <div class="mt-4 overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="border-b border-stone-200 text-stone-500">
              <tr>
                <th class="py-2">ID</th>
                <th class="py-2">Comando</th>
                <th class="py-2">Estado</th>
                <th class="py-2">Modo</th>
                <th class="py-2">Detalle</th>
                <th class="py-2">Confirmado</th>
                <th v-if="modo === 'DEMO'" class="py-2 text-right">Demo</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="o in estado.ordenes_barrera.slice(0, 8)" :key="o.id" class="border-b border-stone-100">
                <td class="py-2">#{{ o.id }}</td>
                <td class="py-2 font-bold">{{ o.comando }}</td>
                <td class="py-2">
                  <span
                    class="rounded-full px-2 py-0.5 font-semibold"
                    :class="o.estado === 'EJECUTADA' ? 'bg-emerald-50 text-emerald-700' : o.estado === 'PENDIENTE' ? 'bg-amber-50 text-amber-800' : 'bg-stone-200 text-stone-700'"
                  >
                    {{ o.estado }}
                  </span>
                </td>
                <td class="py-2">{{ o.modo_operacion }}</td>
                <td class="py-2 text-stone-500">{{ o.detalle || '—' }}</td>
                <td class="py-2 text-stone-500">{{ formatFechaHora(o.confirmado_en) }}</td>
                <td v-if="modo === 'DEMO'" class="py-2 text-right">
                  <button
                    v-if="o.estado === 'PENDIENTE'"
                    type="button"
                    class="rounded-lg bg-amber-600 px-2 py-1 text-[11px] font-semibold text-white"
                    @click="onSimularOrden(o.id)"
                  >
                    Simular ejecución
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Entradas -->
      <section>
        <h2 class="mb-3 text-lg font-bold text-[#29282B]">Entradas registradas</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="border-b border-stone-200 uppercase text-stone-500">
              <tr>
                <th class="p-2.5">Placa</th>
                <th class="p-2.5">Fecha y hora</th>
                <th class="p-2.5">Tipo de usuario</th>
                <th class="p-2.5">Espacio</th>
                <th class="p-2.5">Estado de ingreso</th>
                <th class="p-2.5">Modo</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in entradas" :key="`in-${s.id}`" class="border-b border-stone-100">
                <td class="p-2.5 font-bold text-[#29282B]">{{ s.placa }}</td>
                <td class="p-2.5">{{ formatFechaHora(s.hora_entrada) }}</td>
                <td class="p-2.5 capitalize">{{ s.tipo_usuario }}</td>
                <td class="p-2.5 font-semibold">{{ s.espacio_codigo || 'Buscando…' }}</td>
                <td class="p-2.5">{{ s.estado }}</td>
                <td class="p-2.5">{{ s.modo_operacion }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Salidas -->
      <section>
        <h2 class="mb-3 text-lg font-bold text-[#29282B]">Salidas y autorización</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="border-b border-stone-200 uppercase text-stone-500">
              <tr>
                <th class="p-2.5">Placa</th>
                <th class="p-2.5">Entrada</th>
                <th class="p-2.5">Solicitud salida</th>
                <th class="p-2.5">Tiempo</th>
                <th class="p-2.5">Monto</th>
                <th class="p-2.5">Autorización</th>
                <th class="p-2.5 text-right">Acción</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in salidas" :key="`out-${s.id}`" class="border-b border-stone-100">
                <td class="p-2.5 font-bold text-[#29282B]">{{ s.placa }}</td>
                <td class="p-2.5">{{ formatFechaHora(s.hora_entrada) }}</td>
                <td class="p-2.5">{{ formatFechaHora(s.hora_solicitud_salida) }}</td>
                <td class="p-2.5">{{ s.tiempo_minutos ? `${s.tiempo_minutos} min` : '—' }}</td>
                <td class="p-2.5 font-semibold">
                  {{ s.pago ? `${s.pago.monto_bs.toFixed(2)} ${s.pago.moneda}` : '—' }}
                </td>
                <td class="p-2.5 font-semibold">{{ s.estado }}</td>
                <td class="p-2.5 text-right">
                  <button
                    v-if="s.estado === 'SALIDA_AUTORIZADA'"
                    type="button"
                    class="rounded-lg bg-[#64816C] px-2.5 py-1 font-semibold text-white hover:bg-[#536d5a]"
                    @click="onFinalizarSalida(s.id)"
                  >
                    Finalizar salida
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>

    <Teleport to="body">
      <div
        v-if="popupPuerta"
        class="fixed inset-0 z-[90] flex items-center justify-center bg-black/70 p-4"
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-camara-ir"
      >
        <div class="w-full max-w-3xl rounded-2xl bg-white p-5 shadow-2xl">
          <div class="flex items-start justify-between gap-4">
            <div>
              <p class="text-xs font-bold uppercase tracking-wider text-[#8B7C7E]">Sensor IR activado</p>
              <h2 id="titulo-camara-ir" class="text-xl font-bold text-[#29282B]">{{ popupTitulo }}</h2>
              <p class="text-sm text-[#817579]">Coloca el QR frente a la cámara para registrarlo.</p>
            </div>
            <button
              type="button"
              class="rounded-lg border border-stone-300 px-3 py-1.5 text-sm font-semibold text-[#5E5558]"
              @click="cerrarPopupCamara"
            >
              Cerrar
            </button>
          </div>

          <div class="mt-4 flex aspect-video items-center justify-center overflow-hidden rounded-xl bg-black">
            <video ref="popupVideoRef" class="h-full w-full object-contain" muted playsinline></video>
          </div>

          <p v-if="activandoPopup" class="mt-3 text-center text-sm font-semibold text-[#64816C]">
            Activando cámara {{ popupPuerta }}…
          </p>
          <div v-if="errorPopup" class="mt-3 rounded-xl bg-amber-50 p-3 text-center text-sm text-amber-900">
            <p>{{ errorPopup }}</p>
            <button
              type="button"
              class="mt-2 rounded-lg bg-[#481C2B] px-4 py-2 font-semibold text-white"
              @click="mostrarCamaraPorIR(popupPuerta)"
            >
              Activar cámara
            </button>
          </div>
        </div>
      </div>

      <div
        v-if="pagoSalida"
        class="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 p-4"
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-pago-salida"
      >
        <div class="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
          <div class="text-center">
            <p class="text-xs font-bold uppercase tracking-wider text-[#8B7C7E]">Salida detectada</p>
            <h2 id="titulo-pago-salida" class="mt-1 text-2xl font-bold text-[#29282B]">
              Confirmar pago
            </h2>
            <p class="mt-1 text-sm text-[#817579]">Placa {{ pagoSalida.placa }}</p>
          </div>

          <div class="mt-5 space-y-2 rounded-xl bg-[#FAF8F6] p-4 text-sm text-[#5E5558]">
            <div class="flex justify-between gap-4">
              <span>Hora de entrada</span>
              <strong class="text-right text-[#29282B]">{{ formatFechaHora(pagoSalida.horaEntrada) }}</strong>
            </div>
            <div class="flex justify-between gap-4">
              <span>Tiempo estacionado</span>
              <strong class="text-[#29282B]">{{ pagoSalida.tiempoMinutos }} min</strong>
            </div>
            <div class="flex justify-between gap-4 border-t border-stone-200 pt-3 text-lg">
              <span class="font-bold text-[#29282B]">Total</span>
              <strong class="text-[#481C2B]">{{ pagoSalida.monto_bs.toFixed(2) }} {{ pagoSalida.moneda }}</strong>
            </div>
          </div>

          <p class="mt-4 text-center text-xs text-[#817579]">
            Al confirmar se registrará el pago y se autorizará la barrera de salida.
          </p>

          <div class="mt-5 grid grid-cols-2 gap-3">
            <button
              type="button"
              class="rounded-xl border border-stone-300 px-4 py-2.5 text-sm font-semibold text-[#5E5558] hover:bg-stone-50"
              :disabled="confirmandoPago"
              @click="pagoSalida = null"
            >
              Cancelar
            </button>
            <button
              type="button"
              class="rounded-xl bg-[#481C2B] px-4 py-2.5 text-sm font-bold text-white hover:bg-[#603044] disabled:opacity-60"
              :disabled="confirmandoPago"
              @click="onConfirmarPagoSalida"
            >
              {{ confirmandoPago ? 'Confirmando…' : 'Confirmar pago' }}
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </ContenidoPanel>
</template>
