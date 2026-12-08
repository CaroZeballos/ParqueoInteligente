<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { useMiCuenta } from '../composables/useMiCuenta'
import { useOperacion } from '../composables/useOperacion'

const router = useRouter()
const session = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('parkiot_session') || 'null')
  } catch {
    return null
  }
})

const esAdministrador = computed(() => session.value?.rol === 'administrador')
const { estado, cargando: cargandoOp, error: errorOp } = useOperacion()
const { cuenta, cargando: cargandoCuenta, error: errorCuenta } = useMiCuenta(4000)

const titulo = computed(() => (esAdministrador.value ? 'Historial general' : 'Mi historial'))
const descripcion = computed(() =>
  esAdministrador.value
    ? 'Sesiones vehiculares, movimientos de entrada/salida y cobros registrados.'
    : 'Historial de ingresos, salidas y cobros de tus vehículos asociados.',
)

const cargando = computed(() => (esAdministrador.value ? cargandoOp.value : cargandoCuenta.value))
const error = computed(() => (esAdministrador.value ? errorOp.value : errorCuenta.value))
const sesiones = computed(() =>
  esAdministrador.value
    ? (estado.value?.sesiones_recientes || [])
    : (cuenta.value?.sesiones_recientes || []),
)

function formatFechaHora(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('es-BO', { hour12: false })
}
</script>

<template>
  <ContenidoPanel :titulo="titulo" :descripcion="descripcion">
    <p v-if="cargando" class="text-sm text-stone-500">Cargando historial…</p>
    <p v-if="error" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ error }}</p>

    <div
      v-if="!esAdministrador && !cargando && (cuenta?.placas || []).length === 0"
      class="rounded-xl border border-[#E8DFD9] bg-[#FAF8F6] p-5 text-sm text-[#5E5558]"
    >
      <p>Aún no tienes placas asociadas a tu cuenta.</p>
      <button
        type="button"
        class="mt-3 rounded-xl bg-[#481C2B] px-4 py-2 text-xs font-semibold text-white hover:bg-[#603044]"
        @click="router.push('/app/perfil')"
      >
        Registrar mi placa en Mi perfil
      </button>
    </div>

    <div
      v-else-if="!cargando && sesiones.length === 0"
      class="rounded-xl border border-stone-200 bg-stone-50 p-4 text-sm text-stone-600"
    >
      Todavía no hay movimientos registrados para {{ esAdministrador ? 'el estacionamiento' : 'tus placas' }}.
    </div>

    <div v-else-if="sesiones.length > 0" class="overflow-x-auto">
      <table class="w-full text-left text-xs">
        <thead class="border-b border-stone-200 uppercase text-stone-500">
          <tr>
            <th class="p-3">Placa</th>
            <th class="p-3">Tipo</th>
            <th class="p-3">Espacio</th>
            <th class="p-3">Entrada</th>
            <th class="p-3">Salida</th>
            <th class="p-3">Duración</th>
            <th class="p-3">Cobro</th>
            <th class="p-3">Estado</th>
            <th class="p-3">Modo</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in sesiones" :key="s.id" class="border-b border-stone-100">
            <td class="p-3 font-bold text-[#29282B]">{{ s.placa }}</td>
            <td class="p-3 capitalize">{{ s.tipo_usuario }}</td>
            <td class="p-3 font-semibold">{{ s.espacio_codigo || '—' }}</td>
            <td class="p-3">{{ formatFechaHora(s.hora_entrada) }}</td>
            <td class="p-3">{{ formatFechaHora(s.hora_salida) }}</td>
            <td class="p-3">{{ s.tiempo_minutos ? `${s.tiempo_minutos} min` : '—' }}</td>
            <td class="p-3">
              {{ s.pago ? `${s.pago.monto_bs.toFixed(2)} ${s.pago.moneda} (${s.pago.estado})` : '—' }}
            </td>
            <td class="p-3">{{ s.estado }}</td>
            <td class="p-3">{{ s.modo_operacion }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </ContenidoPanel>
</template>
