
<script setup>
import ContenidoPanel from '../components/ContenidoPanel.vue'

const usuarios = [
  {
    nombre: 'Administrador ParkIoT',
    correo: 'admin@parkiot.com',
    rol: 'Administrador',
  },
  {
    nombre: 'Usuario ParkIoT',
    correo: 'usuario@parkiot.com',
    rol: 'Usuario',
  },
]
</script>

<template>
  <ContenidoPanel
    titulo="Usuarios"
    descripcion="Usuarios disponibles en esta demostración."
  >
    <div class="overflow-x-auto">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-stone-200 text-stone-500">
          <tr>
            <th class="p-3">Nombre</th>
            <th class="p-3">Correo</th>
            <th class="p-3">Rol</th>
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
          </tr>
        </tbody>
      </table>
    </div>

    <p class="mt-4 text-xs text-stone-400">
      Listado estático de prueba; todavía no permite crear ni editar usuarios.
    </p>
  </ContenidoPanel>
</template>
