<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Bar } from 'vue-chartjs'
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js'
import { Clock3, Flame } from 'lucide-vue-next'
import { apiRequest } from '../services/api'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

const props = defineProps({
  titulo: {
    type: String,
    default: 'Timeline de ocupación de hoy',
  },
  subtitulo: {
    type: String,
    default: 'Horarios con mayor uso acumulado desde las 00:00 hasta la hora actual.',
  },
})

const datos = ref(null)
const cargando = ref(true)
const error = ref('')
let timer = null

async function cargarTimeline() {
  try {
    datos.value = await apiRequest('/operacion/ocupacion-hoy')
    error.value = ''
  } catch (err) {
    error.value = err.message || 'No se pudo cargar el timeline horario.'
  } finally {
    cargando.value = false
  }
}

onMounted(() => {
  cargarTimeline()
  timer = window.setInterval(cargarTimeline, 10000)
})

onUnmounted(() => {
  if (timer !== null) window.clearInterval(timer)
})

const puntos = computed(() => datos.value?.puntos || [])
const capacidadTotal = computed(() => Math.max(1, datos.value?.capacidad_total || 5))
const horaPico = computed(() => datos.value?.hora_pico || null)

const topHorarios = computed(() => {
  return [...puntos.value]
    .filter((p) => p.ocupados_max > 0 || p.ingresos > 0)
    .sort((a, b) => b.ocupados_max - a.ocupados_max || b.ingresos - a.ingresos || b.hora_num - a.hora_num)
    .slice(0, 4)
})

const chartData = computed(() => {
  const maxVal = horaPico.value?.ocupados_max || 0
  return {
    labels: puntos.value.map((p) => p.hora),
    datasets: [
      {
        label: 'Vehículos simultáneos (máx.)',
        data: puntos.value.map((p) => p.ocupados_max),
        backgroundColor: puntos.value.map((p) => {
          if (p.ocupados_max > 0 && p.ocupados_max === maxVal) return '#481C2B'
          if (p.ocupados_max > 0) return '#64816C'
          return '#E8DFD9'
        }),
        borderRadius: 6,
        borderSkipped: false,
        maxBarThickness: 28,
      },
    ],
  }
})

const chartOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: '#29282B',
      titleColor: '#FFFFFF',
      bodyColor: '#F6F3F0',
      padding: 10,
      callbacks: {
        label(ctx) {
          const point = puntos.value[ctx.dataIndex]
          if (!point) return ''
          return [
            `Ocupación máx.: ${point.ocupados_max}/${capacidadTotal.value} (${point.ocupacion_pct}%)`,
            `Ingresos en esa hora: ${point.ingresos}`,
          ]
        },
      },
    },
  },
  scales: {
    x: {
      grid: { display: false },
      ticks: {
        color: '#817579',
        font: { size: 11 },
      },
    },
    y: {
      beginAtZero: true,
      suggestedMax: capacidadTotal.value,
      ticks: {
        stepSize: 1,
        precision: 0,
        color: '#817579',
        font: { size: 11 },
      },
      grid: {
        color: '#F1ECE8',
      },
    },
  },
}))
</script>

<template>
  <section class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
    <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
      <div>
        <div class="flex items-center gap-2">
          <Clock3 :size="18" class="text-[#481C2B]" />
          <h2 class="font-bold text-[#29282B]">{{ props.titulo }}</h2>
        </div>
        <p class="mt-1 text-xs text-[#8B7C7E]">
          {{ props.subtitulo }}
          <span v-if="datos"> · Fecha: {{ datos.fecha }}</span>
        </p>
      </div>

      <div
        v-if="horaPico"
        class="inline-flex w-fit items-center gap-2 rounded-xl border border-[#E6CCD2] bg-[#FBF2F4] px-3 py-2 text-xs font-bold text-[#481C2B]"
      >
        <Flame :size="15" />
        <span>
          Más ocupado: {{ horaPico.hora }} · {{ horaPico.ocupados_max }}/{{ capacidadTotal }} ({{ horaPico.ocupacion_pct }}%)
        </span>
      </div>
      <div
        v-else-if="!cargando"
        class="inline-flex w-fit items-center rounded-xl border border-stone-200 bg-stone-50 px-3 py-2 text-xs text-stone-600"
      >
        Sin actividad registrada hoy todavía
      </div>
    </div>

    <p v-if="error" class="mt-3 rounded-xl bg-red-50 p-3 text-xs text-red-700">{{ error }}</p>

    <div v-else-if="cargando" class="mt-4 flex h-56 items-center justify-center text-sm text-[#817579]">
      Cargando timeline horario…
    </div>

    <div v-else class="mt-4">
      <div class="h-60 w-full">
        <Bar :data="chartData" :options="chartOptions" />
      </div>

      <div class="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#F1ECE8] pt-3 text-xs">
        <div class="flex flex-wrap items-center gap-4 text-[#5E5558]">
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2.5 w-2.5 rounded-sm bg-[#481C2B]"></span>
            Horario pico
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2.5 w-2.5 rounded-sm bg-[#64816C]"></span>
            Con actividad
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2.5 w-2.5 rounded-sm bg-[#E8DFD9]"></span>
            Sin ocupación
          </span>
        </div>

        <div v-if="topHorarios.length > 0" class="flex flex-wrap items-center gap-1.5">
          <span class="font-semibold text-[#817579]">Top hoy:</span>
          <span
            v-for="item in topHorarios"
            :key="item.hora"
            class="rounded-lg border border-[#E8DFD9] bg-[#F6F3F0] px-2 py-1 font-semibold text-[#29282B]"
          >
            {{ item.hora }} · {{ item.ocupados_max }} veh ({{ item.ingresos }} ing.)
          </span>
        </div>
      </div>
    </div>
  </section>
</template>
