
<script setup>
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { useEspacios } from '../composables/useEspacios'

const { espacios, cargando, error } = useEspacios()

function estadoVisible(espacio) {
  if (!espacio.sensor_instalado) return 'Sensor no instalado'
  return espacio.estado_fisico.replaceAll('_', ' ')
}

function clasesEstado(espacio) {
  if (espacio.estado_fisico === 'ocupado') return 'border-[#B58A96]/40 bg-[#B58A96]/10'
  if (espacio.estado_fisico === 'libre') return 'border-[#64816C]/30 bg-[#64816C]/10'
  return 'border-stone-300 bg-stone-100'
}
</script>

<template>
  <ContenidoPanel
    titulo="Espacios de estacionamiento"
    descripcion="Consulta la disponibilidad de los espacios."
  >
    <p v-if="cargando" class="text-sm text-stone-500">Consultando espacios…</p>
    <p v-if="error" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">
      {{ error }} Se conservará el último estado recibido.
    </p>

    <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <div
        v-for="espacio in espacios"
        :key="espacio.codigo"
        class="rounded-xl border p-4"
        :class="clasesEstado(espacio)"
      >
        <p class="font-semibold">{{ espacio.codigo }}</p>
        <p class="mt-2 text-sm capitalize">{{ estadoVisible(espacio) }}</p>
        <p class="mt-1 text-xs text-stone-500">
          Distancia: {{ espacio.distancia_cm === null ? '—' : `${espacio.distancia_cm.toFixed(1)} cm` }}
        </p>
      </div>
    </div>

    <p class="mt-5 text-xs text-stone-400">
      P-01 y P-02 reciben datos reales. P-03, P-04 y P-05 todavía no tienen sensor.
    </p>
  </ContenidoPanel>
</template>
