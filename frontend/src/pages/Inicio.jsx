import { api } from '../api/cliente'
import Estado from '../components/Estado'
import { useApi } from '../hooks/useApi'

// Carga todo junto: si el backend está apagado, falla una sola vez con un mensaje claro.
async function cargarResumen() {
  const [salud, vehiculos, pedidos, planes] = await Promise.all([
    api.salud(), api.vehiculos(), api.pedidos(), api.planes(),
  ])
  return { salud, vehiculos, pedidos, planes }
}

export default function Inicio() {
  const { datos, cargando, error, recargar } = useApi(cargarResumen)

  return (
    <>
      <h1>Bienvenido 👋</h1>
      <p>Aquí empieza la chamba del día: revisa tu flota, tus pedidos y genera las rutas.</p>
      <Estado cargando={cargando} error={error} onReintentar={recargar} />

      {datos && (
        <>
          <p className="aviso ok" role="status">✅ Conectado con el servidor ({datos.salud.servicio})</p>
          <div className="rejilla">
            <section className="tarjeta" aria-label="Vehículos">
              <h2>🚚 Vehículos</h2>
              <div className="numero">{datos.vehiculos.filter((v) => v.activo).length}</div>
              <p>activos de {datos.vehiculos.length} registrados</p>
            </section>
            <section className="tarjeta" aria-label="Pedidos">
              <h2>📦 Pedidos</h2>
              <div className="numero">
                {datos.pedidos.filter((p) => p.estado === 'pendiente' || p.estado === 'asignado').length}
              </div>
              <p>por entregar de {datos.pedidos.length} en total</p>
            </section>
            <section className="tarjeta" aria-label="Planes de ruta">
              <h2>🗺️ Planes</h2>
              <div className="numero">{datos.planes.length}</div>
              <p>{datos.planes.length ? 'rutas calculadas' : 'todavía no calculas rutas'}</p>
            </section>
          </div>
        </>
      )}
    </>
  )
}