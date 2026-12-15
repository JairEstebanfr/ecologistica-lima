import { useState } from 'react'
import { api } from '../api/cliente'
import Estado from '../components/Estado'
import MapaRutas from '../components/MapaRutas'
import { useApi } from '../hooks/useApi'

const hoy = () => new Date().toLocaleDateString('en-CA')   // AAAA-MM-DD en hora local

// Al entrar: trae las zonas del mapa y el último plan calculado (si existe)
async function cargarInicial() {
  const [zonas, planes] = await Promise.all([api.zonasRiesgo(), api.planes()])
  const plan = planes.length ? await api.plan(planes[0].id) : null
  return { zonas, plan }
}

export default function Mapa() {
  const { datos, cargando, error: errorCarga, recargar } = useApi(cargarInicial)
  const [nuevo, setNuevo] = useState(null)       // plan recién calculado
  const [fecha, setFecha] = useState(hoy)
  const [calculando, setCalculando] = useState(false)
  const [error, setError] = useState(null)
  const [rutaSel, setRutaSel] = useState('todas')

  const plan = nuevo ?? datos?.plan ?? null
  const res = plan?.resultado

  async function calcular() {
    setError(null)
    setCalculando(true)
    try {
      // RNF-01: el backend limita el cálculo a 40 s; por defecto usa 30 s
      setNuevo(await api.optimizar({ fecha, hora_salida: '06:00', tiempo_max_s: 30 }))
      setRutaSel('todas')
    } catch (e) {
      setError(e.message)
    } finally {
      setCalculando(false)
    }
  }

  const rutasVisibles = res ? res.rutas.filter((r) => rutaSel === 'todas' || String(r.ruta) === rutaSel) : []

  return (
    <>
      <h1>🗺️ Rutas en mapa</h1>
      <p>Calcula las rutas del día y míralas en el mapa. El color de cada tramo indica cómo está el tráfico.</p>

      <div className="controles">
        <div className="campo">
          <label htmlFor="fecha">Fecha del reparto</label>
          <input id="fecha" type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
        </div>
        <button className="boton" onClick={calcular} disabled={calculando || !fecha}>
          {calculando ? '⏳ Calculando…' : '🚀 Calcular rutas'}
        </button>
      </div>

      {calculando && (
        <p className="aviso info" role="status">
          ⏳ Buscando las mejores rutas. Esto toma hasta 30 segundos, no cierres la página.
        </p>
      )}
      {error && <p className="aviso error" role="alert">⚠️ {error}</p>}
      <Estado cargando={cargando} error={errorCarga} onReintentar={recargar} />

      {datos && !plan && !calculando && (
        <p className="aviso info">Todavía no hay rutas calculadas. Pulsa «Calcular rutas» para generarlas.</p>
      )}

      {datos && res && (
        <>
          <p role="status">
            Plan del <strong>{res.fecha}</strong> · calculado en {res.optimizacion.tiempo_calculo_s} s
          </p>

          <div className="rejilla">
            <section className="tarjeta" aria-label="Entregas">
              <h2>📦 Entregas</h2><div className="numero">{res.resumen.entregas}</div>
              <p>con {res.resumen.vehiculos_usados} vehículos</p>
            </section>
            <section className="tarjeta" aria-label="Distancia">
              <h2>🛣️ Distancia</h2><div className="numero">{res.resumen.distancia_total_km} km</div>
              <p>entre todas las rutas</p>
            </section>
            <section className="tarjeta" aria-label="Cumplimiento">
              <h2>⏰ A tiempo</h2><div className="numero">{res.resumen.cumplimiento_ventanas_pct}%</div>
              <p>{res.resumen.entregas_tardias} entrega(s) tarde</p>
            </section>
          </div>

          {!res.resumen.factible && (
            <p className="aviso error" role="alert">
              ⚠️ Este plan no es totalmente factible: exceso de carga {res.resumen.exceso_capacidad_kg} kg y
              de jornada {res.resumen.exceso_jornada_min} min. Registra más vehículos o reduce pedidos.
            </p>
          )}
          {res.vehiculos_excluidos.length > 0 && (
            <div className="aviso info">
              <strong>🚫 Vehículos que hoy no circulan (restricción por placa):</strong>
              <ul>
                {res.vehiculos_excluidos.map((v) => <li key={v.placa}>{v.placa}: {v.motivo}</li>)}
              </ul>
            </div>
          )}

          <div className="barra">
            <div className="campo">
              <label htmlFor="rutaSel">Mostrar en el mapa</label>
              <select id="rutaSel" value={rutaSel} onChange={(e) => setRutaSel(e.target.value)}>
                <option value="todas">Todas las rutas</option>
                {res.rutas.map((r) => (
                  <option key={r.ruta} value={String(r.ruta)}>Ruta {r.ruta} · {r.vehiculo.placa}</option>
                ))}
              </select>
            </div>
          </div>

          <MapaRutas rutas={rutasVisibles} zonas={datos.zonas} />

          <h2>Detalle de rutas</h2>
          <div className="tabla-scroll">
            <table>
              <caption className="sr-only">Resumen de cada ruta calculada</caption>
              <thead>
                <tr>
                  <th scope="col">Ruta</th><th scope="col">Vehículo</th><th scope="col">Horario</th>
                  <th scope="col">Entregas</th><th scope="col">Distancia</th><th scope="col">Carga</th>
                  <th scope="col">CO₂</th><th scope="col">Mapa</th>
                </tr>
              </thead>
              <tbody>
                {res.rutas.map((r) => (
                  <tr key={r.ruta}>
                    <td><strong>{r.ruta}</strong></td>
                    <td>{r.vehiculo.placa}<small>{r.vehiculo.tipo}</small></td>
                    <td>{r.salida_deposito} – {r.regreso_deposito}
                      {r.descansos > 0 && <small>☕ {r.descansos} descanso(s)</small>}</td>
                    <td>{r.num_paradas}</td>
                    <td>{r.distancia_km} km</td>
                    <td>{r.carga_kg} kg<small>{r.ocupacion_pct}% del vehículo</small></td>
                    <td>{r.co2_kg} kg</td>
                    <td>
                      <button className="boton chico secundario" onClick={() => { setRutaSel(String(r.ruta)); window.scrollTo({ top: 0, behavior: 'smooth' }) }}
                        aria-label={`Ver la ruta ${r.ruta} en el mapa`}>👁️ Ver</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  )
}