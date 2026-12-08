
<script setup>
import { watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Sidebar from '../components/Sidebar.vue'
import Navbar from '../components/Navbar.vue'
import { useOperacion } from '../composables/useOperacion'

const router = useRouter()
const route = useRoute()
const { estado } = useOperacion(1000)

function abrirAccesoPorIR(detectado, anterior, puerta) {
  if (detectado !== true || anterior === true || route.path === '/admin/accesos-qr') return
  sessionStorage.setItem('parkeooo_ir_popup_puerta', puerta)
  router.push('/admin/accesos-qr')
}

watch(
  () => estado.value?.configuracion?.ir_entrada_detectado,
  (detectado, anterior) => abrirAccesoPorIR(detectado, anterior, 'ENTRADA'),
)

watch(
  () => estado.value?.configuracion?.ir_salida_detectado,
  (detectado, anterior) => abrirAccesoPorIR(detectado, anterior, 'SALIDA'),
)
</script>

<template>
  <div class="flex min-h-screen bg-[#F6F3F0]">
    <Sidebar rol="administrador" />

    <div class="min-w-0 flex-1">
      <Navbar />

      <main class="p-6 md:p-8">
        <RouterView />
      </main>
    </div>
  </div>
</template>
