<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { Camera, CameraOff, Lock, RotateCw, ScanQrCode, Unlock } from 'lucide-vue-next'
import {
  getRoleConfig,
  isForbiddenCameraForRole,
  loadSavedCamera,
  resolveCameraForRole,
  saveCameraAssignment,
} from '../utils/cameraAssignments'

const props = defineProps({
  titulo: { type: String, required: true },
  codigo: { type: String, required: true }, // 'ENTRADA' | 'SALIDA'
  modoOperacion: { type: String, default: 'REAL' },
  camaraEstado: { type: Object, default: null },
  irDetectado: { type: Boolean, default: false },
  dispositivoExcluido: { type: String, default: '' },
})

const emit = defineEmits(['qr-detectado', 'estado-camara', 'simular-ir', 'dispositivo-cambiado'])

const roleCfg = computed(() => getRoleConfig(props.codigo))

const videoRef = ref(null)
const dispositivos = ref([])
const dispositivoSeleccionado = ref('')
const etiquetaAsignada = ref('')
const estadoResolucion = ref('needs_permission') // matched | saved_pending_label | needs_permission | ambiguous | missing
const candidatosAmbiguos = ref([])
const asignacionBloqueada = ref(true)
const camaraActiva = ref(false)
const soportaBarcode = typeof window !== 'undefined' && 'BarcodeDetector' in window
const qrManual = ref('')
const errorLocal = ref('')
const mensajeLocal = ref('')
const lecturaPendiente = ref(false)
const ultimoRegistro = ref(null)

let mediaStream = null
let scanTimer = null
let detector = null
let ultimoTexto = ''
let ultimoEnvioMs = 0

function aplicarResolucion(inputs) {
  const saved = loadSavedCamera(props.codigo)
  const res = resolveCameraForRole(props.codigo, inputs, saved, props.dispositivoExcluido)
  estadoResolucion.value = res.status

  if (res.status === 'matched' || res.status === 'saved_pending_label') {
    dispositivoSeleccionado.value = res.device.deviceId
    etiquetaAsignada.value = res.device.label || saved?.label || roleCfg.value.expectedName
    candidatosAmbiguos.value = []
    if (res.status === 'matched') {
      saveCameraAssignment(props.codigo, res.device, Boolean(saved?.manualConfirmed && res.via === 'saved_id'))
    }
    emit('dispositivo-cambiado', {
      codigo: props.codigo,
      deviceId: res.device.deviceId,
      label: etiquetaAsignada.value,
    })
  } else if (res.status === 'ambiguous') {
    candidatosAmbiguos.value = res.candidates || []
    errorLocal.value = res.reason
  } else if (res.status === 'missing') {
    dispositivoSeleccionado.value = ''
    etiquetaAsignada.value = ''
    candidatosAmbiguos.value = res.candidates || []
    errorLocal.value = res.reason
    emit('dispositivo-cambiado', { codigo: props.codigo, deviceId: '', label: '' })
  } else {
    etiquetaAsignada.value = saved?.label || roleCfg.value.expectedName
  }
  return res
}

async function listarCamaras() {
  if (!navigator?.mediaDevices?.enumerateDevices) return []
  try {
    const devs = await navigator.mediaDevices.enumerateDevices()
    const inputs = devs.filter((d) => d.kind === 'videoinput')
    dispositivos.value = inputs
    aplicarResolucion(inputs)
    return inputs
  } catch {
    return []
  }
}

function confirmarCandidatoManual(dev) {
  if (!dev?.deviceId) return
  if (dev.deviceId === props.dispositivoExcluido) {
    errorLocal.value = 'Esa cámara pertenece a la otra puerta. No se permite usar la misma cámara.'
    return
  }
  const confirmado = window.confirm(
    `¿Confirmas asignar "${dev.label || dev.deviceId}" exclusivamente para ${props.codigo}?`,
  )
  if (!confirmado) return

  saveCameraAssignment(props.codigo, dev, true)
  dispositivoSeleccionado.value = dev.deviceId
  etiquetaAsignada.value = dev.label || roleCfg.value.expectedName
  estadoResolucion.value = 'matched'
  candidatosAmbiguos.value = []
  errorLocal.value = ''
  asignacionBloqueada.value = true
  emit('dispositivo-cambiado', {
    codigo: props.codigo,
    deviceId: dev.deviceId,
    label: etiquetaAsignada.value,
  })
}

async function abrirStreamExacto(deviceId) {
  return navigator.mediaDevices.getUserMedia({
    video: {
      deviceId: { exact: deviceId },
      // 640x480 @ 15fps permite operar ambas cámaras USB simultáneamente en un hub USB 2.0
      width: { ideal: 640 },
      height: { ideal: 480 },
      frameRate: { ideal: 15, max: 20 },
    },
  })
}

async function iniciarCamara() {
  errorLocal.value = ''
  mensajeLocal.value = ''
  if (!navigator?.mediaDevices?.getUserMedia) {
    errorLocal.value = 'El navegador no soporta acceso a cámara (getUserMedia). Abre Parkeooo en Chrome en http://localhost:5173.'
    emit('estado-camara', { codigo: props.codigo, conectada: false, origen: 'DESCONECTADA', error: errorLocal.value })
    return
  }

  detenerCamara(false)

  try {
    let inputs = await listarCamaras()
    let hasLabels = inputs.some((d) => Boolean(d.label && d.label.trim()))

    // Si Chrome aún no otorgó permisos (etiquetas vacías), solicita permiso una vez para identificar nombres reales
    if (!hasLabels) {
      const temp = await navigator.mediaDevices.getUserMedia({ video: true })
      temp.getTracks().forEach((t) => t.stop())
      inputs = await listarCamaras()
      hasLabels = inputs.some((d) => Boolean(d.label && d.label.trim()))
    }

    const res = aplicarResolucion(inputs)
    if (!res.device?.deviceId) {
      errorLocal.value = res.reason || `No se pudo identificar ${roleCfg.value.expectedName} para ${props.codigo}.`
      emit('estado-camara', { codigo: props.codigo, conectada: false, origen: 'DESCONECTADA', error: errorLocal.value })
      return
    }

    if (props.dispositivoExcluido && res.device.deviceId === props.dispositivoExcluido) {
      errorLocal.value = 'La cámara resuelta está asignada a la otra puerta. No se abrirá para evitar intercambio.'
      emit('estado-camara', { codigo: props.codigo, conectada: false, origen: 'DESCONECTADA', error: errorLocal.value })
      return
    }

    let stream = await abrirStreamExacto(res.device.deviceId)
    const track = stream.getVideoTracks()[0]
    const openedLabel = track?.label || res.device.label || ''

    // Verificación estricta: si el navegador abrió una cámara prohibida para este rol, detener inmediatamente
    const saved = loadSavedCamera(props.codigo)
    if (isForbiddenCameraForRole(props.codigo, openedLabel) && !saved?.manualConfirmed) {
      stream.getTracks().forEach((t) => t.stop())
      errorLocal.value = `Bloqueado: se abrió "${openedLabel}", que no corresponde a ${props.codigo} (${roleCfg.value.expectedName}).`
      emit('estado-camara', { codigo: props.codigo, conectada: false, origen: 'DESCONECTADA', error: errorLocal.value })
      return
    }

    mediaStream = stream
    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream
      await videoRef.value.play()
    }

    const activeId = track?.getSettings?.().deviceId || res.device.deviceId
    dispositivoSeleccionado.value = activeId
    etiquetaAsignada.value = openedLabel || roleCfg.value.expectedName
    saveCameraAssignment(
      props.codigo,
      { deviceId: activeId, label: openedLabel },
      Boolean(saved?.manualConfirmed),
    )
    emit('dispositivo-cambiado', {
      codigo: props.codigo,
      deviceId: activeId,
      label: etiquetaAsignada.value,
    })

    camaraActiva.value = true
    if (soportaBarcode) {
      detector = new window.BarcodeDetector({ formats: ['qr_code'] })
      scanTimer = window.setInterval(escanearFrame, 450)
      mensajeLocal.value = `${etiquetaAsignada.value} activa y escaneando QR para ${props.codigo}.`
    } else {
      mensajeLocal.value = `${etiquetaAsignada.value} activa. Este navegador no soporta BarcodeDetector nativo (usa Chrome o Modo Demo).`
    }

    emit('estado-camara', { codigo: props.codigo, conectada: true, origen: 'WEB_CAMARA', error: null })
  } catch (err) {
    errorLocal.value = err.message || `No se pudo iniciar ${roleCfg.value.expectedName}.`
    camaraActiva.value = false
    emit('estado-camara', { codigo: props.codigo, conectada: false, origen: 'DESCONECTADA', error: errorLocal.value })
  }
}

function detenerCamara(notificar = true) {
  if (scanTimer !== null) {
    window.clearInterval(scanTimer)
    scanTimer = null
  }
  if (mediaStream) {
    mediaStream.getTracks().forEach((t) => t.stop())
    mediaStream = null
  }
  if (videoRef.value) {
    videoRef.value.srcObject = null
  }
  camaraActiva.value = false
  if (notificar) {
    emit('estado-camara', { codigo: props.codigo, conectada: false, origen: 'DESCONECTADA', error: null })
  }
}

async function escanearFrame() {
  if (lecturaPendiente.value || !detector || !videoRef.value || videoRef.value.readyState < 2) return
  try {
    const results = await detector.detect(videoRef.value)
    if (results.length > 0) {
      const raw = (results[0].rawValue || '').trim()
      const now = Date.now()
      if (raw && (raw !== ultimoTexto || now - ultimoEnvioMs > 4000)) {
        ultimoTexto = raw
        ultimoEnvioMs = now
        lecturaPendiente.value = true
        ultimoRegistro.value = null
        mensajeLocal.value = `QR detectado en ${props.codigo}. Registrando en el sistema…`
        emit('qr-detectado', { qrTexto: raw, origen: 'WEB_CAMARA', esSimulacion: false })
      }
    }
  } catch (err) {
    errorLocal.value = err.message || 'Error decodificando QR'
  }
}

function enviarManualDemo() {
  if (!qrManual.value.trim()) {
    errorLocal.value = 'Ingresa el texto del QR para simular.'
    return
  }
  errorLocal.value = ''
  emit('qr-detectado', {
    qrTexto: qrManual.value.trim(),
    origen: 'DEMO',
    esSimulacion: true,
  })
}

function reintentarLectura() {
  ultimoTexto = ''
  ultimoEnvioMs = 0
  lecturaPendiente.value = false
  ultimoRegistro.value = null
  errorLocal.value = ''
  mensajeLocal.value = `Listo para nueva lectura QR en ${props.codigo}.`
}

function confirmarRegistro({ ok, mensaje, placa = '', sesionId = null, orden = '' }) {
  lecturaPendiente.value = false
  if (ok) {
    errorLocal.value = ''
    ultimoRegistro.value = { placa, sesionId, orden }
    mensajeLocal.value = mensaje || `QR de ${placa} registrado correctamente.`
    return
  }
  errorLocal.value = mensaje || 'El QR fue leído, pero no pudo registrarse.'
  mensajeLocal.value = ''
  // Permite volver a leer inmediatamente el mismo QR después de corregir el error.
  ultimoTexto = ''
  ultimoEnvioMs = 0
}

function onDeviceChange() {
  listarCamaras()
}

watch(
  () => props.dispositivoExcluido,
  () => {
    if (!camaraActiva.value && dispositivos.value.length > 0) {
      aplicarResolucion(dispositivos.value)
    }
  },
)

onMounted(() => {
  listarCamaras()
  navigator?.mediaDevices?.addEventListener?.('devicechange', onDeviceChange)
})

onUnmounted(() => {
  navigator?.mediaDevices?.removeEventListener?.('devicechange', onDeviceChange)
  detenerCamara(false)
})

defineExpose({
  iniciarCamara,
  detenerCamara,
  confirmarRegistro,
  obtenerStream: () => mediaStream,
  camaraActiva,
})
</script>

<template>
  <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2">
        <span class="rounded-xl bg-[#F6F3F0] p-2.5 text-[#481C2B]">
          <Camera v-if="camaraActiva" :size="20" />
          <CameraOff v-else :size="20" />
        </span>
        <div>
          <div class="flex items-center gap-2">
            <h3 class="font-bold text-[#29282B]">{{ titulo }}</h3>
            <span
              class="rounded-full px-2 py-0.5 text-[10px] font-bold uppercase"
              :class="codigo === 'ENTRADA' ? 'bg-[#EDF4EE] text-[#64816C]' : 'bg-[#F8EDEF] text-[#481C2B]'"
            >
              {{ codigo }}
            </span>
          </div>
          <p class="text-xs text-[#817579]">
            Asignada: <strong class="text-[#29282B]">{{ roleCfg.expectedHint }}</strong>
          </p>
          <p class="text-xs text-[#817579]">
            Estado:
            <strong :class="camaraActiva || camaraEstado?.conectada ? 'text-[#64816C]' : 'text-stone-500'">
              {{ camaraActiva ? 'Activa en Chrome' : camaraEstado?.conectada ? `Conectada (${camaraEstado.origen})` : 'Desconectada' }}
            </strong>
            · IR:
            <strong :class="irDetectado ? 'text-[#481C2B]' : 'text-[#64816C]'">
              {{ irDetectado ? 'VEHÍCULO DETECTADO' : 'LIBRE' }}
            </strong>
          </p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <button
          v-if="!camaraActiva"
          type="button"
          class="rounded-xl bg-[#481C2B] px-3 py-2 text-xs font-semibold text-white hover:bg-[#603044]"
          @click="iniciarCamara"
        >
          Conectar cámara
        </button>
        <button
          v-else
          type="button"
          class="rounded-xl border border-stone-300 px-3 py-2 text-xs font-semibold text-[#29282B] hover:bg-stone-100"
          @click="detenerCamara(true)"
        >
          Desconectar
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-xl border border-[#E8DFD9] px-3 py-2 text-xs font-medium text-[#5E5558] hover:bg-[#F6F3F0]"
          @click="reintentarLectura"
        >
          <RotateCw :size="14" /> Reintentar QR
        </button>
      </div>
    </div>

    <!-- Hardware bloqueado por rol -->
    <div class="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#E8DFD9] bg-[#FAF8F6] px-3 py-2 text-xs">
      <div class="truncate">
        <span class="text-[#8B7C7E]">Dispositivo fijo:</span>
        <strong class="ml-1 text-[#29282B]">{{ etiquetaAsignada || roleCfg.expectedName }}</strong>
        <span
          v-if="estadoResolucion === 'matched'"
          class="ml-2 rounded-full bg-[#EDF4EE] px-2 py-0.5 text-[10px] font-bold text-[#64816C]"
        >
          Fijada
        </span>
        <span
          v-else-if="estadoResolucion === 'missing'"
          class="ml-2 rounded-full bg-red-100 px-2 py-0.5 text-[10px] font-bold text-red-700"
        >
          No detectada
        </span>
      </div>
      <button
        type="button"
        class="inline-flex items-center gap-1 text-[11px] font-semibold text-[#5E5558] hover:text-[#29282B]"
        @click="asignacionBloqueada = !asignacionBloqueada"
      >
        <Lock v-if="asignacionBloqueada" :size="12" />
        <Unlock v-else :size="12" />
        {{ asignacionBloqueada ? 'Bloqueada' : 'Ocultar' }}
      </button>
    </div>

    <!-- Selección manual solo si hay ambigüedad o el administrador desbloquea explícitamente -->
    <div
      v-if="(!asignacionBloqueada || estadoResolucion === 'ambiguous') && dispositivos.length > 0"
      class="mt-2 rounded-xl border border-amber-200 bg-amber-50 p-2.5 text-xs"
    >
      <p class="font-semibold text-amber-950">
        {{ estadoResolucion === 'ambiguous' ? 'Confirma cuál cámara física usar:' : 'Reasignación manual (requiere confirmación):' }}
      </p>
      <div class="mt-1.5 flex flex-wrap gap-1.5">
        <button
          v-for="dev in dispositivos"
          :key="dev.deviceId"
          type="button"
          :disabled="dev.deviceId === dispositivoExcluido || camaraActiva"
          class="rounded-lg border border-amber-300 bg-white px-2.5 py-1 text-[11px] font-medium text-[#29282B] disabled:opacity-40"
          @click="confirmarCandidatoManual(dev)"
        >
          {{ dev.label || dev.deviceId }}{{ dev.deviceId === dispositivoExcluido ? ' (En otra puerta)' : '' }}
        </button>
      </div>
    </div>

    <div class="mt-3 flex aspect-[4/3] w-full items-center justify-center overflow-hidden rounded-xl border border-[#E8DFD9] bg-black">
      <video ref="videoRef" class="h-full w-full object-contain" muted playsinline></video>
    </div>

    <div
      v-if="lecturaPendiente"
      class="mt-3 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm font-semibold text-amber-900"
    >
      QR detectado · esperando confirmación del backend…
    </div>

    <div
      v-if="ultimoRegistro"
      class="mt-3 rounded-xl border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900"
    >
      <strong>QR registrado correctamente</strong>
      <span v-if="ultimoRegistro.placa"> · Placa {{ ultimoRegistro.placa }}</span>
      <span v-if="ultimoRegistro.sesionId"> · Sesión #{{ ultimoRegistro.sesionId }}</span>
      <span v-if="ultimoRegistro.orden"> · {{ ultimoRegistro.orden }}</span>
    </div>

    <div class="mt-3 grid grid-cols-2 gap-2 text-xs">
      <div class="rounded-xl bg-[#FAF8F6] p-2.5">
        <span class="text-[#8B7C7E]">Última placa ({{ codigo }}):</span>
        <p class="mt-0.5 font-bold text-[#29282B]">{{ camaraEstado?.ultima_placa || '—' }}</p>
      </div>
      <div class="rounded-xl bg-[#FAF8F6] p-2.5">
        <span class="text-[#8B7C7E]">Estado / Error QR:</span>
        <p class="mt-0.5 font-medium" :class="errorLocal || camaraEstado?.ultimo_error ? 'text-red-700' : 'text-[#64816C]'">
          {{ errorLocal || camaraEstado?.ultimo_error || 'Sin errores' }}
        </p>
      </div>
    </div>

    <p v-if="mensajeLocal" class="mt-2 text-xs text-[#64816C]">{{ mensajeLocal }}</p>

    <div v-if="modoOperacion === 'DEMO'" class="mt-4 rounded-xl border border-amber-300 bg-amber-50 p-3">
      <div class="flex items-center justify-between gap-2">
        <p class="text-xs font-bold text-amber-900">MODO DEMOSTRACIÓN — Simular {{ codigo }}</p>
        <button
          type="button"
          class="rounded-lg border border-amber-400 bg-white px-2 py-1 text-[11px] font-semibold text-amber-900 hover:bg-amber-100"
          @click="emit('simular-ir', { puerta: codigo, detectado: !irDetectado })"
        >
          {{ irDetectado ? 'Liberar IR (DEMO)' : 'Activar IR (DEMO)' }}
        </button>
      </div>
      <div class="mt-2 flex gap-2">
        <input
          v-model="qrManual"
          type="text"
          placeholder="Ej. 1234ABC o PARKEOOO:1234ABC"
          class="flex-1 rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs text-[#29282B]"
          @keyup.enter="enviarManualDemo"
        />
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-lg bg-amber-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-800"
          @click="enviarManualDemo"
        >
          <ScanQrCode :size="14" /> Leer QR (DEMO)
        </button>
      </div>
    </div>
  </article>
</template>
