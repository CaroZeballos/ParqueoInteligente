
<script setup>
import { Activity, Radio } from 'lucide-vue-next'
import ContenidoPanel from '../components/ContenidoPanel.vue'
</script>

<template>
  <ContenidoPanel
    titulo="Sensores IoT"
    descripcion="Supervisión de dispositivos del estacionamiento."
  >
    <div class="rounded-xl border border-stone-200 p-5">
      <div class="flex items-center gap-3">
        <span class="rounded-xl bg-[#D0B995]/20 p-3 text-[#8C5265]">
          <Radio :size="25" />
        </span>

        <div>
          <h2 class="font-semibold">ESP32</h2>
          <p class="mt-1 text-sm text-stone-500">
            Integración pendiente
          </p>
        </div>
      </div>

      <div class="mt-5 flex items-center gap-2 text-sm text-stone-500">
        <Activity :size="17" />
        No hay telemetría real conectada todavía.
      </div>
    </div>
  </ContenidoPanel>
</template>
