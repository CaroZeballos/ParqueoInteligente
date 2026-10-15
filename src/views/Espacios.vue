
<script setup>
import ContenidoPanel from '../components/ContenidoPanel.vue'

const espacios = [
  { id: 'E-01', estado: 'Ocupado' },
  { id: 'E-02', estado: 'Disponible' },
  { id: 'E-03', estado: 'Ocupado' },
  { id: 'E-04', estado: 'Disponible' },
  { id: 'E-05', estado: 'Disponible' },
  { id: 'E-06', estado: 'Ocupado' },
]
</script>

<template>
  <ContenidoPanel
    titulo="Espacios de estacionamiento"
    descripcion="Consulta la disponibilidad de los espacios."
  >
    <div class="flex flex-wrap gap-3">
      <div
        v-for="espacio in espacios"
        :key="espacio.id"
        class="min-w-32 flex-1 rounded-xl border p-4"
        :class="espacio.estado === 'Ocupado'
          ? 'border-[#B58A96]/40 bg-[#B58A96]/10'
          : 'border-[#64816C]/30 bg-[#64816C]/10'"
      >
        <p class="font-semibold">{{ espacio.id }}</p>
        <p class="mt-2 text-sm">{{ espacio.estado }}</p>
      </div>
    </div>

    <p class="mt-5 text-xs text-stone-400">
      Estados de ejemplo; la disponibilidad real dependerá de los sensores.
    </p>
  </ContenidoPanel>
</template>
