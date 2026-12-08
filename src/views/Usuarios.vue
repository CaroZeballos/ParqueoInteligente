<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  CarFront,
  Pencil,
  Plus,
  Search,
  ShieldCheck,
  UserCheck,
  UserPlus,
  UserX,
} from 'lucide-vue-next'
import ContenidoPanel from '../components/ContenidoPanel.vue'
import { apiRequest } from '../services/api'

const router = useRouter()

const usuarios = ref([])
const cargando = ref(true)
const error = ref('')
const requiereRelogin = ref(false)
const mensaje = ref('')
const errorAccion = ref('')
const busqueda = ref('')

// Formulario de creación / edición de usuario
const mostrarFormulario = ref(false)
const editandoUsuario = ref(null)
const formNombre = ref('')
const formCorreo = ref('')
const formTelefono = ref('')
const formTipo = ref('PERSONAL_AUTORIZADO')
const formActivo = ref(true)
const formPassword = ref('')
const formPlacas = ref([''])
const guardando = ref(false)

// Gestión inline de placas asociadas
const usuarioPlacaActiva = ref(null)
const nuevaPlacaTexto = ref('')
const editandoPlaca = ref(null) // { userId, plateId, texto }

const session = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('parkiot_session') || 'null')
  } catch {
    return null
  }
})

const esAdministrador = computed(() => session.value?.rol === 'administrador')

const usuariosFiltrados = computed(() => {
  const q = busqueda.value.trim().toLowerCase()
  if (!q) return usuarios.value
  const qPlaca = q.replace(/[\s\-_]+/g, '')
  return usuarios.value.filter((u) => {
    const matchNombre = u.nombre?.toLowerCase().includes(q)
    const matchCorreo = u.correo?.toLowerCase().includes(q)
    const matchTel = u.telefono?.toLowerCase().includes(q)
    const matchPlaca = (u.placas || []).some((p) =>
      p.placa.toLowerCase().includes(qPlaca),
    )
    return matchNombre || matchCorreo || matchTel || matchPlaca
  })
})

function etiquetaTipo(tipo) {
  if (tipo === 'ADMINISTRADOR') return 'Administrador'
  if (tipo === 'PERSONAL_AUTORIZADO') return 'Personal autorizado'
  return 'Visitante'
}

function verificarErrorAuth(err) {
  if (err?.status === 401) {
    requiereRelogin.value = true
  }
}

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

function abrirNuevoUsuario() {
  editandoUsuario.value = null
  formNombre.value = ''
  formCorreo.value = ''
  formTelefono.value = ''
  formTipo.value = 'PERSONAL_AUTORIZADO'
  formActivo.value = true
  formPassword.value = ''
  formPlacas.value = ['']
  errorAccion.value = ''
  mensaje.value = ''
  mostrarFormulario.value = true
}

function abrirEditarUsuario(usuario) {
  editandoUsuario.value = usuario
  formNombre.value = usuario.nombre || ''
  formCorreo.value = usuario.correo || ''
  formTelefono.value = usuario.telefono || ''
  formTipo.value = usuario.tipo_usuario || 'VISITANTE'
  formActivo.value = Boolean(usuario.activo)
  formPassword.value = ''
  formPlacas.value = []
  errorAccion.value = ''
  mensaje.value = ''
  mostrarFormulario.value = true
}

function cerrarFormulario() {
  mostrarFormulario.value = false
  editandoUsuario.value = null
}

function agregarCampoPlaca() {
  formPlacas.value.push('')
}

function quitarCampoPlaca(index) {
  formPlacas.value.splice(index, 1)
}

async function guardarUsuario() {
  errorAccion.value = ''
  mensaje.value = ''
  guardando.value = true

  try {
    if (editandoUsuario.value) {
      const payload = {
        nombre: formNombre.value.trim(),
        correo: formCorreo.value.trim() || null,
        telefono: formTelefono.value.trim() || null,
        tipo_usuario: formTipo.value,
        activo: formActivo.value,
      }
      if (formPassword.value.trim()) {
        payload.password = formPassword.value.trim()
      }
      await apiRequest(`/usuarios/${editandoUsuario.value.id}`, {
        method: 'PATCH',
        body: JSON.stringify(payload),
      })
      mensaje.value = `Usuario "${payload.nombre}" actualizado en PostgreSQL.`
    } else {
      const placasLimpias = formPlacas.value
        .map((p) => p.trim())
        .filter(Boolean)
      const payload = {
        nombre: formNombre.value.trim(),
        correo: formCorreo.value.trim() || null,
        telefono: formTelefono.value.trim() || null,
        tipo_usuario: formTipo.value,
        activo: formActivo.value,
        password: formPassword.value.trim() || null,
        placas: placasLimpias,
      }
      const creado = await apiRequest('/usuarios', {
        method: 'POST',
        body: JSON.stringify(payload),
      })
      mensaje.value = `Usuario "${creado.nombre}" registrado con ${creado.placas.length} placa(s).`
    }
    cerrarFormulario()
    await cargarUsuarios()
  } catch (err) {
    verificarErrorAuth(err)
    errorAccion.value = err.message || 'No se pudo guardar el usuario.'
  } finally {
    guardando.value = false
  }
}

async function toggleEstadoUsuario(usuario) {
  errorAccion.value = ''
  mensaje.value = ''
  try {
    if (usuario.activo) {
      await apiRequest(`/usuarios/${usuario.id}/desactivar`, { method: 'POST' })
      mensaje.value = `Usuario "${usuario.nombre}" desactivado (sus placas ya no otorgan acceso especial).`
    } else {
      await apiRequest(`/usuarios/${usuario.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ activo: true }),
      })
      mensaje.value = `Usuario "${usuario.nombre}" reactivado.`
    }
    await cargarUsuarios()
  } catch (err) {
    verificarErrorAuth(err)
    errorAccion.value = err.message
  }
}

function abrirAgregarPlaca(usuarioId) {
  usuarioPlacaActiva.value = usuarioPlacaActiva.value === usuarioId ? null : usuarioId
  nuevaPlacaTexto.value = ''
  errorAccion.value = ''
}

async function guardarNuevaPlaca(usuario) {
  errorAccion.value = ''
  mensaje.value = ''
  if (!nuevaPlacaTexto.value.trim()) {
    errorAccion.value = 'Ingresa una placa válida.'
    return
  }
  try {
    const res = await apiRequest(`/usuarios/${usuario.id}/placas`, {
      method: 'POST',
      body: JSON.stringify({ placa: nuevaPlacaTexto.value.trim() }),
    })
    mensaje.value = `Placa ${res.placa} agregada a "${usuario.nombre}".`
    nuevaPlacaTexto.value = ''
    usuarioPlacaActiva.value = null
    await cargarUsuarios()
  } catch (err) {
    verificarErrorAuth(err)
    errorAccion.value = err.message
  }
}

function iniciarEdicionPlaca(usuarioId, placaObj) {
  editandoPlaca.value = {
    userId: usuarioId,
    plateId: placaObj.id,
    texto: placaObj.placa,
  }
  errorAccion.value = ''
}

async function guardarEdicionPlaca() {
  if (!editandoPlaca.value) return
  errorAccion.value = ''
  mensaje.value = ''
  try {
    const res = await apiRequest(
      `/usuarios/${editandoPlaca.value.userId}/placas/${editandoPlaca.value.plateId}`,
      {
        method: 'PATCH',
        body: JSON.stringify({ placa: editandoPlaca.value.texto.trim() }),
      },
    )
    mensaje.value = `Placa actualizada a ${res.placa}.`
    editandoPlaca.value = null
    await cargarUsuarios()
  } catch (err) {
    verificarErrorAuth(err)
    errorAccion.value = err.message
  }
}

async function togglePlacaActiva(usuarioId, placaObj) {
  errorAccion.value = ''
  mensaje.value = ''
  try {
    if (placaObj.activo) {
      await apiRequest(`/usuarios/${usuarioId}/placas/${placaObj.id}`, {
        method: 'DELETE',
      })
      mensaje.value = `Placa ${placaObj.placa} desactivada.`
    } else {
      await apiRequest(`/usuarios/${usuarioId}/placas/${placaObj.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ activo: true }),
      })
      mensaje.value = `Placa ${placaObj.placa} reactivada.`
    }
    await cargarUsuarios()
  } catch (err) {
    verificarErrorAuth(err)
    errorAccion.value = err.message
  }
}

function volverALogin() {
  localStorage.removeItem('parkiot_session')
  router.replace('/')
}

onMounted(cargarUsuarios)
</script>

<template>
  <ContenidoPanel
    titulo="Usuarios y Placas Vehiculares"
    descripcion="Administra cuentas, tipos de usuario, acceso especial y placas asociadas en PostgreSQL."
  >
    <!-- Aviso de renovación de token si la sesión era previa a tokens Bearer -->
    <div
      v-if="requiereRelogin"
      class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900"
    >
      <span>Tu sesión administrativa requiere renovarse para autorizar cambios en el servidor.</span>
      <button
        type="button"
        class="rounded-lg bg-[#481C2B] px-3 py-1.5 text-xs font-semibold text-white"
        @click="volverALogin"
      >
        Iniciar sesión de nuevo
      </button>
    </div>

    <!-- Barra superior: buscador + botón AGREGAR USUARIO -->
    <div class="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div class="flex flex-1 items-center gap-2 rounded-xl border border-[#E8DFD9] bg-[#FAF8F6] px-3 py-2.5">
        <Search :size="17" class="text-stone-400" />
        <input
          v-model="busqueda"
          type="text"
          placeholder="Buscar por nombre, correo o placa (ej. María Pérez o 1234ABC)…"
          class="w-full bg-transparent text-sm text-[#29282B] outline-none"
        />
      </div>

      <button
        v-if="esAdministrador"
        type="button"
        class="inline-flex items-center justify-center gap-2 rounded-xl bg-[#481C2B] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#603044]"
        @click="abrirNuevoUsuario"
      >
        <UserPlus :size="17" /> AGREGAR USUARIO
      </button>
    </div>

    <p v-if="mensaje" class="mb-4 rounded-xl bg-emerald-50 p-3 text-sm font-medium text-emerald-800">{{ mensaje }}</p>
    <p v-if="errorAccion" class="mb-4 rounded-xl bg-red-50 p-3 text-sm font-medium text-red-700">{{ errorAccion }}</p>

    <!-- Formulario de registro / edición -->
    <section
      v-if="mostrarFormulario && esAdministrador"
      class="mb-6 rounded-2xl border border-[#E8DFD9] bg-[#FAF8F6] p-5"
    >
      <h2 class="text-base font-bold text-[#29282B]">
        {{ editandoUsuario ? `Editar usuario: ${editandoUsuario.nombre}` : 'Registrar nuevo usuario' }}
      </h2>

      <form class="mt-4 space-y-4" @submit.prevent="guardarUsuario">
        <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <label class="text-xs font-medium text-[#5E5558]">
            Nombre completo *
            <input
              v-model="formNombre"
              type="text"
              required
              minlength="2"
              maxlength="100"
              placeholder="Ej. María Pérez"
              class="mt-1 w-full rounded-xl border border-[#E8DFD9] bg-white px-3 py-2 text-sm text-[#29282B]"
            />
          </label>

          <label class="text-xs font-medium text-[#5E5558]">
            Correo electrónico (opcional)
            <input
              v-model="formCorreo"
              type="email"
              placeholder="correo@ejemplo.com"
              class="mt-1 w-full rounded-xl border border-[#E8DFD9] bg-white px-3 py-2 text-sm text-[#29282B]"
            />
          </label>

          <label class="text-xs font-medium text-[#5E5558]">
            Teléfono (opcional)
            <input
              v-model="formTelefono"
              type="text"
              maxlength="30"
              placeholder="Ej. 70012345"
              class="mt-1 w-full rounded-xl border border-[#E8DFD9] bg-white px-3 py-2 text-sm text-[#29282B]"
            />
          </label>

          <label class="text-xs font-medium text-[#5E5558]">
            Tipo de usuario *
            <select
              v-model="formTipo"
              class="mt-1 w-full rounded-xl border border-[#E8DFD9] bg-white px-3 py-2 text-sm text-[#29282B]"
            >
              <option value="PERSONAL_AUTORIZADO">PERSONAL AUTORIZADO (Acceso especial)</option>
              <option value="ADMINISTRADOR">ADMINISTRADOR (Acceso especial)</option>
              <option value="VISITANTE">VISITANTE (Sujeto a cobro)</option>
            </select>
          </label>

          <label class="text-xs font-medium text-[#5E5558]">
            Estado *
            <select
              v-model="formActivo"
              class="mt-1 w-full rounded-xl border border-[#E8DFD9] bg-white px-3 py-2 text-sm text-[#29282B]"
            >
              <option :value="true">ACTIVO</option>
              <option :value="false">INACTIVO</option>
            </select>
          </label>

          <label class="text-xs font-medium text-[#5E5558]">
            {{ editandoUsuario ? 'Nueva contraseña (opcional)' : 'Contraseña web (opcional, mín. 8)' }}
            <input
              v-model="formPassword"
              type="password"
              minlength="8"
              maxlength="128"
              placeholder="Solo si iniciará sesión web"
              class="mt-1 w-full rounded-xl border border-[#E8DFD9] bg-white px-3 py-2 text-sm text-[#29282B]"
            />
          </label>
        </div>

        <!-- Placas iniciales al crear usuario -->
        <div v-if="!editandoUsuario" class="rounded-xl border border-[#E8DFD9] bg-white p-4">
          <div class="flex items-center justify-between">
            <p class="text-xs font-bold text-[#29282B]">PLACAS ASOCIADAS</p>
            <button
              type="button"
              class="inline-flex items-center gap-1 rounded-lg border border-[#E8DFD9] px-2.5 py-1 text-xs font-semibold text-[#481C2B] hover:bg-[#F6F3F0]"
              @click="agregarCampoPlaca"
            >
              <Plus :size="14" /> Añadir otra placa
            </button>
          </div>

          <div class="mt-2 grid gap-2 sm:grid-cols-3">
            <div v-for="(_, idx) in formPlacas" :key="idx" class="flex items-center gap-1.5">
              <input
                v-model="formPlacas[idx]"
                type="text"
                placeholder="Ej. 1234ABC"
                class="w-full rounded-lg border border-[#E8DFD9] bg-[#FAF8F6] px-3 py-1.5 text-sm uppercase text-[#29282B]"
              />
              <button
                v-if="formPlacas.length > 1"
                type="button"
                class="rounded-lg px-2 py-1 text-xs text-red-600 hover:bg-red-50"
                @click="quitarCampoPlaca(idx)"
              >
                ×
              </button>
            </div>
          </div>
          <p class="mt-2 text-[11px] text-[#817579]">
            {{ formTipo === 'VISITANTE'
              ? 'Las placas de VISITANTE quedarán registradas sin acceso especial (sujetas a tarifa en Bs).'
              : 'Las placas de usuario activo quedarán autorizadas automáticamente para acceso especial sin cobro.' }}
          </p>
        </div>

        <div class="flex flex-wrap justify-end gap-2">
          <button
            type="button"
            class="rounded-xl border border-stone-300 bg-white px-4 py-2 text-xs font-semibold text-[#5E5558] hover:bg-stone-100"
            @click="cerrarFormulario"
          >
            Cancelar
          </button>
          <button
            type="submit"
            :disabled="guardando"
            class="rounded-xl bg-[#64816C] px-4 py-2 text-xs font-semibold text-white hover:bg-[#536d5a]"
          >
            {{ guardando ? 'Guardando…' : editandoUsuario ? 'Guardar cambios' : 'Registrar usuario' }}
          </button>
        </div>
      </form>
    </section>

    <p v-if="cargando" class="py-6 text-center text-sm text-stone-500">
      Cargando usuarios…
    </p>

    <p v-else-if="error" class="rounded-xl bg-red-50 p-4 text-sm text-red-700">
      {{ error }}
    </p>

    <!-- Tabla de usuarios -->
    <div v-else class="overflow-x-auto">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-stone-200 text-xs uppercase text-stone-500">
          <tr>
            <th class="p-3">Usuario</th>
            <th class="p-3">Tipo / Acceso</th>
            <th class="p-3">Estado</th>
            <th class="p-3">Placas asociadas</th>
            <th v-if="esAdministrador" class="p-3 text-right">Acciones</th>
          </tr>
        </thead>

        <tbody>
          <tr
            v-for="usuario in usuariosFiltrados"
            :key="usuario.id"
            class="border-b border-stone-100 align-top"
          >
            <td class="p-3">
              <p class="font-semibold text-[#29282B]">{{ usuario.nombre }}</p>
              <p class="text-xs text-stone-500">{{ usuario.correo || 'Sin correo' }}</p>
              <p v-if="usuario.telefono" class="text-xs text-stone-400">Tel: {{ usuario.telefono }}</p>
            </td>

            <td class="p-3">
              <p class="text-xs font-semibold text-[#29282B]">{{ etiquetaTipo(usuario.tipo_usuario) }}</p>
              <span
                class="mt-1 inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold"
                :class="usuario.acceso_especial ? 'bg-[#EDF4EE] text-[#64816C]' : 'bg-stone-100 text-stone-600'"
              >
                <ShieldCheck v-if="usuario.acceso_especial" :size="12" />
                {{ usuario.acceso_especial ? 'ACCESO ESPECIAL' : 'Visitante / Tarifa' }}
              </span>
            </td>

            <td class="p-3">
              <span
                class="rounded-full px-3 py-1 text-xs font-semibold"
                :class="usuario.activo ? 'bg-emerald-50 text-emerald-700' : 'bg-stone-200 text-stone-600'"
              >
                {{ usuario.activo ? 'ACTIVO' : 'INACTIVO' }}
              </span>
            </td>

            <td class="p-3">
              <div v-if="(usuario.placas || []).length === 0" class="text-xs text-stone-400">
                Sin placas
              </div>
              <div v-else class="flex flex-col gap-1.5">
                <div
                  v-for="p in usuario.placas"
                  :key="p.id"
                  class="flex flex-wrap items-center gap-1.5"
                >
                  <template v-if="editandoPlaca && editandoPlaca.plateId === p.id">
                    <input
                      v-model="editandoPlaca.texto"
                      type="text"
                      class="w-28 rounded-lg border border-[#E8DFD9] px-2 py-0.5 text-xs uppercase"
                    />
                    <button
                      type="button"
                      class="rounded bg-[#64816C] px-2 py-0.5 text-[11px] font-semibold text-white"
                      @click="guardarEdicionPlaca"
                    >
                      OK
                    </button>
                    <button
                      type="button"
                      class="rounded bg-stone-200 px-2 py-0.5 text-[11px]"
                      @click="editandoPlaca = null"
                    >
                      ×
                    </button>
                  </template>
                  <template v-else>
                    <span
                      class="inline-flex items-center gap-1 rounded-lg border px-2 py-0.5 text-xs font-bold"
                      :class="p.activo ? 'border-[#E8DFD9] bg-[#FAF8F6] text-[#29282B]' : 'border-stone-200 bg-stone-100 text-stone-400 line-through'"
                    >
                      <CarFront :size="12" /> {{ p.placa }}
                    </span>
                    <button
                      v-if="esAdministrador && usuario.puede_editar"
                      type="button"
                      class="text-[11px] font-medium text-[#5E5558] hover:text-[#481C2B]"
                      @click="iniciarEdicionPlaca(usuario.id, p)"
                    >
                      Modificar
                    </button>
                    <button
                      v-if="esAdministrador && usuario.puede_editar"
                      type="button"
                      class="text-[11px] font-medium"
                      :class="p.activo ? 'text-red-600 hover:underline' : 'text-[#64816C] hover:underline'"
                      @click="togglePlacaActiva(usuario.id, p)"
                    >
                      {{ p.activo ? 'Desactivar' : 'Reactivar' }}
                    </button>
                  </template>
                </div>
              </div>

              <!-- Agregar nueva placa inline -->
              <div v-if="usuarioPlacaActiva === usuario.id && esAdministrador" class="mt-2 flex gap-1.5">
                <input
                  v-model="nuevaPlacaTexto"
                  type="text"
                  placeholder="Ej. 5678XYZ"
                  class="w-28 rounded-lg border border-[#E8DFD9] bg-white px-2 py-1 text-xs uppercase"
                  @keyup.enter="guardarNuevaPlaca(usuario)"
                />
                <button
                  type="button"
                  class="rounded-lg bg-[#481C2B] px-2.5 py-1 text-xs font-semibold text-white"
                  @click="guardarNuevaPlaca(usuario)"
                >
                  Guardar
                </button>
              </div>
            </td>

            <td v-if="esAdministrador" class="p-3 text-right">
              <div v-if="usuario.puede_editar" class="inline-flex flex-wrap justify-end gap-1.5">
                <button
                  type="button"
                  class="inline-flex items-center gap-1 rounded-lg border border-[#E8DFD9] bg-white px-2.5 py-1 text-xs font-semibold text-[#29282B] hover:bg-[#FAF8F6]"
                  @click="abrirAgregarPlaca(usuario.id)"
                >
                  <Plus :size="13" /> AGREGAR PLACA
                </button>
                <button
                  type="button"
                  class="inline-flex items-center gap-1 rounded-lg border border-[#E8DFD9] bg-white px-2.5 py-1 text-xs font-semibold text-[#481C2B] hover:bg-[#F8EDEF]"
                  @click="abrirEditarUsuario(usuario)"
                >
                  <Pencil :size="13" /> EDITAR
                </button>
                <button
                  type="button"
                  class="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold"
                  :class="usuario.activo ? 'bg-red-50 text-red-700 hover:bg-red-100' : 'bg-[#EDF4EE] text-[#64816C] hover:bg-emerald-100'"
                  @click="toggleEstadoUsuario(usuario)"
                >
                  <UserX v-if="usuario.activo" :size="13" />
                  <UserCheck v-else :size="13" />
                  {{ usuario.activo ? 'DESACTIVAR' : 'REACTIVAR' }}
                </button>
              </div>
              <span v-else class="text-xs text-stone-400">Cuenta base del sistema</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <p v-if="!cargando && !error" class="mt-4 text-xs text-stone-400">
      Mostrando {{ usuariosFiltrados.length }} de {{ usuarios.length }} cuenta(s) registradas.
    </p>
  </ContenidoPanel>
</template>
