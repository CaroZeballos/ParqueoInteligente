
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { apiRequest } from '../services/api'
import {
  CircleParking,
  Mail,
  LockKeyhole,
  Eye,
  EyeOff,
  ArrowRight,
} from 'lucide-vue-next'

const router = useRouter()
const modoRegistro = ref(false)
const nombre = ref('')
const email = ref('')
const password = ref('')
const confirmarPassword = ref('')
const mostrar = ref(false)
const error = ref('')
const enviando = ref(false)

async function ingresar() {
  const correo = email.value.trim().toLowerCase()
  error.value = ''
  enviando.value = true
  try {
    const cuenta = await apiRequest('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ correo, password: password.value }),
    })
    localStorage.setItem('parkiot_session', JSON.stringify(cuenta))
    router.replace(cuenta.rol === 'administrador' ? '/admin/dashboard' : '/app/dashboard')
  } catch (requestError) {
    error.value = requestError.message || 'No se pudo iniciar sesión.'
  } finally {
    enviando.value = false
  }
}

async function registrarse() {
  const correo = email.value.trim().toLowerCase()
  error.value = ''

  if (password.value !== confirmarPassword.value) {
    error.value = 'Las contraseñas no coinciden.'
    return
  }

  enviando.value = true
  try {
    const cuenta = await apiRequest('/auth/registro', {
      method: 'POST',
      body: JSON.stringify({
        nombre: nombre.value.trim(),
        correo,
        password: password.value,
      }),
    })
    localStorage.setItem('parkiot_session', JSON.stringify(cuenta))
    router.replace('/app/dashboard')
  } catch (requestError) {
    error.value = requestError.message || 'No se pudo crear la cuenta.'
  } finally {
    enviando.value = false
  }
}

function cambiarModo() {
  modoRegistro.value = !modoRegistro.value
  error.value = ''
  password.value = ''
  confirmarPassword.value = ''
}
</script>

<template>
  <main class="grid min-h-screen bg-[#F6F3F0] md:grid-cols-2">
    <section class="flex flex-col justify-between bg-[#481C2B] p-8 text-white md:p-14">
      <div class="flex items-center gap-3">
        <span class="rounded-2xl bg-white/10 p-3 text-[#D0B995]">
          <CircleParking :size="30" />
        </span>

        <div>
          <h1 class="text-2xl font-bold">ParkIoT</h1>
          <p class="text-sm text-white/60">Smart Parking System</p>
        </div>
      </div>

      <div class="my-12">
        <p class="mb-4 text-xs uppercase tracking-[0.25em] text-[#D0B995]">
          Estacionamiento inteligente
        </p>

        <h2 class="text-4xl font-semibold leading-tight md:text-5xl">
          Tu espacio, bajo control.
        </h2>

        <p class="mt-6 max-w-md leading-7 text-white/70">
          Administra espacios, consulta disponibilidad y centraliza
          la gestión de tu estacionamiento desde un solo lugar.
        </p>

        <div class="mt-10 grid grid-cols-3 gap-3">
          <div class="rounded-2xl border border-white/10 p-4">
            <p class="text-sm text-[#D0B995]">Control</p>
            <p class="text-xs text-white/60">De espacios</p>
          </div>

          <div class="rounded-2xl border border-white/10 p-4">
            <p class="text-sm text-[#D0B995]">Accesos</p>
            <p class="text-xs text-white/60">Con QR</p>
          </div>

          <div class="rounded-2xl border border-white/10 p-4">
            <p class="text-sm text-[#D0B995]">IoT</p>
            <p class="text-xs text-white/60">Sensores</p>
          </div>
        </div>
      </div>

      <p class="text-xs text-white/40">
        ParkIoT · Estacionamiento inteligente
      </p>
    </section>

    <section class="flex items-center justify-center p-6 md:p-12">
      <div class="w-full max-w-md">
        <p class="text-sm text-[#8C6B73]">Bienvenido/a</p>

        <h2 class="mt-2 text-3xl font-semibold text-[#29282B]">
          {{ modoRegistro ? 'Crear una cuenta' : 'Iniciar sesión' }}
        </h2>

        <p class="mt-3 mb-8 text-sm text-stone-500">
          {{ modoRegistro
            ? 'Regístrate para consultar la disponibilidad del parqueo.'
            : 'Ingresa tus credenciales para acceder a tu cuenta.' }}
        </p>

        <form class="space-y-5" @submit.prevent="modoRegistro ? registrarse() : ingresar()">
          <div v-if="modoRegistro">
            <label for="nombre" class="mb-2 block text-sm font-medium">
              Nombre completo
            </label>

            <div class="flex items-center gap-3 rounded-xl border border-stone-200 bg-white px-4">
              <input
                id="nombre"
                v-model="nombre"
                type="text"
                autocomplete="name"
                minlength="2"
                maxlength="100"
                placeholder="Tu nombre completo"
                class="w-full bg-transparent py-3.5 text-sm outline-none"
                required
              />
            </div>
          </div>

          <div>
            <label for="email" class="mb-2 block text-sm font-medium">
              Correo electrónico
            </label>

            <div class="flex items-center gap-3 rounded-xl border border-stone-200 bg-white px-4">
              <Mail :size="19" class="text-stone-400" />

              <input
                id="email"
                v-model.trim="email"
                type="email"
                :autocomplete="modoRegistro ? 'email' : 'username'"
                placeholder="nombre@correo.com"
                class="w-full bg-transparent py-3.5 text-sm outline-none"
                required
              />
            </div>
          </div>

          <div>
            <label for="password" class="mb-2 block text-sm font-medium">
              Contraseña
            </label>

            <div class="flex items-center gap-3 rounded-xl border border-stone-200 bg-white px-4">
              <LockKeyhole :size="19" class="text-stone-400" />

              <input
                id="password"
                v-model="password"
                :type="mostrar ? 'text' : 'password'"
                :autocomplete="modoRegistro ? 'new-password' : 'current-password'"
                placeholder="Ingresa tu contraseña"
                minlength="8"
                maxlength="128"
                class="w-full bg-transparent py-3.5 text-sm outline-none"
                required
              />

              <button
                type="button"
                @click="mostrar = !mostrar"
                class="text-stone-400"
                aria-label="Mostrar u ocultar contraseña"
              >
                <EyeOff v-if="mostrar" :size="19" />
                <Eye v-else :size="19" />
              </button>
            </div>
          </div>

          <div v-if="modoRegistro">
            <label for="confirmar-password" class="mb-2 block text-sm font-medium">
              Confirmar contraseña
            </label>

            <div class="flex items-center gap-3 rounded-xl border border-stone-200 bg-white px-4">
              <LockKeyhole :size="19" class="text-stone-400" />
              <input
                id="confirmar-password"
                v-model="confirmarPassword"
                :type="mostrar ? 'text' : 'password'"
                autocomplete="new-password"
                minlength="8"
                maxlength="128"
                placeholder="Repite tu contraseña"
                class="w-full bg-transparent py-3.5 text-sm outline-none"
                required
              />
            </div>
          </div>

          <p
            v-if="error"
            class="rounded-xl bg-red-50 p-3 text-sm text-red-700"
          >
            {{ error }}
          </p>

          <button
            type="submit"
            :disabled="enviando"
            class="flex w-full items-center justify-center gap-2 rounded-xl bg-[#481C2B] px-5 py-4 text-sm font-semibold text-white transition hover:bg-[#603044]"
          >
            {{ enviando
              ? (modoRegistro ? 'Creando cuenta…' : 'Verificando…')
              : (modoRegistro ? 'Crear mi cuenta' : 'Entrar a ParkIoT') }}
            <ArrowRight :size="18" />
          </button>
        </form>

        <p class="mt-5 text-center text-sm text-stone-600">
          {{ modoRegistro ? '¿Ya tienes una cuenta?' : '¿Todavía no tienes cuenta?' }}
          <button
            type="button"
            class="ml-1 font-semibold text-[#481C2B] hover:underline"
            @click="cambiarModo"
          >
            {{ modoRegistro ? 'Inicia sesión' : 'Regístrate' }}
          </button>
        </p>

        <div v-if="!modoRegistro" class="mt-8 rounded-2xl border border-[#D0B995]/50 bg-white p-4 text-sm">
          <p class="mb-2 text-xs font-semibold uppercase tracking-wider text-stone-500">
            Cuentas de demostración
          </p>

          <p><strong>Administrador:</strong> admin@parkiot.com</p>
          <p><strong>Contraseña:</strong> Admin123!</p>

          <hr class="my-3" />

          <p><strong>Usuario:</strong> usuario@parkiot.com</p>
          <p><strong>Contraseña:</strong> Usuario123!</p>
        </div>

        <p class="mt-5 text-center text-xs text-stone-400">
          Acceso validado mediante PostgreSQL.
        </p>
      </div>
    </section>
  </main>
</template>
