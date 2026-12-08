<script setup>
import {
  CircleParking,
  LayoutDashboard,
  CarFront,
  Users,
  ScanQrCode,
  Activity,
  Clock3,
  UserRound,
  WalletCards,
} from 'lucide-vue-next'

defineProps({
  rol: {
    type: String,
    default: 'usuario',
  },
})

const adminItems = [
  { label: 'Dashboard', path: '/admin/dashboard', icon: LayoutDashboard },
  { label: 'Estacionamientos', path: '/admin/espacios', icon: CarFront },
  { label: 'Accesos QR y Cámaras', path: '/admin/accesos-qr', icon: ScanQrCode },
  { label: 'Pagos y Acceso Especial', path: '/admin/pagos', icon: WalletCards },
  { label: 'Sensores', path: '/admin/sensores', icon: Activity },
  { label: 'Usuarios', path: '/admin/usuarios', icon: Users },
  { label: 'Historial general', path: '/admin/historial', icon: Clock3 },
  { label: 'Mi perfil', path: '/admin/perfil', icon: UserRound },
]

const userItems = [
  { label: 'Dashboard', path: '/app/dashboard', icon: LayoutDashboard },
  { label: 'Espacios', path: '/app/espacios', icon: CarFront },
  { label: 'Mi historial', path: '/app/historial', icon: Clock3 },
  { label: 'Mi perfil', path: '/app/perfil', icon: UserRound },
]
</script>

<template>
  <aside
    class="flex min-h-screen w-64 shrink-0 flex-col bg-[#29282B] px-4 py-6 text-white"
  >
    <RouterLink
      :to="rol === 'administrador' ? '/admin/dashboard' : '/app/dashboard'"
      class="mb-10 flex items-center gap-3 px-2"
    >
      <span
        class="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#481C2B] text-[#D0B995]"
      >
        <CircleParking :size="28" />
      </span>

      <span>
        <span class="block text-xl font-bold">Parkeooo</span>
        <span class="text-xs text-stone-400">Smart Parking</span>
      </span>
    </RouterLink>

    <p
      class="mb-3 px-3 text-xs font-semibold uppercase tracking-widest text-stone-500"
    >
      {{ rol === 'administrador' ? 'Administración' : 'Mi estacionamiento' }}
    </p>

    <nav class="flex flex-col gap-2">
      <RouterLink
        v-for="item in (rol === 'administrador' ? adminItems : userItems)"
        :key="item.path"
        :to="item.path"
        class="flex items-center gap-3 rounded-xl px-3 py-3 text-sm text-stone-300 transition-colors hover:bg-white/10 hover:text-white"
        active-class="!bg-[#481C2B] !text-white"
      >
        <component :is="item.icon" :size="19" />
        {{ item.label }}
      </RouterLink>
    </nav>

    <div class="mt-auto rounded-2xl border border-white/10 bg-white/5 p-4">
      <p class="text-sm font-semibold text-[#D0B995]">Parkeooo</p>
      <p class="mt-1 text-xs text-stone-400">
        5 espacios habilitados (P-06 a P-10).
      </p>
    </div>
  </aside>
</template>
