
<script setup>
import { computed } from 'vue'
import { CarFront, CircleCheck, Clock3, ArrowRight } from 'lucide-vue-next'
import { useRouter } from 'vue-router'

const router = useRouter()

// Datos provisionales de demostración.
const espacios = [
  { codigo: 'P-01', estado: 'ocupado' },
  { codigo: 'P-02', estado: 'libre' },
  { codigo: 'P-03', estado: 'ocupado' },
  { codigo: 'P-04', estado: 'libre' },
  { codigo: 'P-05', estado: 'libre' },
]

const libres = computed(
  () => espacios.filter((espacio) => espacio.estado === 'libre').length,
)

const ocupados = computed(
  () => espacios.filter((espacio) => espacio.estado === 'ocupado').length,
)
</script>

<template>
  <main class="min-h-screen space-y-6 bg-[#F6F3F0] p-4 sm:p-6 lg:p-8">
    <header>
      <p class="text-sm text-[#8B7C7E]">Mi espacio de estacionamiento</p>
      <h1 class="mt-1 text-2xl font-bold text-[#29282B] sm:text-3xl">
        Disponibilidad del parqueo
      </h1>
      <p class="mt-2 text-sm text-[#817579]">
        Consulta los espacios disponibles antes de estacionar.
      </p>
    </header>

    <section class="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <article class="rounded-2xl border border-[#D8E5DA] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#EDF4EE] p-3 text-[#64816C]">
            <CircleCheck :size="24" />
          </div>
          <span class="text-sm text-[#64816C]">Disponibles</span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Espacios libres</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ libres }}</p>
        <p class="mt-1 text-sm text-[#817579]">de {{ espacios.length }} espacios</p>
      </article>

      <article class="rounded-2xl border border-[#E6CCD2] bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <div class="rounded-xl bg-[#F8EDEF] p-3 text-[#481C2B]">
            <CarFront :size="24" />
          </div>
          <span class="text-sm text-[#481C2B]">En uso</span>
        </div>
        <p class="mt-5 text-sm text-[#817579]">Espacios ocupados</p>
        <p class="mt-1 text-3xl font-bold text-[#29282B]">{{ ocupados }}</p>
        <p class="mt-1 text-sm text-[#817579]">de {{ espacios.length }} espacios</p>
      </article>
    </section>

    <section class="rounded-2xl border border-[#E8DFD9] bg-white p-5 shadow-sm">
      <div class="mb-5">
        <h2 class="font-bold text-[#29282B]">Estado de los espacios</h2>
        <p class="mt-1 text-sm text-[#8B7C7E]">
          Consulta cuáles están libres u ocupados.
        </p>
      </div>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <article
          v-for="espacio in espacios"
          :key="espacio.codigo"
          class="flex items-center gap-4 rounded-xl border p-4"
          :class="espacio.estado === 'libre'
            ? 'border-[#D8E5DA] bg-[#F2F7F2]'
            : 'border-[#E6CCD2] bg-[#FBF2F4]'"
        >
          <div
            class="rounded-xl bg-white p-3"
            :class="espacio.estado === 'libre' ? 'text-[#64816C]' : 'text-[#481C2B]'"
          >
            <CarFront :size="26" />
          </div>

          <div class="flex-1">
            <p class="font-bold text-[#29282B]">{{ espacio.codigo }}</p>
            <p
              class="mt-1 text-sm font-medium capitalize"
              :class="espacio.estado === 'libre' ? 'text-[#64816C]' : 'text-[#481C2B]'"
            >
              {{ espacio.estado }}
            </p>
          </div>

          <span
            class="h-3 w-3 rounded-full"
            :class="espacio.estado === 'libre' ? 'bg-[#64816C]' : 'bg-[#481C2B]'"
          ></span>
        </article>
      </div>
    </section>

    <button
      class="flex w-full items-center justify-between rounded-2xl border border-[#E8DFD9] bg-white p-5 text-left shadow-sm transition hover:border-[#B58A96]"
      @click="router.push('/app/historial')"
    >
      <div class="flex items-center gap-3">
        <div class="rounded-xl bg-[#F6F3F0] p-3 text-[#481C2B]">
          <Clock3 :size="22" />
        </div>
        <div>
          <p class="font-semibold text-[#29282B]">Mi historial</p>
          <p class="mt-1 text-sm text-[#817579]">
            Consulta tus registros personales.
          </p>
        </div>
      </div>
      <ArrowRight :size="20" class="text-[#8B7C7E]" />
    </button>

    <p class="text-center text-xs text-[#9A8D90]">
      ParkIoT · Los datos mostrados son de demostración.
    </p>
  </main>
</template>
