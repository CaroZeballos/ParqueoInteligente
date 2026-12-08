<script setup>
import { ref, watch } from 'vue'
import { CarFront, Check, Plus, ShieldCheck, UserRound } from 'lucide-vue-next'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { useMiCuenta } from '../composables/useMiCuenta'

const {
  cuenta,
  cargando,
  error,
  actualizarPerfil,
  agregarPlaca,
  actualizarPlaca,
} = useMiCuenta(0)

const formNombre = ref('')
const formTelefono = ref('')
const formPassword = ref('')
const guardandoPerfil = ref(false)
const mensajePerfil = ref('')
const errorPerfil = ref('')

const nuevaPlaca = ref('')
const guardandoPlaca = ref(false)
const mensajePlaca = ref('')
const errorPlaca = ref('')

watch(
  cuenta,
  (val) => {
    if (!val) return
    formNombre.value = val.nombre || ''
    formTelefono.value = val.telefono || ''
  },
  { immediate: true },
)

async function onGuardarPerfil() {
  mensajePerfil.value = ''
  errorPerfil.value = ''
  guardandoPerfil.value = true
  try {
    const payload = {
      nombre: formNombre.value.trim(),
      telefono: formTelefono.value.trim() || null,
    }
    if (formPassword.value.trim()) {
      payload.password = formPassword.value.trim()
    }
    await actualizarPerfil(payload)
    formPassword.value = ''
    mensajePerfil.value = 'Datos de tu perfil actualizados.'
  } catch (err) {
    errorPerfil.value = err.message || 'No se pudo actualizar tu perfil.'
  } finally {
    guardandoPerfil.value = false
  }
}

async function onAgregarPlaca() {
  mensajePlaca.value = ''
  errorPlaca.value = ''
  if (!nuevaPlaca.value.trim()) {
    errorPlaca.value = 'Ingresa una placa válida.'
    return
  }
  guardandoPlaca.value = true
  try {
    const res = await agregarPlaca(nuevaPlaca.value)
    nuevaPlaca.value = ''
    mensajePlaca.value = `Placa ${res.placa} registrada en tu cuenta.`
  } catch (err) {
    errorPlaca.value = err.message || 'No se pudo agregar la placa.'
  } finally {
    guardandoPlaca.value = false
  }
}

async function onTogglePlaca(placaObj) {
  mensajePlaca.value = ''
  errorPlaca.value = ''
  try {
    const res = await actualizarPlaca(placaObj.id, { activo: !placaObj.activo })
    mensajePlaca.value = `Placa ${res.placa} ${res.activo ? 'reactivada' : 'desactivada'}.`
  } catch (err) {
    errorPlaca.value = err.message || 'No se pudo actualizar la placa.'
  }
}
</script>

<template>
  <ContenidoPanel
    titulo="Mi perfil"
    descripcion="Administra tu información personal y las placas de tus vehículos."
  >
    <p v-if="cargando" class="text-sm text-stone-500">Cargando información de cuenta…</p>
    <p v-if="error" class="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{{ error }}</p>

    <div v-if="cuenta" class="space-y-8">
      <div class="flex flex-wrap items-center justify-between gap-4 border-b border-stone-200 pb-6">
        <div class="flex items-center gap-4">
          <div class="flex h-16 w-16 items-center justify-center rounded-2xl bg-[#481C2B] text-white">
            <UserRound :size="30" />
          </div>
          <div>
            <h2 class="text-lg font-bold text-[#29282B]">{{ cuenta.nombre }}</h2>
            <p class="text-sm text-stone-500">{{ cuenta.correo || 'Sin correo' }}</p>
            <div class="mt-2 flex flex-wrap gap-2">
              <span class="inline-flex rounded-full bg-[#D0B995]/25 px-3 py-1 text-xs font-semibold text-[#481C2B]">
                {{ cuenta.tipo_usuario }}
              </span>
              <span
                v-if="cuenta.acceso_especial"
                class="inline-flex items-center gap-1 rounded-full bg-[#EDF4EE] px-3 py-1 text-xs font-semibold text-[#4C6854]"
              >
                <ShieldCheck :size="13" /> Acceso especial exento
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Formulario de perfil para usuarios registrados -->
      <form v-if="cuenta.puede_editar" class="grid gap-4 sm:grid-cols-2" @submit.prevent="onGuardarPerfil">
        <div>
          <label class="mb-1 block text-xs font-semibold text-[#5E5558]">Nombre completo</label>
          <input
            v-model="formNombre"
            type="text"
            required
            minlength="2"
            class="w-full rounded-xl border border-[#E8DFD9] bg-white px-3.5 py-2.5 text-sm text-[#29282B] focus:border-[#481C2B] focus:outline-none"
          />
        </div>

        <div>
          <label class="mb-1 block text-xs font-semibold text-[#5E5558]">Teléfono</label>
          <input
            v-model="formTelefono"
            type="text"
            placeholder="Ej. 70012345"
            class="w-full rounded-xl border border-[#E8DFD9] bg-white px-3.5 py-2.5 text-sm text-[#29282B] focus:border-[#481C2B] focus:outline-none"
          />
        </div>

        <div class="sm:col-span-2">
          <label class="mb-1 block text-xs font-semibold text-[#5E5558]">
            Nueva contraseña (opcional · mínimo 8 caracteres)
          </label>
          <input
            v-model="formPassword"
            type="password"
            minlength="8"
            autocomplete="new-password"
            placeholder="Déjalo vacío para mantener tu contraseña actual"
            class="w-full rounded-xl border border-[#E8DFD9] bg-white px-3.5 py-2.5 text-sm text-[#29282B] focus:border-[#481C2B] focus:outline-none"
          />
        </div>

        <div class="sm:col-span-2 flex flex-wrap items-center gap-3">
          <button
            type="submit"
            :disabled="guardandoPerfil"
            class="inline-flex items-center gap-1.5 rounded-xl bg-[#481C2B] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#603044] disabled:opacity-60"
          >
            <Check :size="16" />
            {{ guardandoPerfil ? 'Guardando…' : 'Guardar cambios' }}
          </button>
          <span v-if="mensajePerfil" class="text-xs font-medium text-emerald-700">{{ mensajePerfil }}</span>
          <span v-if="errorPerfil" class="text-xs font-medium text-red-700">{{ errorPerfil }}</span>
        </div>
      </form>

      <p v-else class="rounded-xl border border-stone-200 bg-stone-50 p-4 text-sm text-stone-600">
        Esta es la cuenta administrativa base del sistema; gestiona las cuentas operativas desde el módulo de Usuarios.
      </p>

      <!-- Mis vehículos / placas -->
      <section v-if="cuenta.puede_editar" class="space-y-4 border-t border-stone-200 pt-6">
        <div>
          <h3 class="font-bold text-[#29282B]">Mis vehículos y placas</h3>
          <p class="mt-0.5 text-xs text-stone-500">
            Asocia las placas que conduces para consultar en vivo tu espacio asignado, tiempo y cobros.
          </p>
        </div>

        <form class="flex flex-wrap items-center gap-2" @submit.prevent="onAgregarPlaca">
          <input
            v-model="nuevaPlaca"
            type="text"
            maxlength="12"
            placeholder="Nueva placa (ej. ABC123)"
            class="rounded-xl border border-[#E8DFD9] bg-white px-3.5 py-2 text-sm font-semibold uppercase text-[#29282B] focus:border-[#481C2B] focus:outline-none"
          />
          <button
            type="submit"
            :disabled="guardandoPlaca"
            class="inline-flex items-center gap-1 rounded-xl bg-[#481C2B] px-4 py-2 text-sm font-semibold text-white hover:bg-[#603044] disabled:opacity-60"
          >
            <Plus :size="16" />
            {{ guardandoPlaca ? 'Agregando…' : 'Agregar placa' }}
          </button>
        </form>

        <p v-if="mensajePlaca" class="rounded-xl bg-emerald-50 p-2.5 text-xs font-medium text-emerald-800">{{ mensajePlaca }}</p>
        <p v-if="errorPlaca" class="rounded-xl bg-red-50 p-2.5 text-xs font-medium text-red-700">{{ errorPlaca }}</p>

        <div v-if="cuenta.placas.length === 0" class="rounded-xl border border-stone-200 bg-stone-50 p-4 text-sm text-stone-500">
          Todavía no tienes placas registradas.
        </div>

        <div v-else class="grid gap-3 sm:grid-cols-2">
          <div
            v-for="pl in cuenta.placas"
            :key="pl.id"
            class="flex items-center justify-between gap-3 rounded-xl border border-[#E8DFD9] bg-[#FAF8F6] p-3.5"
          >
            <div class="flex items-center gap-3">
              <div class="rounded-lg bg-white p-2 text-[#481C2B]">
                <CarFront :size="18" />
              </div>
              <div>
                <p class="font-bold text-[#29282B]">{{ pl.placa }}</p>
                <p class="text-[11px] text-stone-500">
                  {{ pl.activo ? 'Activa' : 'Inactiva' }} ·
                  {{ pl.acceso_especial ? 'Acceso especial' : 'Tarifa visitante' }}
                </p>
              </div>
            </div>

            <button
              type="button"
              class="rounded-lg border px-2.5 py-1 text-xs font-semibold transition"
              :class="pl.activo
                ? 'border-stone-300 bg-white text-stone-700 hover:bg-stone-100'
                : 'border-[#D8E5DA] bg-[#EDF4EE] text-[#4C6854] hover:bg-[#dceadf]'"
              @click="onTogglePlaca(pl)"
            >
              {{ pl.activo ? 'Desactivar' : 'Reactivar' }}
            </button>
          </div>
        </div>
      </section>
    </div>
  </ContenidoPanel>
</template>
