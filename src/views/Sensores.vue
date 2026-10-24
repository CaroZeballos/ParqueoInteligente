
<script setup>
import { Activity, Radio } from 'lucide-vue-next'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { useEspacios } from '../composables/useEspacios'

const { espacios, cargando, error } = useEspacios()
</script>

<template>
  <ContenidoPanel
    titulo="Sensores IoT"
    descripcion="Supervisión de dispositivos del estacionamiento."
  >
    <p v-if="cargando" class="mb-4 text-sm text-stone-500">Consultando sensores…</p>
    <p v-if="error" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ error }}</p>

    <div class="rounded-xl border border-stone-200 p-5">
      <div class="flex items-center gap-3">
        <span class="rounded-xl bg-[#D0B995]/20 p-3 text-[#8C5265]">
          <Radio :size="25" />
        </span>

        <div>
          <h2 class="font-semibold">ESP32</h2>
          <p class="mt-1 text-sm text-stone-500">
            Dos sensores físicos configurados
          </p>
        </div>
      </div>

      <div class="mt-5 grid gap-3 sm:grid-cols-2">
        <div
          v-for="espacio in espacios.filter((item) => item.sensor_instalado)"
          :key="espacio.codigo"
          class="rounded-xl bg-stone-50 p-4 text-sm"
        >
          <div class="flex items-center gap-2 font-semibold">
            <Activity :size="17" /> {{ espacio.codigo }} · HC-SR04 #{{ espacio.numero_sensor_fisico }}
          </div>
          <p class="mt-2 capitalize text-stone-600">Estado: {{ espacio.estado_fisico }}</p>
          <p class="mt-1 text-stone-500">
            {{ espacio.distancia_cm === null ? 'Sin lectura vigente' : `${espacio.distancia_cm.toFixed(1)} cm` }}
          </p>
        </div>
      </div>
    </div>
  </ContenidoPanel>
</template>
