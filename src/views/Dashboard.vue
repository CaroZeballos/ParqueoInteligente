
<script setup>
import { computed } from 'vue'
import {
  LayoutDashboard,
  CarFront,
  CircleCheck,
  Activity,
  Users,
  ArrowDownToLine,
  ArrowUpFromLine,
  Clock3,
  Wifi,
  WifiOff,
  QrCode,
  ChevronRight,
  Radio,
} from 'lucide-vue-next'

import { Doughnut, Line, Bar } from 'vue-chartjs'
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Filler,
} from 'chart.js'
import { useEspacios } from '../composables/useEspacios'
import { useEstadisticas } from '../composables/useEstadisticas'

ChartJS.register(
  ArcElement,
  Tooltip,
  Legend,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Filler,
)

const { espacios, cargando, error } = useEspacios()
const { vehiculosHoy, errorEstadisticas } = useEstadisticas()

const totalEspacios = computed(() => espacios.value.length)
const ocupados = computed(
  () => espacios.value.filter((e) => e.estado_fisico === 'ocupado').length,
)
const libres = computed(
  () => espacios.value.filter((e) => e.estado_fisico === 'libre').length,
)
const desconocidos = computed(
  () => espacios.value.filter((e) => !['libre', 'ocupado'].includes(e.estado_fisico)).length,
)
const sensoresInstalados = computed(
  () => espacios.value.filter((e) => e.sensor_instalado).length,
)
const espaciosConEstado = computed(() => ocupados.value + libres.value)
const porcentajeOcupacion = computed(() => espaciosConEstado.value
  ? Math.round((ocupados.value / espaciosConEstado.value) * 100)
  : 0)

const graficoOcupacion = computed(() => ({
  labels: ['Ocupados', 'Libres', 'Desconocidos'],
  datasets: [
    {
      data: [ocupados.value, libres.value, desconocidos.value],
      backgroundColor: ['#481C2B', '#D0B995', '#A8A29E'],
      borderWidth: 0,
      hoverOffset: 5,
    },
  ],
}))

function clasesEspacio(estado) {
  if (estado === 'ocupado') return 'border-[#E6CCD2] bg-[#FBF2F4]'
  if (estado === 'libre') return 'border-[#D8E5DA] bg-[#F2F7F2]'
  return 'border-stone-300 bg-stone-100'
}

const opcionesDona = {
  responsive: true,
  maintainAspectRatio: false,
  cutout: '72%',
  plugins: {
    legend: { display: false },
    tooltip: { enabled: true },
  },
}

const graficoTendencia = {
  labels: ['08:00', '09:00', '10:00', '11:00', '12:00', '13:00', '14:00'],
  datasets: [
    {
      label: 'Espacios ocupados',
      data: [1, 2, 3, 2, 4, 3, 2],
      borderColor: '#481C2B',
      backgroundColor: 'rgba(72, 28, 43, 0.10)',
      fill: true,
      tension: 0.4,
      pointRadius: 3,
      pointBackgroundColor: '#481C2B',
    },
  ],
}

const opcionesLinea = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: {
    y: {
      beginAtZero: true,
      suggestedMax: 5,
      ticks: { stepSize: 1 },
      grid: { color: '#EEE8E4' },
    },
    x: { grid: { display: false } },
  },
}

const graficoAccesos = {
  labels: ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'],
  datasets: [
    {
      label: 'Autorizados',
      data: [12, 19, 15, 22, 18, 25, 14],
      backgroundColor: '#64816C',
      borderRadius: 5,
    },
    {
      label: 'Rechazados',
      data: [2, 1, 3, 2, 1, 4, 1],
      backgroundColor: '#B58A96',
      borderRadius: 5,
    },
  ],
}

const opcionesBarras = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'bottom',
      labels: { usePointStyle: true, boxWidth: 8 },
    },
  },
  scales: {
    y: {
      beginAtZero: true,
      grid: { color: '#EEE8E4' },
    },
    x: { grid: { display: false } },
  },
}

const accesosRecientes = [
  { usuario: 'María Fernández', evento: 'Ingreso', hora: '14:20', resultado: 'Autorizado' },
  { usuario: 'Carlos Rojas', evento: 'Salida', hora: '14:12', resultado: 'Autorizado' },
  { usuario: 'Usuario no identificado', evento: 'Ingreso', hora: '13:58', resultado: 'Rechazado' },
  { usuario: 'Ana Morales', evento: 'Ingreso', hora: '13:45', resultado: 'Autorizado' },
]
</script>

<template>
  <div class="min-h-screen space-y-6 bg-[#F6F3F0] p-4 sm:p-6 lg:p-8">
    <!-- Encabezado -->
    <header class="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
      <div>
        <div class="mb-2 flex items-center gap-2 text-sm text-[#8B7C7E]">
          <LayoutDashboard :size="16" />
          <span>Panel administrativo</span>
          <ChevronRight :size="14" />
          <span>Dashboard</span>
        </div>
        <h1 class="text-2xl font-bold tracking-tight text-[#29282B] sm:text-3xl">
          Resumen del parqueo
        </h1>
        <p class="mt-1 text-sm text-[#817579]">
          Monitorea los espacios, sensores y accesos en un solo lugar.
        </p>
      </div>

      <div
        class="flex w-fit items-center gap-2 rounded-xl border border-[#E8DFD9] bg-white px-4 py-3 text-sm shadow-sm"
        :class="error ? 'text-red-700' : 'text-[#64816C]'"
      >
        <span class="relative flex h-2.5 w-2.5">
          <span class="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#64816C] opacity-40"></span>
          <span class="relative inline-flex h-2.5 w-2.5 rounded-full" :class="error ? 'bg-red-600' : 'bg-[#64816C]'"></span>
        </span>
        <span class="font-semibold">{{ error ? 'Backend sin conexión' : cargando ? 'Conectando…' : 'API conectada' }}</span>
      </div>
    </header>

    <p v-if="error" class="rounded-xl bg-red-50 p-3 text-sm text-red-700">
      {{ error }} Se conserva el último estado recibido.
    </p>

    <!-- Indicadores principales -->
    <section class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#F6F3F0] p-3 text-[#481C2B]">
            <CarFront :size="23" />
          </div>
          <span class="text-xs font-medium text-[#8B7C7E]">Capacidad total</span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Espacios de parqueo</p>
        <div class="mt-1 flex items-end justify-between">
          <span class="text-3xl font-bold text-[#29282B]">{{ totalEspacios }}</span>
          <span class="text-sm text-[#817579]">espacios</span>
        </div>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#F8EDEF] p-3 text-[#481C2B]">
            <CarFront :size="23" />
          </div>
          <span class="rounded-full bg-[#F8EDEF] px-2.5 py-1 text-xs font-semibold text-[#481C2B]">
            {{ porcentajeOcupacion }}%
          </span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Espacios ocupados</p>
        <div class="mt-1 flex items-end justify-between">
          <span class="text-3xl font-bold text-[#29282B]">{{ ocupados }}</span>
          <span class="text-sm text-[#817579]">vehículos</span>
        </div>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#EDF4EE] p-3 text-[#64816C]">
            <CircleCheck :size="23" />
          </div>
          <span class="rounded-full bg-[#EDF4EE] px-2.5 py-1 text-xs font-semibold text-[#64816C]">
            Disponibles
          </span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Espacios libres</p>
        <div class="mt-1 flex items-end justify-between">
          <span class="text-3xl font-bold text-[#29282B]">{{ libres }}</span>
          <span class="text-sm text-[#817579]">espacios</span>
        </div>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#F5F0E5] p-3 text-[#9A8051]">
            <Radio :size="23" />
          </div>
          <span class="flex items-center gap-1 text-xs font-medium text-[#64816C]">
            <Activity :size="14" /> Hardware
          </span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Sensores registrados</p>
        <div class="mt-1 flex items-end justify-between">
          <span class="text-3xl font-bold text-[#29282B]">{{ sensoresInstalados }}/{{ totalEspacios }}</span>
          <span class="text-sm text-[#817579]">instalados</span>
        </div>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#EDF4EE] p-3 text-[#64816C]">
            <ArrowDownToLine :size="23" />
          </div>
          <span class="text-xs font-medium text-[#8B7C7E]">Sensor IR</span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Vehículos detectados hoy</p>
        <div class="mt-1 flex items-end justify-between">
          <span class="text-3xl font-bold text-[#29282B]">{{ vehiculosHoy }}</span>
          <span class="text-sm text-[#817579]">entradas</span>
        </div>
        <p v-if="errorEstadisticas" class="mt-2 text-xs text-red-600">
          Sin actualización del contador
        </p>
      </article>
    </section>

    <!-- Gráficos -->
    <section class="grid grid-cols-1 gap-5 xl:grid-cols-3">
      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div>
          <h2 class="font-bold text-[#29282B]">Ocupación actual</h2>
          <p class="mt-1 text-sm text-[#8B7C7E]">Distribución de espacios</p>
        </div>

        <div class="relative mx-auto mt-5 h-52 max-w-[250px]">
          <Doughnut :data="graficoOcupacion" :options="opcionesDona" />
          <div class="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
            <span class="text-3xl font-bold text-[#29282B]">{{ porcentajeOcupacion }}%</span>
            <span class="text-xs text-[#8B7C7E]">ocupación</span>
          </div>
        </div>

        <div class="mt-5 flex justify-center gap-6">
          <div class="flex items-center gap-2 text-sm text-[#5E5558]">
            <span class="h-3 w-3 rounded-full bg-[#481C2B]"></span>
            Ocupados <strong>{{ ocupados }}</strong>
          </div>
          <div class="flex items-center gap-2 text-sm text-[#5E5558]">
            <span class="h-3 w-3 rounded-full bg-[#D0B995]"></span>
            Libres <strong>{{ libres }}</strong>
          </div>
          <div class="flex items-center gap-2 text-sm text-[#5E5558]">
            <span class="h-3 w-3 rounded-full bg-stone-400"></span>
            Desconocidos <strong>{{ desconocidos }}</strong>
          </div>
        </div>
      </article>

      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm xl:col-span-2">
        <div class="mb-5">
          <h2 class="font-bold text-[#29282B]">Tendencia de ocupación</h2>
          <p class="mt-1 text-sm text-[#8B7C7E]">
            Ejemplo de espacios ocupados durante el día
          </p>
        </div>
        <div class="h-64">
          <Line :data="graficoTendencia" :options="opcionesLinea" />
        </div>
      </article>
    </section>

    <section class="grid grid-cols-1 gap-5 xl:grid-cols-2">
      <!-- Mapa visual de espacios -->
      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="flex items-start justify-between gap-3">
          <div>
            <h2 class="font-bold text-[#29282B]">Estado de los espacios</h2>
            <p class="mt-1 text-sm text-[#8B7C7E]">
              Vista de los cinco parqueos
            </p>
          </div>
          <span class="rounded-lg bg-[#F6F3F0] p-2 text-[#481C2B]">
            <CarFront :size="20" />
          </span>
        </div>

        <div class="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3">
          <div
            v-for="espacio in espacios"
            :key="espacio.codigo"
            class="rounded-xl border p-4 transition"
            :class="clasesEspacio(espacio.estado_fisico)"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-sm font-bold text-[#29282B]">{{ espacio.codigo }}</span>
              <span
                class="h-2.5 w-2.5 rounded-full"
                :class="espacio.estado_fisico === 'ocupado' ? 'bg-[#481C2B]' : espacio.estado_fisico === 'libre' ? 'bg-[#64816C]' : 'bg-stone-400'"
              ></span>
            </div>
            <CarFront
              :size="35"
              class="mx-auto my-4"
              :class="espacio.estado_fisico === 'ocupado' ? 'text-[#481C2B]' : espacio.estado_fisico === 'libre' ? 'text-[#64816C]' : 'text-stone-500'"
            />
            <p
              class="text-center text-sm font-semibold capitalize"
              :class="espacio.estado_fisico === 'ocupado' ? 'text-[#481C2B]' : espacio.estado_fisico === 'libre' ? 'text-[#64816C]' : 'text-stone-500'"
            >
              {{ espacio.sensor_instalado ? espacio.estado_fisico : 'sensor no instalado' }}
            </p>
            <p class="mt-1 text-center text-xs text-[#817579]">
              {{ espacio.distancia_cm === null ? 'Sin distancia vigente' : `${espacio.distancia_cm.toFixed(1)} cm` }}
            </p>
          </div>
        </div>

        <div class="mt-5 flex flex-wrap gap-4 border-t border-[#EEE8E4] pt-4 text-xs text-[#817579]">
          <span class="flex items-center gap-2">
            <span class="h-2.5 w-2.5 rounded-full bg-[#64816C]"></span>
            Libre
          </span>
          <span class="flex items-center gap-2">
            <span class="h-2.5 w-2.5 rounded-full bg-[#481C2B]"></span>
            Ocupado
          </span>
          <span class="flex items-center gap-2">
            <span class="h-2.5 w-2.5 rounded-full bg-stone-400"></span>
            Desconocido / no instalado
          </span>
        </div>
      </article>

      <!-- Actividad de accesos -->
      <article class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
        <div class="mb-5">
          <h2 class="font-bold text-[#29282B]">Actividad de accesos</h2>
          <p class="mt-1 text-sm text-[#8B7C7E]">
            Ejemplo semanal de ingresos autorizados y rechazados
          </p>
        </div>
        <div class="h-64">
          <Bar :data="graficoAccesos" :options="opcionesBarras" />
        </div>
      </article>
    </section>

    <!-- Accesos recientes -->
    <section class="overflow-hidden rounded-2xl border border-[#E8DFD9] bg-white shadow-sm">
      <div class="flex items-center justify-between border-b border-[#EEE8E4] p-5">
        <div>
          <h2 class="font-bold text-[#29282B]">Accesos recientes</h2>
          <p class="mt-1 text-sm text-[#8B7C7E]">
            Ejemplos de eventos registrados
          </p>
        </div>
        <Clock3 :size="21" class="text-[#8B7C7E]" />
      </div>

      <div class="overflow-x-auto">
        <table class="w-full min-w-[540px] text-left text-sm">
          <thead class="bg-[#FAF8F6] text-xs uppercase tracking-wide text-[#8B7C7E]">
            <tr>
              <th class="px-5 py-3 font-semibold">Usuario</th>
              <th class="px-5 py-3 font-semibold">Evento</th>
              <th class="px-5 py-3 font-semibold">Hora</th>
              <th class="px-5 py-3 font-semibold">Resultado</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#F0EAE6]">
            <tr v-for="(acceso, index) in accesosRecientes" :key="index">
              <td class="px-5 py-4 font-medium text-[#29282B]">
                {{ acceso.usuario }}
              </td>
              <td class="px-5 py-4 text-[#5E5558]">
                <span class="inline-flex items-center gap-2">
                  <ArrowDownToLine v-if="acceso.evento === 'Ingreso'" :size="16" />
                  <ArrowUpFromLine v-else :size="16" />
                  {{ acceso.evento }}
                </span>
              </td>
              <td class="px-5 py-4 text-[#817579]">{{ acceso.hora }}</td>
              <td class="px-5 py-4">
                <span
                  class="rounded-full px-3 py-1 text-xs font-semibold"
                  :class="acceso.resultado === 'Autorizado'
                    ? 'bg-[#EDF4EE] text-[#64816C]'
                    : 'bg-[#F8EDEF] text-[#481C2B]'"
                >
                  {{ acceso.resultado }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <p class="text-center text-xs text-[#9A8D90]">
      ParkIoT · Espacios actualizados desde la API · Accesos y gráficas históricas aún son ejemplos
    </p>
  </div>
</template>
