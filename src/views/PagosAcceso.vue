<script setup>
import { computed, ref, watch } from 'vue'
import { CheckCircle2, ShieldCheck, Trash2, WalletCards } from 'lucide-vue-next'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { useOperacion } from '../composables/useOperacion'

const {
  estado,
  cargando,
  error,
  confirmarPago,
  actualizarTarifa,
  agregarAccesoEspecial,
  eliminarAccesoEspecial,
} = useOperacion()

const feedback = ref('')
const feedbackError = ref('')

const tarifaHora = ref(5)
const fraccionMin = ref(30)
const graciaMin = ref(0)

watch(
  () => estado.value?.configuracion,
  (cfg) => {
    if (cfg) {
      tarifaHora.value = cfg.tarifa_por_hora_bs
      fraccionMin.value = cfg.fraccion_cobro_minutos
      graciaMin.value = cfg.minutos_gracia
    }
  },
  { immediate: true },
)

const nuevaPlaca = ref('')
const nuevoTitular = ref('')
const nuevaCategoria = ref('permanente')
const nuevasNotas = ref('')

const adminNombre = computed(() => {
  try {
    const s = JSON.parse(localStorage.getItem('parkiot_session') || 'null')
    return s?.nombre || s?.correo || 'Administrador Parkeooo'
  } catch {
    return 'Administrador Parkeooo'
  }
})

function formatHora(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('es-BO', { hour12: false })
}

async function onConfirmarPago(pagoId) {
  feedback.value = ''
  feedbackError.value = ''
  try {
    const res = await confirmarPago(pagoId, adminNombre.value)
    feedback.value = res.mensaje
  } catch (err) {
    feedbackError.value = err.message
  }
}

async function onGuardarTarifa() {
  feedback.value = ''
  feedbackError.value = ''
  try {
    await actualizarTarifa({
      tarifa_por_hora_bs: Number(tarifaHora.value),
      fraccion_cobro_minutos: Number(fraccionMin.value),
      minutos_gracia: Number(graciaMin.value),
    })
    feedback.value = 'Tarifa actualizada en el backend (Bs).'
  } catch (err) {
    feedbackError.value = err.message
  }
}

async function onAgregarEspecial() {
  feedback.value = ''
  feedbackError.value = ''
  try {
    await agregarAccesoEspecial({
      placa: nuevaPlaca.value,
      nombre_titular: nuevoTitular.value,
      categoria: nuevaCategoria.value,
      notas: nuevasNotas.value || null,
    })
    nuevaPlaca.value = ''
    nuevoTitular.value = ''
    nuevasNotas.value = ''
    feedback.value = 'Placa agregada a la lista de acceso especial.'
  } catch (err) {
    feedbackError.value = err.message
  }
}

async function onEliminarEspecial(id) {
  feedback.value = ''
  feedbackError.value = ''
  try {
    await eliminarAccesoEspecial(id)
    feedback.value = 'Placa retirada de acceso especial.'
  } catch (err) {
    feedbackError.value = err.message
  }
}
</script>

<template>
  <ContenidoPanel
    titulo="Pagos y Acceso Especial"
    descripcion="Confirmación manual de cobros en bolivianos (Bs), configuración de tarifa y placas autorizadas."
  >
    <p v-if="cargando" class="text-sm text-stone-500">Cargando estado financiero…</p>
    <p v-if="error" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ error }}</p>
    <p v-if="feedback" class="mb-4 rounded-xl bg-emerald-50 p-3 text-sm font-medium text-emerald-800">{{ feedback }}</p>
    <p v-if="feedbackError" class="mb-4 rounded-xl bg-red-50 p-3 text-sm font-medium text-red-700">{{ feedbackError }}</p>

    <div v-if="estado" class="space-y-8">
      <!-- Pagos pendientes -->
      <section>
        <div class="mb-3 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <WalletCards :size="20" class="text-[#481C2B]" />
            <h2 class="text-lg font-bold text-[#29282B]">Pagos pendientes</h2>
          </div>
          <span class="rounded-full bg-[#F8EDEF] px-3 py-1 text-xs font-semibold text-[#481C2B]">
            {{ estado.pagos_pendientes.length }} pendiente(s)
          </span>
        </div>

        <p class="mb-3 text-xs text-[#817579]">
          El botón CONFIRMAR PAGO registra una confirmación manual del administrador (no existe pasarela bancaria automática) y habilita la barrera de salida.
        </p>

        <div v-if="estado.pagos_pendientes.length === 0" class="rounded-xl border border-stone-200 bg-[#FAF8F6] p-4 text-sm text-[#817579]">
          No hay pagos pendientes en este momento.
        </div>

        <div v-else class="grid gap-3 md:grid-cols-2">
          <article
            v-for="pago in estado.pagos_pendientes"
            :key="pago.id"
            class="rounded-xl border border-[#E6CCD2] bg-[#FBF2F4] p-4"
          >
            <div class="flex items-center justify-between">
              <span class="text-lg font-bold text-[#29282B]">Placa {{ pago.placa }}</span>
              <span class="rounded-full bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-900">
                {{ pago.estado }} · {{ pago.modo_operacion }}
              </span>
            </div>
            <div class="mt-2 space-y-1 text-xs text-[#5E5558]">
              <p>Estacionamiento: <strong>{{ pago.espacio_codigo || 'No asignado' }}</strong></p>
              <p>Hora de entrada: <strong>{{ formatHora(pago.hora_entrada) }}</strong></p>
              <p>Tiempo transcurrido: <strong>{{ pago.tiempo_minutos }} min</strong></p>
              <p class="text-base font-bold text-[#481C2B]">
                Monto a pagar: {{ pago.monto_bs.toFixed(2) }} {{ pago.moneda }}
              </p>
            </div>
            <button
              type="button"
              class="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#481C2B] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#603044]"
              @click="onConfirmarPago(pago.id)"
            >
              <CheckCircle2 :size="17" /> CONFIRMAR PAGO
            </button>
          </article>
        </div>
      </section>

      <!-- Tarifa configurable -->
      <section class="rounded-xl border border-[#E8DFD9] bg-[#FAF8F6] p-4">
        <h2 class="font-bold text-[#29282B]">Tarifa configurable de visitantes ({{ estado.configuracion.moneda }})</h2>
        <p class="mt-1 text-xs text-[#817579]">
          El cálculo se realiza en el backend según estos parámetros configurables.
        </p>
        <div class="mt-3 grid gap-3 sm:grid-cols-4">
          <label class="text-xs text-[#5E5558]">
            Tarifa por hora (Bs)
            <input v-model="tarifaHora" type="number" step="0.5" min="0.5" class="mt-1 w-full rounded-lg border border-[#E8DFD9] bg-white px-3 py-2 text-sm" />
          </label>
          <label class="text-xs text-[#5E5558]">
            Fracción de cobro (min)
            <input v-model="fraccionMin" type="number" min="1" max="60" class="mt-1 w-full rounded-lg border border-[#E8DFD9] bg-white px-3 py-2 text-sm" />
          </label>
          <label class="text-xs text-[#5E5558]">
            Minutos de tolerancia
            <input v-model="graciaMin" type="number" min="0" max="60" class="mt-1 w-full rounded-lg border border-[#E8DFD9] bg-white px-3 py-2 text-sm" />
          </label>
          <div class="flex items-end">
            <button
              type="button"
              class="w-full rounded-xl bg-[#64816C] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#536d5a]"
              @click="onGuardarTarifa"
            >
              Guardar tarifa
            </button>
          </div>
        </div>
      </section>

      <!-- Acceso Especial -->
      <section>
        <div class="mb-3 flex items-center gap-2">
          <ShieldCheck :size="20" class="text-[#64816C]" />
          <h2 class="text-lg font-bold text-[#29282B]">Acceso especial (placas autorizadas)</h2>
        </div>

        <div class="grid gap-2 rounded-xl border border-[#E8DFD9] bg-[#FAF8F6] p-4 sm:grid-cols-5">
          <input v-model="nuevaPlaca" type="text" placeholder="Placa (ej. ADM001)" class="rounded-lg border border-[#E8DFD9] bg-white px-3 py-2 text-sm" />
          <input v-model="nuevoTitular" type="text" placeholder="Nombre del titular" class="rounded-lg border border-[#E8DFD9] bg-white px-3 py-2 text-sm" />
          <select v-model="nuevaCategoria" class="rounded-lg border border-[#E8DFD9] bg-white px-3 py-2 text-sm">
            <option value="administrador">Administrador</option>
            <option value="personal">Personal autorizado</option>
            <option value="permanente">Usuario permanente</option>
          </select>
          <input v-model="nuevasNotas" type="text" placeholder="Nota opcional" class="rounded-lg border border-[#E8DFD9] bg-white px-3 py-2 text-sm" />
          <button
            type="button"
            class="rounded-xl bg-[#481C2B] px-4 py-2 text-sm font-semibold text-white hover:bg-[#603044]"
            @click="onAgregarEspecial"
          >
            Agregar placa
          </button>
        </div>

        <div class="mt-4 overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="border-b border-stone-200 text-xs uppercase text-stone-500">
              <tr>
                <th class="p-3">Placa</th>
                <th class="p-3">Titular</th>
                <th class="p-3">Categoría</th>
                <th class="p-3">Notas</th>
                <th class="p-3 text-right">Acción</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in estado.accesos_especiales" :key="item.id" class="border-b border-stone-100">
                <td class="p-3 font-bold text-[#29282B]">{{ item.placa }}</td>
                <td class="p-3">{{ item.nombre_titular }}</td>
                <td class="p-3 capitalize">{{ item.categoria }}</td>
                <td class="p-3 text-stone-500">{{ item.notas || '—' }}</td>
                <td class="p-3 text-right">
                  <button
                    type="button"
                    class="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
                    @click="onEliminarEspecial(item.id)"
                  >
                    <Trash2 :size="14" /> Quitar
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Historial de cobros -->
      <section>
        <h2 class="mb-3 text-lg font-bold text-[#29282B]">Pagos confirmados e historial de cobros</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="border-b border-stone-200 text-xs uppercase text-stone-500">
              <tr>
                <th class="p-3">Placa</th>
                <th class="p-3">Espacio</th>
                <th class="p-3">Tiempo</th>
                <th class="p-3">Monto</th>
                <th class="p-3">Estado</th>
                <th class="p-3">Modo</th>
                <th class="p-3">Confirmado</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in estado.pagos_historial" :key="p.id" class="border-b border-stone-100">
                <td class="p-3 font-bold">{{ p.placa }}</td>
                <td class="p-3">{{ p.espacio_codigo || '—' }}</td>
                <td class="p-3">{{ p.tiempo_minutos }} min</td>
                <td class="p-3 font-semibold">{{ p.monto_bs.toFixed(2) }} {{ p.moneda }}</td>
                <td class="p-3">
                  <span
                    class="rounded-full px-2.5 py-1 text-xs font-semibold"
                    :class="p.estado === 'PAGADO' ? 'bg-emerald-50 text-emerald-700' : p.estado === 'EXENTO' ? 'bg-stone-100 text-stone-700' : 'bg-amber-50 text-amber-800'"
                  >
                    {{ p.estado }}
                  </span>
                </td>
                <td class="p-3 text-xs">{{ p.modo_operacion }}</td>
                <td class="p-3 text-xs text-stone-500">{{ formatHora(p.confirmado_en) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>
  </ContenidoPanel>
</template>
