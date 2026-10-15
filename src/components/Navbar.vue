```vue
<script setup>
import { computed } from 'vue'
import { Bell, LogOut, UserRound } from 'lucide-vue-next'
import { useRouter } from 'vue-router'

const router = useRouter()

function obtenerSesion() {
  try {
    return JSON.parse(localStorage.getItem('parkiot_session') || 'null')
  } catch {
    localStorage.removeItem('parkiot_session')
    return null
  }
}

const session = computed(obtenerSesion)

const rutaPerfil = computed(() =>
  session.value?.rol === 'administrador'
    ? '/admin/perfil'
    : '/app/perfil'
)

function salir() {
  localStorage.removeItem('parkiot_session')
  router.replace('/')
}
</script>

<template>
  <header
    class="flex items-center justify-between gap-4 border-b border-stone-200 bg-white px-6 py-4"
  >
    <div>
      <p class="text-xs text-stone-500">
        ParkIoT / Estacionamiento inteligente
      </p>
      <h2 class="text-lg font-semibold text-stone-800">
        {{ session?.nombre || 'Usuario' }}
      </h2>
    </div>

    <div class="flex items-center gap-3">
      <button
        type="button"
        aria-label="Notificaciones (próximamente)"
        title="Notificaciones próximamente"
        class="rounded-xl p-2 text-stone-400"
        disabled
      >
        <Bell :size="20" />
      </button>

      <RouterLink
        :to="rutaPerfil"
        aria-label="Mi perfil"
        class="rounded-xl p-2 text-stone-600 hover:bg-stone-100"
      >
        <UserRound :size="20" />
      </RouterLink>

      <button
        type="button"
        @click="salir"
        class="flex items-center gap-2 rounded-xl bg-[#481C2B] px-4 py-2 text-sm text-white transition hover:bg-[#603044]"
      >
        <LogOut :size="16" />
        Salir
      </button>
    </div>
  </header>
</template>
```