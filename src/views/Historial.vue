```vue
<script setup>
import { computed } from 'vue'
import { Clock3, ClipboardList } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import ContenidoPanel from '../components/ContenidoPanel.vue'

const router = useRouter()

const session = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('parkiot_session') || 'null')
  } catch {
    return null
  }
})

const esAdministrador = computed(
  () => session.value?.rol === 'administrador',
)

const titulo = computed(() =>
  esAdministrador.value ? 'Historial general' : 'Mi historial',
)

const descripcion = computed(() =>
  esAdministrador.value
    ? 'Consulta los registros de actividad del estacionamiento.'
    : 'Consulta tus movimientos y accesos al estacionamiento.',
)
</script>

<template>
  <ContenidoPanel :titulo="titulo" :descripcion="descripcion">
    <div class="py-8 text-center">
      <div
        class="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-[#D0B995]/20 text-[#481C2B]"
      >
        <ClipboardList :size="30" />
      </div>

      <h2 class="mt-4 text-lg font-semibold text-[#29282B]">
        Aún no hay registros
      </h2>

      <p class="mx-auto mt-2 max-w-md text-sm text-stone-500">
        {{
          esAdministrador
            ? 'Cuando conectemos el backend, aquí aparecerán los registros de actividad de todos los usuarios.'
            : 'Cuando conectemos el backend, aquí aparecerán tus registros de entrada y salida.'
        }}
      </p>

      <div
        class="mx-auto mt-5 inline-flex items-center gap-2 rounded-full bg-stone-100 px-3 py-2 text-xs text-stone-500"
      >
        <Clock3 :size="15" />
        Pendiente de conexión con la base de datos
      </div>

      <button
        v-if="!esAdministrador"
        type="button"
        class="mx-auto mt-6 flex items-center gap-2 rounded-xl bg-[#481C2B] px-4 py-3 text-sm font-medium text-white transition hover:bg-[#603044]"
        @click="router.push('/app/espacios')"
      >
        Consultar espacios
      </button>
    </div>
  </ContenidoPanel>
</template>
```