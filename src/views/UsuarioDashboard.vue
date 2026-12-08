<script setup>
import { computed, ref } from 'vue'
import {
  ArrowRight,
  CarFront,
  CircleCheck,
  Clock3,
  Plus,
  QrCode,
  ShieldCheck,
  UserRound,
  WalletCards,
} from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import TimelineOcupacionHoy from '../components/TimelineOcupacionHoy.vue'
import { useEspacios } from '../composables/useEspacios'
import { useMiCuenta } from '../composables/useMiCuenta'

const router = useRouter()
const { espacios, cargando: cargandoEspacios, error: errorEspacios } = useEspacios(3000)
const {
  cuenta,
  cargando: cargandoCuenta,
  error: errorCuenta,
  agregarPlaca,
} = useMiCuenta(3000)

const nuevaPlaca = ref('')
const guardandoPlaca = ref(false)
const mensajePlaca = ref('')
const errorPlaca = ref('')

const espaciosHabilitados = computed(
  () => espacios.value.filter((espacio) => espacio.sensor_instalado),
)
const libres = computed(
  () => espaciosHabilitados.value.filter((espacio) => espacio.estado_fisico === 'libre').length,
)
const ocupados = computed(
  () => espaciosHabilitados.value.filter((espacio) => espacio.estado_fisico === 'ocupado').length,
)

const placasActivas = computed(
  () => (cuenta.value?.placas || []).filter((p) => p.activo),
)
const sesionesActivas = computed(() => cuenta.value?.sesiones_activas || [])

const sessionPorPlaca = computed(() => {
  const map = new Map()
  for (const s of sesionesActivas.value) {
    if (s.espacio_codigo) {
      map.set(s.espacio_codigo, s)
    }
  }
  return map
})

function clasesEstado(estado) {
  if (estado === 'libre') return 'border-[#D8E5DA] bg-[#F2F7F2]'
  if (estado === 'ocupado') return 'border-[#E6CCD2] bg-[#FBF2F4]'
  return 'border-stone-300 bg-stone-100'
}

function formatHora(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleTimeString('es-BO', { hour12: false })
}

async function onRegistrarPlaca() {
  mensajePlaca.value = ''
  errorPlaca.value = ''
  if (!nuevaPlaca.value.trim()) {
    errorPlaca.value = 'Ingresa una placa válida (ej. ABC123).'
    return
  }
  guardandoPlaca.value = true
  try {
    const creada = await agregarPlaca(nuevaPlaca.value)
    nuevaPlaca.value = ''
    mensajePlaca.value = `Placa ${creada.placa} registrada en tu cuenta.`
  } catch (err) {
    errorPlaca.value = err.message || 'No se pudo registrar la placa.'
  } finally {
    guardandoPlaca.value = false
  }
}
</script>

<template>
  <main class="min-h-screen space-y-6 bg-[#F6F3F0] p-4 sm:p-6 lg:p-8">
    <header class="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
      <div>
        <p class="text-sm text-[#8B7C7E]">Portal del conductor</p>
        <h1 class="mt-1 text-2xl font-bold text-[#29282B] sm:text-3xl">
          Hola, {{ cuenta?.nombre || 'Usuario' }}
        </h1>
        <p class="mt-1 text-sm text-[#817579]">
          Consulta disponibilidad en tiempo real, el estado de tus vehículos y las horas con mayor demanda hoy.
        </p>
      </div>

      <div
        v-if="cuenta"
        class="inline-flex w-fit items-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-semibold shadow-sm"
        :class="cuenta.acceso_especial
          ? 'border-[#D8E5DA] bg-[#EDF4EE] text-[#4C6854]'
          : 'border-[#E8DFD9] bg-white text-[#5E5558]'"
      >
        <ShieldCheck v-if="cuenta.acceso_especial" :size="16" />
        <WalletCards v-else :size="16" />
        <span>
          {{ cuenta.acceso_especial
            ? 'Acceso especial autorizado (exento de cobro)'
            : `Visitante · Tarifa ${cuenta.tarifa_por_hora_bs.toFixed(2)} ${cuenta.moneda}/h` }}
        </span>
      </div>
    </header>

    <p v-if="errorEspacios || errorCuenta" class="rounded-xl bg-red-50 p-3 text-sm text-red-700">
      {{ errorEspacios || errorCuenta }}
    </p>

    <!-- Estado de mi vehículo / sesión activa -->
    <section class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
      <div class="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div>
          <h2 class="font-bold text-[#29282B]">Mi vehículo y estadía actual</h2>
          <p class="mt-0.5 text-xs text-[#8B7C7E]">
            Seguimiento en vivo de tus placas asociadas dentro del parqueo.
          </p>
        </div>
        <button
          type="button"
          class="inline-flex w-fit items-center gap-1.5 rounded-xl border border-[#E8DFD9] bg-[#F6F3F0] px-3 py-1.5 text-xs font-semibold text-[#481C2B] hover:bg-[#EDE6E1]"
          @click="router.push('/app/perfil')"
        >
          <UserRound :size="14" />
          Gestionar perfil y placas
        </button>
      </div>

      <p v-if="cargandoCuenta" class="mt-4 text-sm text-[#817579]">Consultando tus vehículos…</p>

      <div v-else class="mt-4 space-y-4">
        <!-- Sesiones activas del usuario -->
        <div v-if="sesionesActivas.length > 0" class="grid gap-3 md:grid-cols-2">
          <article
            v-for="s in sesionesActivas"
            :key="s.id"
            class="rounded-xl border border-[#E6CCD2] bg-[#FBF2F4] p-4"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-lg font-bold text-[#481C2B]">{{ s.placa }}</span>
              <span class="rounded-full bg-[#481C2B] px-2.5 py-0.5 text-[11px] font-bold text-white">
                {{ s.estado }}
              </span>
            </div>
            <div class="mt-3 grid grid-cols-2 gap-2 text-xs text-[#5E5558]">
              <p>Espacio: <strong class="text-[#29282B]">{{ s.espacio_codigo || 'Buscando…' }}</strong></p>
              <p>Entrada: <strong class="text-[#29282B]">{{ formatHora(s.hora_entrada) }}</strong></p>
              <p>Tiempo: <strong class="text-[#29282B]">{{ s.tiempo_transcurrido_minutos }} min</strong></p>
              <p>
                {{ cuenta?.acceso_especial ? 'Cobro:' : 'Estimado:' }}
                <strong class="text-[#481C2B]">
                  {{ s.monto_estimado_bs === 0 && (cuenta?.acceso_especial || s.tipo_usuario === 'especial')
                    ? 'Exento'
                    : `${s.monto_estimado_bs.toFixed(2)} ${s.moneda}` }}
                </strong>
              </p>
            </div>
          </article>
        </div>

        <div
          v-else
          class="rounded-xl border border-[#E8DFD9] bg-[#FAF8F6] p-4 text-sm text-[#5E5558]"
        >
          No tienes ningún vehículo estacionado en este momento.
        </div>

        <!-- Placas registradas + alta rápida -->
        <div class="flex flex-col justify-between gap-4 border-t border-[#F1ECE8] pt-4 lg:flex-row lg:items-end">
          <div class="space-y-2">
            <p class="text-xs font-semibold uppercase tracking-wide text-[#817579]">
              Mis placas activas ({{ placasActivas.length }})
            </p>
            <div v-if="placasActivas.length > 0" class="flex flex-wrap gap-2">
              <span
                v-for="p in placasActivas"
                :key="p.id"
                class="inline-flex items-center gap-1.5 rounded-xl border border-[#E8DFD9] bg-[#F6F3F0] px-3 py-1.5 text-xs font-bold text-[#29282B]"
              >
                <QrCode :size="14" class="text-[#481C2B]" />
                {{ p.placa }}
              </span>
            </div>
            <p v-else class="text-xs text-[#8B7C7E]">
              Registra la placa de tu vehículo para ver aquí tu espacio asignado, tiempo y cobro en tiempo real.
            </p>
          </div>

          <form
            v-if="cuenta?.puede_editar"
            class="flex flex-wrap items-center gap-2"
            @submit.prevent="onRegistrarPlaca"
          >
            <input
              v-model="nuevaPlaca"
              type="text"
              maxlength="12"
              placeholder="Ej. ABC123"
              class="rounded-xl border border-[#E8DFD9] bg-white px-3 py-2 text-xs font-semibold uppercase text-[#29282B] focus:border-[#481C2B] focus:outline-none"
            />
            <button
              type="submit"
              :disabled="guardandoPlaca"
              class="inline-flex items-center gap-1 rounded-xl bg-[#481C2B] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#603044] disabled:opacity-60"
            >
              <Plus :size="14" />
              {{ guardandoPlaca ? 'Guardando…' : 'Agregar placa' }}
            </button>
          </form>
        </div>

        <p v-if="mensajePlaca" class="rounded-xl bg-emerald-50 p-2.5 text-xs font-medium text-emerald-800">{{ mensajePlaca }}</p>
        <p v-if="errorPlaca" class="rounded-xl bg-red-50 p-2.5 text-xs font-medium text-red-700">{{ errorPlaca }}</p>
      </div>
    </section>

    <!-- Resumen de disponibilidad -->
    <section class="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <article class="rounded-2xl border border-[#D8E5DA] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#EDF4EE] p-3 text-[#64816C]">
            <CircleCheck :size="24" />
          </div>
          <span class="text-sm text-[#64816C]">Disponibles</span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Espacios libres</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ libres }}</p>
        <p class="mt-1 text-sm text-[#817579]">de {{ espaciosHabilitados.length }} espacios habilitados</p>
      </article>

      <article class="rounded-2xl border border-[#E6CCD2] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#F8EDEF] p-3 text-[#481C2B]">
            <CarFront :size="24" />
          </div>
          <span class="text-sm text-[#481C2B]">En uso</span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Espacios ocupados</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ ocupados }}</p>
        <p class="mt-1 text-sm text-[#817579]">de {{ espaciosHabilitados.length }} espacios habilitados</p>
      </article>
    </section>

    <!-- Mapa de espacios en vivo (privado: solo resalta tus propios vehículos) -->
    <section class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
      <div class="mb-5">
        <h2 class="font-bold text-[#29282B]">Estado de los espacios en tiempo real</h2>
        <p class="mt-1 text-sm text-[#8B7C7E]">
          Consulta qué espacios están libres u ocupados (P-06 a P-10).
        </p>
      </div>

      <p v-if="cargandoEspacios" class="text-sm text-[#817579]">Consultando el estado real…</p>

      <div v-else class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <article
          v-for="espacio in espaciosHabilitados"
          :key="espacio.codigo"
          class="flex items-center gap-4 rounded-xl border p-4"
          :class="clasesEstado(espacio.estado_fisico)"
        >
          <div
            class="rounded-xl bg-white p-3"
            :class="espacio.estado_fisico === 'libre' ? 'text-[#64816C]' : espacio.estado_fisico === 'ocupado' ? 'text-[#481C2B]' : 'text-stone-500'"
          >
            <CarFront :size="26" />
          </div>

          <div class="flex-1">
            <p class="font-bold text-[#29282B]">{{ espacio.codigo }}</p>
            <p
              class="mt-1 text-sm font-medium capitalize"
              :class="espacio.estado_fisico === 'libre' ? 'text-[#64816C]' : espacio.estado_fisico === 'ocupado' ? 'text-[#481C2B]' : 'text-stone-500'"
            >
              {{ espacio.estado_fisico === 'desconocido' ? 'sin lectura' : espacio.estado_fisico }}
            </p>
            <p v-if="sessionPorPlaca.get(espacio.codigo)" class="mt-1 text-xs font-bold text-[#481C2B]">
              Tu vehículo: {{ sessionPorPlaca.get(espacio.codigo).placa }}
            </p>
            <p v-else class="mt-1 text-xs text-[#817579]">
              {{ espacio.distancia_cm === null ? 'Sin distancia vigente' : `${espacio.distancia_cm.toFixed(1)} cm` }}
            </p>
          </div>

          <span
            class="h-3 w-3 rounded-full"
            :class="espacio.estado_fisico === 'libre' ? 'bg-[#64816C]' : espacio.estado_fisico === 'ocupado' ? 'bg-[#481C2B]' : 'bg-stone-400'"
          ></span>
        </article>
      </div>
    </section>

    <!-- Timeline de horarios más ocupados hoy -->
    <TimelineOcupacionHoy
      titulo="Horarios más ocupados hoy"
      subtitulo="Consulta la actividad del estacionamiento desde las 00:00 hasta la hora actual."
    />

    <!-- Accesos rápidos del usuario -->
    <section class="grid gap-4 sm:grid-cols-2">
      <button
        type="button"
        class="flex w-full items-center justify-between rounded-2xl border border-[#E8DFD9] bg-white p-5 text-left shadow-sm transition hover:border-[#B58A96]"
        @click="router.push('/app/historial')"
      >
        <div class="flex items-center gap-3">
          <div class="rounded-xl bg-[#F6F3F0] p-3 text-[#481C2B]">
            <Clock3 :size="22" />
          </div>
          <div>
            <p class="font-semibold text-[#29282B]">Mi historial</p>
            <p class="mt-1 text-sm text-[#817579]">
              Consulta tus ingresos, salidas y pagos.
            </p>
          </div>
        </div>
        <ArrowRight :size="20" class="text-[#8B7C7E]" />
      </button>

      <button
        type="button"
        class="flex w-full items-center justify-between rounded-2xl border border-[#E8DFD9] bg-white p-5 text-left shadow-sm transition hover:border-[#B58A96]"
        @click="router.push('/app/perfil')"
      >
        <div class="flex items-center gap-3">
          <div class="rounded-xl bg-[#F6F3F0] p-3 text-[#481C2B]">
            <UserRound :size="22" />
          </div>
          <div>
            <p class="font-semibold text-[#29282B]">Mi perfil y placas</p>
            <p class="mt-1 text-sm text-[#817579]">
              Edita tus datos y administra tus vehículos.
            </p>
          </div>
        </div>
        <ArrowRight :size="20" class="text-[#8B7C7E]" />
      </button>
    </section>
  </main>
</template>
