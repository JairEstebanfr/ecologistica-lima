import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/cliente'
import Estado from '../components/Estado'
import { useApi } from '../hooks/useApi'

const SEMAFORO = {
  verde: '🟢 Tráfico fluido',
  amarillo: '🟡 Tráfico moderado',
  rojo: '🔴 Tráfico fuerte, maneja con paciencia',
}
const CLAVE_CACHE = 'ecologistica.conductor.plan'

// Respaldo local (RNF-06): si se cae el internet, el conductor sigue viendo su última ruta
function guardarCache(plan) {
  try { localStorage.setItem(CLAVE_CACHE, JSON.stringify(plan)) } catch { /* almacenamiento bloqueado: se ignora */ }
}
function leerCache() {
  try { return JSON.parse(localStorage.getItem(CLAVE_CACHE)) } catch { return null }
}

async function cargar() {
  try {
    const planes = await api.planes()
    if (!planes.length) return { plan: null, pedidos: [], sinConexion: false }
    const [plan, pedidos] = await Promise.all([api.plan(planes[0].id), api.pedidos()])
    guardarCache(plan)
    return { plan, pedidos, sinConexion: false }
  } catch (e) {
    const plan = leerCache()
    if (plan) return { plan, pedidos: [], sinConexion: true }
    throw e
  }
}

export default function Conductor() {
  const { datos, cargando, error, recargar } = useApi(cargar)
  const [rutaSel, setRutaSel] = useState(null)   // número de la ruta elegida
  const [estados, setEstados] = useState({})     // cambios hechos en esta pantalla: pedido_id -> estado
  const [guardando, setGuardando] = useState(null)
  const [errorAccion, setErrorAccion] = useState(null)

  const rutas = datos?.plan?.resultado?.rutas ?? []
  const ruta = rutas.find((r) => r.ruta === rutaSel)
  const estadoBD = new Map((datos?.pedidos ?? []).map((p) => [p.id, p.estado]))
  const estadoDe = (id) => estados[id] ?? estadoBD.get(id) ?? 'pendiente'

  async function marcar(parada, estado) {
    setGuardando(parada.pedido_id)
    setErrorAccion(null)
    try {
      await api.cambiarEstadoPedido(parada.pedido_id, estado)
      setEstados((e) => ({ ...e, [parada.pedido_id]: estado }))
    } catch (err) {
      setErrorAccion(err.message)
    } finally {
      setGuardando(null)
    }
  }

  const pendientes = ruta ? ruta.paradas.filter((p) => !['entregado', 'cancelado'].includes(estadoDe(p.pedido_id))) : []
  const hechas = ruta ? ruta.paradas.filter((p) => estadoDe(p.pedido_id) === 'entregado') : []
  const total = pendientes.length + hechas.length
  const siguiente = pendientes[0]

  return (
    <>
      <header className="conductor-cab">
        <strong>🧑‍✈️ Modo conductor</strong>
        <Link to="/">← Panel</Link>
      </header>

      <main className="conductor">
        <Estado cargando={cargando} error={error} onReintentar={recargar} />

        {datos?.sinConexion && (
          <p className="aviso info" role="status">
            📵 Sin conexión. Te mostramos tu última ruta guardada. No podrás marcar entregas hasta que vuelva el internet.
          </p>
        )}
        {errorAccion && <p className="aviso error" role="alert">⚠️ {errorAccion}</p>}

        {datos && !datos.plan && (
          <p className="aviso info">Todavía no hay rutas para hoy. Avisa a la central.</p>
        )}

        {/* Paso 1: elegir el vehículo */}
        {datos?.plan && !ruta && (
          <>
            <h1>¿Qué vehículo manejas hoy?</h1>
            {rutas.map((r) => (
              <button key={r.ruta} className="boton grande" onClick={() => setRutaSel(r.ruta)}>
                🚚 {r.vehiculo.placa}
                <small>{r.num_paradas} entregas · sales a las {r.salida_deposito} · Vamos a la ruta ➜</small>
              </button>
            ))}
          </>
        )}

        {/* Paso 2: la ruta del conductor */}
        {ruta && (
          <>
            <button className="boton chico secundario" onClick={() => setRutaSel(null)}>← Cambiar vehículo</button>
            <h1>🚚 {ruta.vehiculo.placa}</h1>
            <p>Sales del depósito a las {ruta.salida_deposito}.</p>

            <p><strong>Llevas {hechas.length} de {total} entregas</strong></p>
            <progress value={hechas.length} max={total || 1} aria-label="Avance de entregas" />

            {pendientes.length === 0 && (
              <p className="aviso ok" role="status">🎉 ¡Terminaste todas tus entregas! Regresa al depósito.</p>
            )}

            {siguiente && (
              <>
                <p className={`semaforo ${siguiente.congestion}`} role="status">{SEMAFORO[siguiente.congestion]}</p>
                {siguiente.zona_riesgo && (
                  <p className="semaforo rojo" role="alert">⚠️ Zona de riesgo en el camino. Maneja con cuidado.</p>
                )}
              </>
            )}

            {pendientes.map((p, i) => (
              <section key={p.pedido_id} className={`entrega ${i === 0 ? 'siguiente' : ''}`}
                aria-label={`Entrega ${p.orden}`}>
                <h2>{i === 0 ? '👉 Siguiente entrega' : `Entrega ${p.orden}`}</h2>
                {p.prioridad === 'express' && <p><span className="insignia rojo">⚡ Express</span></p>}
                <p><strong>{p.cliente_id}</strong></p>
                <p>{p.direccion}</p>
                {p.referencia && <p>📍 {p.referencia}</p>}
                <p>🕒 Entregar entre {p.ventana}</p>
                <p>Llegas aprox. a las <strong>{p.llegada}</strong> · {p.peso_kg} kg</p>
                <button className="boton grande" disabled={guardando === p.pedido_id || datos.sinConexion}
                  onClick={() => marcar(p, 'entregado')}>
                  {guardando === p.pedido_id ? 'Guardando…' : '✅ Entregado'}
                </button>
                <a className="boton grande secundario" target="_blank" rel="noopener noreferrer"
                  href={`https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lon}`}>
                  🧭 Cómo llegar
                </a>
              </section>
            ))}

            {hechas.length > 0 && (
              <details className="nota">
                <summary>Entregas hechas ({hechas.length})</summary>
                {hechas.map((p) => (
                  <p key={p.pedido_id}>
                    ✅ {p.cliente_id} · {p.direccion}{' '}
                    <button className="boton chico secundario" disabled={guardando === p.pedido_id || datos.sinConexion}
                      onClick={() => marcar(p, 'pendiente')}>↩️ Deshacer</button>
                  </p>
                ))}
              </details>
            )}
          </>
        )}
      </main>
    </>
  )
}