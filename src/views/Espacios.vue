<script setup>
import { computed, ref } from 'vue'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { useOperacion } from '../composables/useOperacion'
import { useMiCuenta } from '../composables/useMiCuenta'

const session = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('parkiot_session') || 'null')
  } catch {
    return null
  }
})
const esAdministrador = computed(() => session.value?.rol === 'administrador')

const { estado, cargando, error, asignarEspacio, simularSensorDemo } = useOperacion()
const { cuenta } = useMiCuenta(3000)

const mensaje = ref('')
const errorAccion = ref('')

const modoDemo = computed(() => esAdministrador.value && estado.value?.configuracion?.modo_operacion === 'DEMO')
const espacios = computed(() => estado.value?.espacios_habilitados || [])
const misPlacasActivas = computed(() => new Set((cuenta.value?.placas || []).map((p) => p.placa)))
const sesionesBuscando = computed(() =>
  esAdministrador.value
    ? (estado.value?.sesiones_activas || []).filter((s) =>
        ['BUSCANDO_ESTACIONAMIENTO', 'ESPERANDO_CONFIRMACION_ESPACIO'].includes(s.estado),
      )
    : [],
)

function clasesEstado(estadoFisico) {
  if (estadoFisico === 'ocupado') return 'border-[#B58A96]/40 bg-[#B58A96]/10'
  if (estadoFisico === 'libre') return 'border-[#64816C]/30 bg-[#64816C]/10'
  return 'border-stone-300 bg-stone-100'
}

function formatHora(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleTimeString('es-BO', { hour12: false })
}

function esMiPlaca(placa) {
  return Boolean(placa && misPlacasActivas.value.has(placa))
}

async function onSimular(espacioId, distanciaCm, valida) {
  mensaje.value = ''
  errorAccion.value = ''
  try {
    const res = await simularSensorDemo(espacioId, distanciaCm, valida)
    mensaje.value = `[DEMO] ${res.codigo} actualizado a ${res.estado_fisico.toUpperCase()}.`
  } catch (err) {
    errorAccion.value = err.message
  }
}

async function onAsignar(sesionId, espacioId) {
  mensaje.value = ''
  errorAccion.value = ''
  try {
    const res = await asignarEspacio(sesionId, espacioId)
    mensaje.value = `Placa ${res.placa} asignada manualmente a ${res.espacio_codigo}.`
  } catch (err) {
    errorAccion.value = err.message
  }
}
</script>

<template>
  <ContenidoPanel
    titulo="Estacionamientos"
    descripcion="Disponibilidad en tiempo real de los 5 espacios funcionales (P-06 a P-10)."
  >
    <p v-if="cargando" class="text-sm text-stone-500">Consultando espacios…</p>
    <p v-if="error" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ error }}</p>
    <p v-if="mensaje" class="mb-4 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-800">{{ mensaje }}</p>
    <p v-if="errorAccion" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ errorAccion }}</p>

    <div class="grid gap-4 sm:grid-cols-2">
      <div
        v-for="sp in espacios"
        :key="sp.codigo"
        class="rounded-2xl border p-5"
        :class="clasesEstado(sp.estado_fisico)"
      >
        <div class="flex items-center justify-between">
          <p class="text-lg font-bold text-[#29282B]">{{ sp.codigo }}</p>
          <span
            class="rounded-full px-3 py-1 text-xs font-bold uppercase"
            :class="sp.estado_fisico === 'ocupado' ? 'bg-[#481C2B] text-white' : sp.estado_fisico === 'libre' ? 'bg-[#64816C] text-white' : 'bg-stone-300 text-stone-700'"
          >
            {{ sp.estado_fisico === 'desconocido' ? 'SIN LECTURA' : sp.estado_fisico }}
          </span>
        </div>

        <div v-if="esAdministrador" class="mt-3 space-y-1 text-sm text-[#5E5558]">
          <p>Placa asociada: <strong class="text-[#29282B]">{{ sp.placa_asociada || '—' }}</strong></p>
          <p>Hora de entrada: <strong>{{ formatHora(sp.hora_entrada) }}</strong></p>
          <p>Tiempo estacionado: <strong>{{ sp.tiempo_estacionado_minutos !== null ? `${sp.tiempo_estacionado_minutos} min` : '—' }}</strong></p>
          <p class="text-xs text-stone-500">
            Distancia: {{ sp.distancia_cm === null ? 'Sin lectura vigente' : `${sp.distancia_cm.toFixed(1)} cm` }}
          </p>
        </div>

        <div v-else class="mt-3 space-y-1 text-sm text-[#5E5558]">
          <p v-if="esMiPlaca(sp.placa_asociada)" class="font-semibold text-[#481C2B]">
            Tu vehículo: <strong>{{ sp.placa_asociada }}</strong>
          </p>
          <p v-else>
            Estado:
            <strong class="text-[#29282B]">
              {{ sp.estado_fisico === 'ocupado' ? 'Ocupado por otro vehículo' : sp.estado_fisico === 'libre' ? 'Disponible para estacionar' : 'Sin lectura vigente' }}
            </strong>
          </p>
          <p v-if="esMiPlaca(sp.placa_asociada)">Hora de entrada: <strong>{{ formatHora(sp.hora_entrada) }}</strong></p>
          <p v-if="esMiPlaca(sp.placa_asociada)">Tiempo estacionado: <strong>{{ sp.tiempo_estacionado_minutos !== null ? `${sp.tiempo_estacionado_minutos} min` : '—' }}</strong></p>
          <p class="text-xs text-stone-500">
            Distancia: {{ sp.distancia_cm === null ? 'Sin lectura vigente' : `${sp.distancia_cm.toFixed(1)} cm` }}
          </p>
        </div>

        <!-- Asignación explícita solo para administradores -->
        <div v-if="esAdministrador && sesionesBuscando.length > 0 && !sp.placa_asociada" class="mt-3 border-t border-stone-200 pt-3">
          <p class="text-xs font-semibold text-[#5E5558]">Asignar vehículo en espera:</p>
          <div class="mt-1.5 flex flex-wrap gap-1.5">
            <button
              v-for="s in sesionesBuscando"
              :key="s.id"
              type="button"
              class="rounded-lg bg-[#481C2B] px-2.5 py-1 text-xs font-semibold text-white hover:bg-[#603044]"
              @click="onAsignar(s.id, sp.id)"
            >
              Asignar {{ s.placa }}
            </button>
          </div>
        </div>

        <!-- Simulación solo para administradores en MODO DEMOSTRACIÓN -->
        <div v-if="modoDemo" class="mt-4 rounded-xl border border-amber-300 bg-amber-50 p-3">
          <p class="text-[11px] font-bold text-amber-900">Simulador sensor (MODO DEMO)</p>
          <div class="mt-2 flex flex-wrap gap-1.5">
            <button
              type="button"
              class="rounded-lg bg-[#481C2B] px-2.5 py-1 text-xs font-semibold text-white"
              @click="onSimular(sp.id, 8.0, true)"
            >
              Ocupar (8 cm)
            </button>
            <button
              type="button"
              class="rounded-lg bg-[#64816C] px-2.5 py-1 text-xs font-semibold text-white"
              @click="onSimular(sp.id, 35.0, true)"
            >
              Liberar (35 cm)
            </button>
            <button
              type="button"
              class="rounded-lg bg-stone-500 px-2.5 py-1 text-xs font-semibold text-white"
              @click="onSimular(sp.id, null, false)"
            >
              Sin lectura
            </button>
          </div>
        </div>
      </div>
    </div>

    <p v-if="estado" class="mt-6 text-xs text-stone-400">
      Espacios fuera de servicio (excluidos de disponibilidad): {{ estado.espacios_fuera_servicio.join(', ') }}.
    </p>
  </ContenidoPanel>
</template>
