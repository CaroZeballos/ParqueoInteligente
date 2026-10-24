
<script setup>
import { onMounted, ref } from 'vue'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { apiRequest } from '../services/api'

const usuarios = ref([])
const cargando = ref(true)
const error = ref('')

async function cargarUsuarios() {
  cargando.value = true
  error.value = ''
  try {
    usuarios.value = await apiRequest('/usuarios')
  } catch (requestError) {
    error.value = requestError.message || 'No se pudo cargar la lista de usuarios.'
  } finally {
    cargando.value = false
  }
}

onMounted(cargarUsuarios)
</script>

<template>
  <ContenidoPanel
    titulo="Usuarios"
    descripcion="Personas registradas en el sistema ParkIoT."
  >
    <p v-if="cargando" class="py-6 text-center text-sm text-stone-500">
      Cargando usuarios…
    </p>

    <p v-else-if="error" class="rounded-xl bg-red-50 p-4 text-sm text-red-700">
      {{ error }}
    </p>

    <div v-else class="overflow-x-auto">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-stone-200 text-stone-500">
          <tr>
            <th class="p-3">Nombre</th>
            <th class="p-3">Correo</th>
            <th class="p-3">Rol</th>
            <th class="p-3">Estado</th>
          </tr>
        </thead>

        <tbody>
          <tr
            v-for="usuario in usuarios"
            :key="usuario.correo"
            class="border-b border-stone-100"
          >
            <td class="p-3 font-medium">{{ usuario.nombre }}</td>
            <td class="p-3">{{ usuario.correo }}</td>
            <td class="p-3">{{ usuario.rol }}</td>
            <td class="p-3">
              <span
                class="rounded-full px-3 py-1 text-xs font-semibold"
                :class="usuario.activo ? 'bg-emerald-50 text-emerald-700' : 'bg-stone-100 text-stone-500'"
              >
                {{ usuario.activo ? 'Activo' : 'Inactivo' }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <p v-if="!cargando && !error" class="mt-4 text-xs text-stone-400">
      {{ usuarios.length }} cuenta{{ usuarios.length === 1 ? '' : 's' }} registrada{{ usuarios.length === 1 ? '' : 's' }}.
    </p>
  </ContenidoPanel>
</template>
