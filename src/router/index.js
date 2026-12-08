
import { createRouter, createWebHistory } from 'vue-router'

import Login from '../views/Login.vue'
import Dashboard from '../views/Dashboard.vue'
import UsuarioDashboard from '../views/UsuarioDashboard.vue'
import Espacios from '../views/Espacios.vue'
import Usuarios from '../views/Usuarios.vue'
import AccesosQR from '../views/AccesosQR.vue'
import Sensores from '../views/Sensores.vue'
import Historial from '../views/Historial.vue'
import MiPerfil from '../views/MiPerfil.vue'
import PagosAcceso from '../views/PagosAcceso.vue'

import AdminLayout from '../layouts/AdminLayout.vue'
import UsuarioLayout from '../layouts/UsuarioLayout.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      component: Login,
    },
    {
      path: '/admin',
      component: AdminLayout,
      meta: { rolRequerido: 'administrador' },
      children: [
        { path: '', redirect: '/admin/dashboard' },
        { path: 'dashboard', component: Dashboard },
        { path: 'espacios', component: Espacios },
        { path: 'usuarios', component: Usuarios },
        { path: 'accesos-qr', component: AccesosQR },
        { path: 'pagos', component: PagosAcceso },
        { path: 'sensores', component: Sensores },
        { path: 'historial', component: Historial },
        { path: 'perfil', component: MiPerfil },
      ],
    },
    {
      path: '/app',
      component: UsuarioLayout,
      meta: { rolRequerido: 'usuario' },
      children: [
        { path: '', redirect: '/app/dashboard' },
        { path: 'dashboard', component: UsuarioDashboard },
        { path: 'espacios', component: Espacios },
        { path: 'historial', component: Historial },
        { path: 'perfil', component: MiPerfil },
      ],
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

router.beforeEach((to) => {
  let session = null

  try {
    session = JSON.parse(
      localStorage.getItem('parkiot_session') || 'null',
    )
  } catch {
    localStorage.removeItem('parkiot_session')
  }

  const rolRequerido = to.matched
    .map((route) => route.meta.rolRequerido)
    .find(Boolean)

  if (rolRequerido && !session) {
    return '/'
  }

  if (rolRequerido && session?.rol !== rolRequerido) {
    if (session?.rol === 'administrador') {
      return '/admin/dashboard'
    }

    if (session?.rol === 'usuario') {
      return '/app/dashboard'
    }

    localStorage.removeItem('parkiot_session')
    return '/'
  }

  if (to.path === '/' && session) {
    if (session.rol === 'administrador') {
      return '/admin/dashboard'
    }

    if (session.rol === 'usuario') {
      return '/app/dashboard'
    }

    localStorage.removeItem('parkiot_session')
  }
})

export default router
