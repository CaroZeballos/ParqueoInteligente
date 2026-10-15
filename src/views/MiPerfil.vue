
<script setup>
import { computed } from 'vue'
import { UserRound } from 'lucide-vue-next'
import ContenidoPanel from '../components/ContenidoPanel.vue'

const session = computed(() =>
  JSON.parse(localStorage.getItem('parkiot_session') || 'null')
)
</script>

<template>
  <ContenidoPanel
    titulo="Mi perfil"
    descripcion="Información de tu cuenta."
  >
    <div class="flex items-center gap-4">
      <div class="flex h-16 w-16 items-center justify-center rounded-2xl bg-[#481C2B] text-white">
        <UserRound :size="30" />
      </div>

      <div>
        <h2 class="text-lg font-semibold">{{ session?.nombre }}</h2>
        <p class="mt-1 text-sm text-stone-500">{{ session?.email }}</p>

        <span class="mt-2 inline-flex rounded-full bg-[#D0B995]/20 px-3 py-1 text-xs">
          {{ session?.rol }}
        </span>
      </div>
    </div>

    <p class="mt-6 text-sm text-stone-500">
      La edición del perfil se implementará cuando conectemos el backend.
    </p>
  </ContenidoPanel>
</template>
