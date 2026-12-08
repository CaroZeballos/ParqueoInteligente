const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/$/, '')

function getAuthHeader() {
  try {
    const raw = localStorage.getItem('parkiot_session')
    if (!raw) return {}
    const parsed = JSON.parse(raw)
    if (parsed?.token) {
      return { Authorization: `Bearer ${parsed.token}` }
    }
  } catch {
    // Sesión inválida ignorada
  }
  return {}
}

export async function apiRequest(endpoint, options = {}) {
  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeader(),
      ...options.headers,
    },
  })

  if (!response.ok) {
    let message = `Error en la solicitud: ${response.status}`
    try {
      const body = await response.json()
      message = body?.error?.message || message
    } catch {
      // La respuesta no contiene JSON utilizable.
    }
    const err = new Error(message)
    err.status = response.status
    throw err
  }

  if (response.status === 204) {
    return null
  }

  return response.json()
}
