<script setup>
import { computed } from 'vue'
import { Activity, Radio } from 'lucide-vue-next'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { useOperacion } from '../composables/useOperacion'

const { estado, cargando, error } = useOperacion()
const espacios = computed(() => estado.value?.espacios_habilitados || [])
</script>

<template>
  <ContenidoPanel
    titulo="Sensores IoT y Dispositivos ESP32"
    descripcion="Supervisión en tiempo real de los 5 sensores ultrasónicos funcionales (P-06 a P-10) y barreras IR."
  >
    <p v-if="cargando" class="mb-4 text-sm text-stone-500">Consultando sensores…</p>
    <p v-if="error" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ error }}</p>

    <div v-if="estado" class="space-y-6">
      <div class="rounded-xl border border-stone-200 p-5">
        <div class="flex items-center gap-3">
          <span class="rounded-xl bg-[#D0B995]/20 p-3 text-[#8C5265]">
            <Radio :size="25" />
          </span>
          <div>
            <h2 class="font-semibold">Sensores ultrasónicos habilitados (ESP32 #2)</h2>
            <p class="mt-1 text-sm text-stone-500">
              {{ espacios.length }} espacios funcionales (P-06 a P-10) · Fuera de servicio: {{ estado.espacios_fuera_servicio.join(', ') }}
            </p>
          </div>
        </div>

        <div class="mt-5 grid gap-3 sm:grid-cols-2">
          <div
            v-for="sp in espacios"
            :key="sp.codigo"
            class="rounded-xl bg-stone-50 p-4 text-sm"
          >
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2 font-semibold">
                <Activity :size="17" /> {{ sp.codigo }}
              </div>
              <span
                class="rounded-full px-2.5 py-0.5 text-xs font-bold"
                :class="sp.estado_fisico === 'ocupado' ? 'bg-[#481C2B] text-white' : sp.estado_fisico === 'libre' ? 'bg-[#64816C] text-white' : 'bg-stone-300 text-stone-700'"
              >
                {{ sp.estado_fisico === 'desconocido' ? 'SIN LECTURA' : sp.estado_fisico.toUpperCase() }}
              </span>
            </div>
            <p class="mt-2 text-stone-600">
              Distancia: {{ sp.distancia_cm === null ? 'Sin lectura vigente' : `${sp.distancia_cm.toFixed(1)} cm` }}
            </p>
            <p class="mt-1 text-xs text-stone-500">
              Placa asociada: {{ sp.placa_asociada || 'Ninguna' }}
            </p>
          </div>
        </div>
      </div>

      <div class="grid gap-4 sm:grid-cols-2">
        <div class="rounded-xl border border-stone-200 p-4 text-sm">
          <h3 class="font-bold text-[#29282B]">Sensores Infrarrojos (ESP32 #3)</h3>
          <p class="mt-2">IR Entrada (GPIO25): <strong>{{ estado.configuracion.ir_entrada_detectado ? 'VEHÍCULO DETECTADO' : 'LIBRE' }}</strong></p>
          <p class="mt-1">IR Salida (GPIO26): <strong>{{ estado.configuracion.ir_salida_detectado ? 'VEHÍCULO DETECTADO' : 'LIBRE' }}</strong></p>
        </div>

        <div class="rounded-xl border border-stone-200 p-4 text-sm">
          <h3 class="font-bold text-[#29282B]">Dispositivos ESP32 registrados</h3>
          <p v-if="estado.dispositivos.length === 0" class="mt-2 text-xs text-stone-500">
            Sin dispositivos registrados en base de datos aún.
          </p>
          <ul v-else class="mt-2 space-y-1 text-xs">
            <li v-for="d in estado.dispositivos" :key="d.identificador" class="flex justify-between">
              <span>{{ d.identificador }} ({{ d.nombre }})</span>
              <strong :class="d.en_linea ? 'text-[#64816C]' : 'text-stone-500'">
                {{ d.en_linea ? 'En línea' : 'Sin reporte reciente' }}
              </strong>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </ContenidoPanel>
</template>
