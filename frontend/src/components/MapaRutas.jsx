import { useEffect, useMemo } from 'react'
import { Circle, CircleMarker, MapContainer, Polyline, Popup, Rectangle, TileLayer, Tooltip, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'

// Semáforo de congestión (RF-04). Además del color se cambia el grosor/trazo,
// para que también se entienda sin distinguir colores (WCAG).
const COLOR = { verde: '#1b8a3a', amarillo: '#e0a800', rojo: '#c62828' }
const TRAZO = {
  verde: { weight: 4 },
  amarillo: { weight: 5, dashArray: '10 6' },
  rojo: { weight: 7 },
}
const TEXTO = { verde: 'Fluido', amarillo: 'Tráfico moderado', rojo: 'Congestión fuerte' }
const COLOR_A_TIEMPO = '#1a56db'
const COLOR_TARDE = '#7b1fa2'

// Convierte una ruta en tramos (de un punto al siguiente) con su tiempo y congestión
function tramosDe(ruta) {
  const salida = ruta.paradas.map((p, i) => ({
    de: ruta.trazado[i], a: ruta.trazado[i + 1], km: p.tramo_km, min: p.tramo_min, nivel: p.congestion,
    destino: `Entrega ${p.orden}`, riesgo: p.zona_riesgo,
  }))
  const n = ruta.paradas.length
  salida.push({
    de: ruta.trazado[n], a: ruta.trazado[n + 1], km: ruta.retorno.tramo_km, min: ruta.retorno.tramo_min,
    nivel: ruta.retorno.congestion, destino: 'Regreso al depósito', riesgo: false,
  })
  return salida
}

// Acerca el mapa para que se vean todas las rutas mostradas
function AjustarVista({ puntos }) {
  const mapa = useMap()
  useEffect(() => {
    if (puntos.length) mapa.fitBounds(puntos, { padding: [30, 30] })
  }, [mapa, puntos])
  return null
}

export default function MapaRutas({ rutas, zonas }) {
  const deposito = zonas.deposito
  const puntos = useMemo(() => {
    const todos = rutas.flatMap((r) => r.trazado)
    return todos.length ? todos : [[deposito.lat, deposito.lon]]
  }, [rutas, deposito])

  const c = zonas.centro_historico

  return (
    <>
      <div className="mapa">
        <MapContainer center={[deposito.lat, deposito.lon]} zoom={12} scrollWheelZoom
          style={{ height: '100%', width: '100%', borderRadius: 10 }}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <AjustarVista puntos={puntos} />

          {/* Zonas con alta incidencia de robos (RES-10) */}
          {zonas.zonas.map((z) => (
            <Circle key={z.nombre} center={[z.lat, z.lon]} radius={z.radio_m}
              pathOptions={{ color: '#c62828', dashArray: '6 6', fillColor: '#c62828', fillOpacity: 0.12, weight: 2 }}>
              <Tooltip sticky>⚠️ Zona de riesgo: {z.nombre}</Tooltip>
            </Circle>
          ))}

          {/* Centro Histórico (restricción vehicular, RF-01) */}
          <Rectangle bounds={[[c.lat_min, c.lon_min], [c.lat_max, c.lon_max]]}
            pathOptions={{ color: '#6a1b9a', dashArray: '4 6', fillOpacity: 0.08, weight: 2 }}>
            <Tooltip sticky>🚫 Centro Histórico de Lima (restringido)</Tooltip>
          </Rectangle>

          {/* Tramos coloreados por congestión */}
          {rutas.flatMap((r) =>
            tramosDe(r).map((t, i) => (
              <Polyline key={`${r.ruta}-${i}`} positions={[t.de, t.a]}
                pathOptions={{ color: COLOR[t.nivel], opacity: 0.85, ...TRAZO[t.nivel] }}>
                <Tooltip sticky>
                  Ruta {r.ruta} · {t.destino}<br />
                  {t.km} km · {Math.round(t.min)} min · {TEXTO[t.nivel]}
                  {t.riesgo && <><br />⚠️ Pasa por zona de riesgo</>}
                </Tooltip>
              </Polyline>
            )),
          )}

          {/* Puntos de entrega: azul = a tiempo, morado = llega tarde */}
          {rutas.flatMap((r) =>
            r.paradas.map((p) => (
              <CircleMarker key={`${r.ruta}-p${p.orden}`} center={[p.lat, p.lon]} radius={7}
                pathOptions={{ color: '#fff', weight: 2, fillColor: p.a_tiempo ? COLOR_A_TIEMPO : COLOR_TARDE, fillOpacity: 1 }}>
                <Tooltip>Ruta {r.ruta} · Entrega {p.orden}</Tooltip>
                <Popup>
                  <strong>Ruta {r.ruta} · Entrega {p.orden}</strong><br />
                  Cliente: {p.cliente_id}<br />
                  {p.direccion}<br />
                  {p.referencia && <>📍 {p.referencia}<br /></>}
                  Horario pedido: {p.ventana}<br />
                  Llega: {p.llegada} {p.a_tiempo ? '✅ a tiempo' : `⏰ tarde ${p.tardanza_min} min`}<br />
                  Prioridad: {p.prioridad} · {p.peso_kg} kg
                  {p.zona_riesgo && <><br />⚠️ Tramo por zona de riesgo</>}
                  {p.descanso_antes && <><br />☕ Descanso de 1 h antes de esta entrega</>}
                </Popup>
              </CircleMarker>
            )),
          )}

          {/* Depósito */}
          <CircleMarker center={[deposito.lat, deposito.lon]} radius={12}
            pathOptions={{ color: '#fff', weight: 3, fillColor: '#14213d', fillOpacity: 1 }}>
            <Tooltip permanent direction="top">🏭 {deposito.nombre}</Tooltip>
          </CircleMarker>
        </MapContainer>
      </div>

      <div className="leyenda" aria-label="Leyenda del mapa">
        <span><i className="muestra verde" /> Tráfico fluido</span>
        <span><i className="muestra amarillo" /> Tráfico moderado</span>
        <span><i className="muestra rojo" /> Congestión fuerte</span>
        <span><i className="punto" style={{ background: COLOR_A_TIEMPO }} /> Entrega a tiempo</span>
        <span><i className="punto" style={{ background: COLOR_TARDE }} /> Entrega tardía</span>
        <span>🔴 Zona de riesgo</span>
        <span>🟣 Centro Histórico</span>
      </div>
    </>
  )
}