// Cliente HTTP único para hablar con la API. Toda la app pasa por aquí.
// La URL base se puede cambiar con VITE_API_URL en frontend/.env (opcional).
const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

/**
 * Hace una petición a la API y devuelve el JSON.
 * Si algo sale mal lanza un Error con un mensaje en español, fácil de mostrar al usuario.
 */
async function pedir(ruta, opciones = {}) {
  let respuesta
  try {
    respuesta = await fetch(`${BASE}${ruta}`, {
      headers: { 'Content-Type': 'application/json' },
      ...opciones,
    })
  } catch {
    throw new Error('No hay conexión con el servidor. Revisa que el backend esté encendido.')
  }

  if (respuesta.status === 204) return null

  const datos = await respuesta.json().catch(() => null)
  if (!respuesta.ok) {
    // FastAPI devuelve {detail: "texto"} o {detail: [{msg: ...}]} (validación)
    const detalle = datos?.detail
    const mensaje = Array.isArray(detalle)
      ? detalle.map((d) => d.msg).join('. ')
      : detalle || `Error ${respuesta.status}`
    throw new Error(mensaje)
  }
  return datos
}

export const api = {
  salud: () => pedir('/api/salud'),
  vehiculos: () => pedir('/api/vehiculos?incluir_inactivos=true&limit=500'),
  pedidos: () => pedir('/api/pedidos?limit=1000'),
  zonasRiesgo: () => pedir('/api/zonas-riesgo'),
  planes: () => pedir('/api/planes?limit=20'),
  plan: (id) => pedir(`/api/planes/${id}`),
  optimizar: (cuerpo) => pedir('/api/optimizacion', { method: 'POST', body: JSON.stringify(cuerpo) }),
  crear: (recurso, cuerpo) => pedir(`/api/${recurso}`, { method: 'POST', body: JSON.stringify(cuerpo) }),
  editar: (recurso, id, cuerpo) => pedir(`/api/${recurso}/${id}`, { method: 'PUT', body: JSON.stringify(cuerpo) }),
  borrar: (recurso, id) => pedir(`/api/${recurso}/${id}`, { method: 'DELETE' }),
  cambiarEstadoPedido: (id, estado) =>
    pedir(`/api/pedidos/${id}/estado`, { method: 'PATCH', body: JSON.stringify({ estado }) }),
}