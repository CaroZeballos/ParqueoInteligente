
<script setup>
import { ScanQrCode } from 'lucide-vue-next'
import ContenidoPanel from '../components/ContenidoPanel.vue'
</script>

<template>
  <ContenidoPanel
    titulo="Accesos QR"
    descripcion="Gestión de códigos de acceso."
  >
    <div class="py-8 text-center">
      <ScanQrCode :size="52" class="mx-auto text-[#8C5265]" />

      <h2 class="mt-4 text-lg font-semibold">
        Gestión de códigos QR
      </h2>

      <p class="mx-auto mt-2 max-w-md text-sm text-stone-500">
        La generación y validación de códigos se implementará con la API REST.
      </p>

      <span class="mt-5 inline-flex rounded-full bg-[#D0B995]/20 px-3 py-1 text-xs">
        Módulo en preparación
      </span>
    </div>
  </ContenidoPanel>
</template>
