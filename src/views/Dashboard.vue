<script setup>
import { computed, ref } from 'vue'
import {
  LayoutDashboard,
  CarFront,
  CircleCheck,
  AlertTriangle,
  WalletCards,
  ChevronRight,
  Radio,
  CheckCircle2,
} from 'lucide-vue-next'
import { useOperacion } from '../composables/useOperacion'
import TimelineOcupacionHoy from '../components/TimelineOcupacionHoy.vue'

const {
  estado,
  cargando,
  error,
  cambiarModo,
  asignarEspacio,
  confirmarPago,
} = useOperacion()

const accionMensaje = ref('')
const accionError = ref('')

const modoActual = computed(() => estado.value?.configuracion?.modo_operacion || 'REAL')
const espacios = computed(() => estado.value?.espacios_habilitados || [])
const sesionesEsperandoConfirmacion = computed(() =>
  (estado.value?.sesiones_activas || []).filter((s) =>
    ['BUSCANDO_ESTACIONAMIENTO', 'ESPERANDO_CONFIRMACION_ESPACIO'].includes(s.estado),
  ),
)

function clasesEspacio(estadoFisico) {
  if (estadoFisico === 'ocupado') return 'border-[#E6CCD2] bg-[#FBF2F4]'
  if (estadoFisico === 'libre') return 'border-[#D8E5DA] bg-[#F2F7F2]'
  return 'border-stone-300 bg-stone-100'
}

function etiquetaEstado(estadoFisico) {
  if (estadoFisico === 'ocupado') return 'OCUPADO'
  if (estadoFisico === 'libre') return 'LIBRE'
  return 'SIN LECTURA'
}

function formatHora(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleTimeString('es-BO', { hour12: false })
}

async function onToggleModo(nuevoModo) {
  accionMensaje.value = ''
  accionError.value = ''
  try {
    await cambiarModo(nuevoModo)
    accionMensaje.value = `Sistema cambiado a MODO ${nuevoModo === 'DEMO' ? 'DEMOSTRACIÓN' : 'REAL'}.`
  } catch (err) {
    accionError.value = err.message
  }
}

async function onAsignarManual(sesionId, espacioId) {
  accionMensaje.value = ''
  accionError.value = ''
  try {
    const res = await asignarEspacio(sesionId, espacioId)
    accionMensaje.value = `Placa ${res.placa} asignada a ${res.espacio_codigo}.`
  } catch (err) {
    accionError.value = err.message
  }
}

async function onConfirmarPagoRapido(pagoId) {
  accionMensaje.value = ''
  accionError.value = ''
  try {
    const res = await confirmarPago(pagoId)
    accionMensaje.value = res.mensaje
  } catch (err) {
    accionError.value = err.message
  }
}
</script>

<template>
  <div class="min-h-screen space-y-6 bg-[#F6F3F0] p-4 sm:p-6 lg:p-8">
    <!-- Encabezado y selector de modo -->
    <header class="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
      <div>
        <div class="mb-2 flex items-center gap-2 text-sm text-[#8B7C7E]">
          <LayoutDashboard :size="16" />
          <span>Panel administrativo</span>
          <ChevronRight :size="14" />
          <span>Dashboard</span>
        </div>
        <h1 class="text-2xl font-bold tracking-tight text-[#29282B] sm:text-3xl">
          Control integral Parkeooo
        </h1>
        <p class="mt-1 text-sm text-[#817579]">
          Operando con los 5 estacionamientos funcionales (P-06 a P-10).
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <div class="flex items-center rounded-xl border border-[#E8DFD9] bg-white p-1 shadow-sm">
          <button
            type="button"
            class="rounded-lg px-3 py-1.5 text-xs font-bold transition"
            :class="modoActual === 'REAL' ? 'bg-[#64816C] text-white' : 'text-[#5E5558] hover:bg-stone-100'"
            @click="onToggleModo('REAL')"
          >
            MODO REAL
          </button>
          <button
            type="button"
            class="rounded-lg px-3 py-1.5 text-xs font-bold transition"
            :class="modoActual === 'DEMO' ? 'bg-amber-600 text-white' : 'text-[#5E5558] hover:bg-stone-100'"
            @click="onToggleModo('DEMO')"
          >
            MODO DEMOSTRACIÓN
          </button>
        </div>

        <div
          class="flex w-fit items-center gap-2 rounded-xl border border-[#E8DFD9] bg-white px-4 py-2.5 text-xs shadow-sm"
          :class="error ? 'text-red-700' : 'text-[#64816C]'"
        >
          <span class="relative flex h-2.5 w-2.5">
            <span class="relative inline-flex h-2.5 w-2.5 rounded-full" :class="error ? 'bg-red-600' : 'bg-[#64816C]'"></span>
          </span>
          <span class="font-semibold">{{ error ? 'API sin conexión' : cargando ? 'Conectando…' : 'API conectada' }}</span>
        </div>
      </div>
    </header>

    <!-- Banner explícito de modo -->
    <div
      v-if="modoActual === 'DEMO'"
      class="rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900"
    >
      <strong>MODO DEMOSTRACIÓN ACTIVO:</strong> Permite simular lecturas QR, sensores e impulso de barreras etiquetados como <code>DEMO</code> sin afirmar que el hardware físico respondió.
    </div>

    <p v-if="error" class="rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ error }}</p>
    <p v-if="accionMensaje" class="rounded-xl bg-emerald-50 p-3 text-sm font-medium text-emerald-800">{{ accionMensaje }}</p>
    <p v-if="accionError" class="rounded-xl bg-red-50 p-3 text-sm font-medium text-red-700">{{ accionError }}</p>

    <!-- Indicadores principales -->
    <section v-if="estado" class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-6">
      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#F6F3F0] p-2.5 text-[#481C2B]"><CarFront :size="20" /></div>
          <span class="text-xs font-medium text-[#8B7C7E]">Habilitados</span>
        </div>
        <p class="mt-4 text-xs text-[#817579]">Estacionamientos activos</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ estado.total_habilitados }}</p>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#EDF4EE] p-2.5 text-[#64816C]"><CircleCheck :size="20" /></div>
          <span class="text-xs font-semibold text-[#64816C]">Disponibles</span>
        </div>
        <p class="mt-4 text-xs text-[#817579]">Estacionamientos libres</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ estado.libres }}</p>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#F8EDEF] p-2.5 text-[#481C2B]"><CarFront :size="20" /></div>
          <span class="text-xs font-semibold text-[#481C2B]">En uso</span>
        </div>
        <p class="mt-4 text-xs text-[#817579]">Estacionamientos ocupados</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ estado.ocupados }}</p>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-stone-100 p-2.5 text-stone-600"><AlertTriangle :size="20" /></div>
          <span class="text-xs font-medium text-stone-500">Sensores</span>
        </div>
        <p class="mt-4 text-xs text-[#817579]">Sin lectura</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ estado.sin_lectura }}</p>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#F5F0E5] p-2.5 text-[#9A8051]"><Radio :size="20" /></div>
          <span class="text-xs font-medium text-[#8B7C7E]">Sesiones</span>
        </div>
        <p class="mt-4 text-xs text-[#817579]">Vehículos dentro</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ estado.vehiculos_dentro }}</p>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#EDF4EE] p-2.5 text-[#64816C]"><WalletCards :size="20" /></div>
          <span class="text-xs font-semibold text-[#64816C]">{{ estado.configuracion.moneda }}</span>
        </div>
        <p class="mt-4 text-xs text-[#817579]">Ingresos del día</p>
        <p class="mt-1 text-2xl font-bold text-[#29282B]">{{ estado.ingresos_hoy_bs.toFixed(2) }} {{ estado.configuracion.moneda }}</p>
      </article>
    </section>

    <!-- Estado de sensores infrarrojos de acceso -->
    <section v-if="estado" class="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <article
        class="rounded-2xl border p-5 shadow-sm transition-colors"
        :class="estado.configuracion.ir_entrada_detectado
          ? 'border-[#E6CCD2] bg-[#FBF2F4]'
          : 'border-[#D8E5DA] bg-[#F2F7F2]'"
      >
        <div class="flex items-center justify-between gap-3">
          <div class="flex items-center gap-3">
            <div
              class="rounded-xl p-2.5"
              :class="estado.configuracion.ir_entrada_detectado ? 'bg-[#481C2B] text-white' : 'bg-[#64816C] text-white'"
            >
              <Radio :size="21" />
            </div>
            <div>
              <p class="text-xs font-semibold uppercase tracking-wide text-[#817579]">IR Entrada · GPIO25</p>
              <p class="mt-0.5 text-lg font-bold text-[#29282B]">
                {{ estado.configuracion.ir_entrada_detectado ? 'Vehículo detectado' : 'Entrada libre' }}
              </p>
            </div>
          </div>
          <span
            class="h-4 w-4 rounded-full"
            :class="estado.configuracion.ir_entrada_detectado ? 'animate-pulse bg-red-600' : 'bg-[#64816C]'"
          ></span>
        </div>
      </article>

      <article
        class="rounded-2xl border p-5 shadow-sm transition-colors"
        :class="estado.configuracion.ir_salida_detectado
          ? 'border-[#E6CCD2] bg-[#FBF2F4]'
          : 'border-[#D8E5DA] bg-[#F2F7F2]'"
      >
        <div class="flex items-center justify-between gap-3">
          <div class="flex items-center gap-3">
            <div
              class="rounded-xl p-2.5"
              :class="estado.configuracion.ir_salida_detectado ? 'bg-[#481C2B] text-white' : 'bg-[#64816C] text-white'"
            >
              <Radio :size="21" />
            </div>
            <div>
              <p class="text-xs font-semibold uppercase tracking-wide text-[#817579]">IR Salida · GPIO26</p>
              <p class="mt-0.5 text-lg font-bold text-[#29282B]">
                {{ estado.configuracion.ir_salida_detectado ? 'Vehículo detectado' : 'Salida libre' }}
              </p>
            </div>
          </div>
          <span
            class="h-4 w-4 rounded-full"
            :class="estado.configuracion.ir_salida_detectado ? 'animate-pulse bg-red-600' : 'bg-[#64816C]'"
          ></span>
        </div>
      </article>
    </section>

    <!-- Confirmación manual cuando hay múltiples vehículos buscando espacio -->
    <section
      v-if="sesionesEsperandoConfirmacion.length > 1"
      class="rounded-2xl border border-amber-300 bg-amber-50 p-5 shadow-sm"
    >
      <h2 class="font-bold text-amber-950">
        Confirmación requerida: múltiples vehículos buscando estacionamiento
      </h2>
      <p class="mt-1 text-xs text-amber-900">
        Para evitar asociar por error una placa con un espacio equivocado, selecciona manualmente el espacio donde estacionó cada vehículo:
      </p>
      <div class="mt-3 grid gap-3 sm:grid-cols-2">
        <div
          v-for="s in sesionesEsperandoConfirmacion"
          :key="s.id"
          class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-200 bg-white p-3"
        >
          <div>
            <p class="font-bold text-[#29282B]">Placa: {{ s.placa }}</p>
            <p class="text-xs text-[#817579]">Ingreso: {{ formatHora(s.hora_entrada) }} · {{ s.tipo_usuario }}</p>
          </div>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="sp in espacios"
              :key="sp.id"
              type="button"
              class="rounded-lg border border-[#E8DFD9] bg-[#F6F3F0] px-2.5 py-1 text-xs font-bold text-[#481C2B] hover:bg-[#481C2B] hover:text-white"
              @click="onAsignarManual(s.id, sp.id)"
            >
              {{ sp.codigo }}
            </button>
          </div>
        </div>
      </div>
    </section>

    <section v-if="estado" class="grid grid-cols-1 gap-5 xl:grid-cols-2">
      <!-- Mapa de los 5 estacionamientos funcionales -->
      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-start justify-between">
          <div>
            <h2 class="font-bold text-[#29282B]">Estacionamientos habilitados ({{ estado.total_habilitados }})</h2>
            <p class="mt-1 text-xs text-[#8B7C7E]">
              P-06 a P-10 en tiempo real · Deshabilitados: {{ estado.espacios_fuera_servicio.join(', ') }}
            </p>
          </div>
          <RouterLink to="/admin/espacios" class="text-xs font-semibold text-[#481C2B] hover:underline">
            Ver detalle →
          </RouterLink>
        </div>

        <div class="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div
            v-for="sp in espacios"
            :key="sp.codigo"
            class="rounded-xl border p-4"
            :class="clasesEspacio(sp.estado_fisico)"
          >
            <div class="flex items-center justify-between">
              <span class="text-base font-bold text-[#29282B]">{{ sp.codigo }}</span>
              <span
                class="rounded-full px-2.5 py-0.5 text-[11px] font-bold"
                :class="sp.estado_fisico === 'ocupado' ? 'bg-[#481C2B] text-white' : sp.estado_fisico === 'libre' ? 'bg-[#64816C] text-white' : 'bg-stone-300 text-stone-700'"
              >
                {{ etiquetaEstado(sp.estado_fisico) }}
              </span>
            </div>

            <div class="mt-3 space-y-1 text-xs text-[#5E5558]">
              <p>
                Placa:
                <strong class="text-[#29282B]">{{ sp.placa_asociada || '—' }}</strong>
              </p>
              <p>Entrada: <strong>{{ formatHora(sp.hora_entrada) }}</strong></p>
              <p>
                Tiempo:
                <strong>{{ sp.tiempo_estacionado_minutos !== null ? `${sp.tiempo_estacionado_minutos} min` : '—' }}</strong>
              </p>
              <p class="text-[11px] text-[#817579]">
                Distancia: {{ sp.distancia_cm === null ? 'Sin lectura' : `${sp.distancia_cm.toFixed(1)} cm` }}
              </p>
            </div>
          </div>
        </div>
      </article>

      <!-- Pagos pendientes y sesiones activas -->
      <article class="space-y-5">
        <div class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
          <div class="flex items-center justify-between">
            <h2 class="font-bold text-[#29282B]">Pagos pendientes de confirmación</h2>
            <RouterLink to="/admin/pagos" class="text-xs font-semibold text-[#481C2B] hover:underline">
              Ir a Pagos →
            </RouterLink>
          </div>
          <div v-if="estado.pagos_pendientes.length === 0" class="mt-3 text-sm text-[#817579]">
            No hay cobros pendientes.
          </div>
          <div v-else class="mt-3 space-y-2">
            <div
              v-for="p in estado.pagos_pendientes"
              :key="p.id"
              class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#E6CCD2] bg-[#FBF2F4] p-3 text-xs"
            >
              <div>
                <p class="font-bold text-[#29282B]">{{ p.placa }} · {{ p.espacio_codigo || 'Sin espacio' }}</p>
                <p class="text-[#5E5558]">{{ p.tiempo_minutos }} min · <strong>{{ p.monto_bs.toFixed(2) }} {{ p.moneda }}</strong></p>
              </div>
              <button
                type="button"
                class="inline-flex items-center gap-1 rounded-xl bg-[#481C2B] px-3 py-2 text-xs font-semibold text-white hover:bg-[#603044]"
                @click="onConfirmarPagoRapido(p.id)"
              >
                <CheckCircle2 :size="14" /> CONFIRMAR PAGO
              </button>
            </div>
          </div>
        </div>

        <div class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
          <h2 class="font-bold text-[#29282B]">Vehículos con sesión activa</h2>
          <div v-if="estado.sesiones_activas.length === 0" class="mt-3 text-sm text-[#817579]">
            No hay vehículos dentro del estacionamiento.
          </div>
          <div v-else class="mt-3 overflow-x-auto">
            <table class="w-full text-left text-xs">
              <thead class="border-b border-stone-200 text-stone-500">
                <tr>
                  <th class="py-2">Placa</th>
                  <th class="py-2">Tipo</th>
                  <th class="py-2">Espacio</th>
                  <th class="py-2">Estado</th>
                  <th class="py-2">Modo</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="s in estado.sesiones_activas" :key="s.id" class="border-b border-stone-100">
                  <td class="py-2 font-bold text-[#29282B]">{{ s.placa }}</td>
                  <td class="py-2 capitalize">{{ s.tipo_usuario }}</td>
                  <td class="py-2 font-semibold">{{ s.espacio_codigo || 'Buscando…' }}</td>
                  <td class="py-2">{{ s.estado }}</td>
                  <td class="py-2">{{ s.modo_operacion }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </article>
    </section>

    <!-- Timeline de ocupación horaria de hoy -->
    <TimelineOcupacionHoy v-if="estado" />
  </div>
</template>
