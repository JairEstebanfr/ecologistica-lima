import { Link } from 'react-router-dom'
import { api } from '../api/cliente'
import Estado from '../components/Estado'
import { useApi } from '../hooks/useApi'

// Formato peruano de números y soles
const num = (x, dec = 1) =>
  Number(x).toLocaleString('es-PE', { minimumFractionDigits: dec, maximumFractionDigits: dec })
const soles = (x) => `S/ ${num(x, 2)}`
// Si no hubo ahorro, lo decimos claro en vez de mostrar un número negativo
const mejora = (valor, texto) => (valor > 0 ? texto : 'Sin ahorro frente a la ruta sin optimizar')

// Toma el último plan calculado
async function cargarUltimoPlan() {
  const planes = await api.planes()
  return planes.length ? api.plan(planes[0].id) : null
}

// Dos barras: ruta sin optimizar (gris) vs. ruta optimizada (verde)
function Comparacion({ titulo, unidad, base, optimizado, dec = 1 }) {
  const maximo = Math.max(base, optimizado, 0.0001)
  const ancho = (v) => `${Math.max(2, (v / maximo) * 100)}%`
  return (
    <div className="fila-barra">
      <h3>{titulo}</h3>
      <div className="barra-linea">
        <span>Sin optimizar</span>
        <div className="barra-fondo" aria-hidden="true"><div className="barra-valor base" style={{ width: ancho(base) }} /></div>
        <span className="val">{num(base, dec)} {unidad}</span>
      </div>
      <div className="barra-linea">
        <span>Optimizada</span>
        <div className="barra-fondo" aria-hidden="true"><div className="barra-valor opt" style={{ width: ancho(optimizado) }} /></div>
        <span className="val">{num(optimizado, dec)} {unidad}</span>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const { datos: plan, cargando, error, recargar } = useApi(cargarUltimoPlan)
  const res = plan?.resultado
  const r = res?.resumen
  const c = res?.comparacion_secuencial

  return (
    <>
      <h1>🌱 Ahorro y cuidado del ambiente</h1>
      <p>Así te ayudan las rutas optimizadas frente a repartir en el orden en que llegaron los pedidos.</p>
      <Estado cargando={cargando} error={error} onReintentar={recargar} />

      {plan === null && !cargando && !error && (
        <div className="aviso info">
          Todavía no hay rutas calculadas. <Link to="/mapa">Ve a «Rutas en mapa» y pulsa «Calcular rutas»</Link>.
        </div>
      )}

      {res && (
        <>
          <p role="status">Plan N° {plan.id} · fecha de reparto {res.fecha}</p>

          <div className="resaltado" role="status">
            {c.ahorro_variable_soles > 0
              ? <>💰 Has ahorrado {soles(c.ahorro_variable_soles)} en combustible y mantenimiento con este plan</>
              : <>Con estos pedidos no hubo ahorro frente a la ruta sin optimizar</>}
            {c.penalidad_evitada_soles > 0 && (
              <small>Además evitas {soles(c.penalidad_evitada_soles)} en penalidades por llegar tarde.</small>
            )}
          </div>

          <div className="rejilla">
            <section className="tarjeta" aria-label="Distancia recorrida">
              <h2>🛣️ Distancia</h2>
              <div className="numero">{num(r.distancia_total_km)} <small>km</small></div>
              <p>{mejora(c.ahorro_km, `Recorres ${num(c.ahorro_km)} km menos (${num(c.ahorro_km_pct)}%)`)}</p>
            </section>
            <section className="tarjeta" aria-label="Emisiones de CO2">
              <h2>🌫️ CO₂ emitido</h2>
              <div className="numero">{num(r.co2_kg)} <small>kg</small></div>
              <p>{mejora(c.ahorro_co2_kg, `Evitas ${num(c.ahorro_co2_kg)} kg de CO₂ (${num(c.ahorro_co2_pct)}%)`)}</p>
            </section>
            <section className="tarjeta" aria-label="Combustible ahorrado">
              <h2>⛽ Combustible ahorrado</h2>
              <div className="numero">{num(Math.max(0, c.ahorro_combustible_l))} <small>litros</small></div>
              <p>{mejora(c.ahorro_combustible_soles, `${soles(c.ahorro_combustible_soles)} menos en combustible`)}</p>
            </section>
            <section className="tarjeta" aria-label="Entregas a tiempo">
              <h2>⏰ Entregas a tiempo</h2>
              <div className="numero">{num(r.cumplimiento_ventanas_pct)}<small>%</small></div>
              <p>Sin optimizar sería {num(c.cumplimiento_base_pct)}%</p>
            </section>
            <section className="tarjeta" aria-label="Ahorro frente a ruta secuencial">
              <h2>📉 Ahorro total</h2>
              <div className="numero">{num(Math.max(0, c.ahorro_variable_pct))}<small>%</small></div>
              <p>en combustible y mantenimiento, frente a la ruta sin optimizar</p>
            </section>
            <section className="tarjeta" aria-label="Equivalente ambiental">
              <h2>🌳 Equivale a</h2>
              <div className="numero">{num(c.arboles_equivalentes)} <small>árboles</small></div>
              <p>Es como plantar {num(c.arboles_equivalentes)} árboles en el Parque Zonal Huáscar</p>
            </section>
          </div>

          <h2>Comparación: sin optimizar vs. optimizada</h2>
          <div className="comparar">
            <Comparacion titulo="🛣️ Distancia" unidad="km" base={c.distancia_base_km} optimizado={r.distancia_total_km} />
            <Comparacion titulo="🌫️ CO₂ emitido" unidad="kg" base={c.co2_base_kg} optimizado={r.co2_kg} />
            <Comparacion titulo="⛽ Combustible" unidad="L" base={c.combustible_base_l} optimizado={r.combustible_l} />
            <Comparacion titulo="💰 Combustible + mantenimiento" unidad="S/" dec={2}
              base={c.costo_variable_base} optimizado={r.costo_combustible + r.costo_mantenimiento} />
          </div>

          <details className="nota">
            <summary>¿Cómo se calculan estos números?</summary>
            <ul>
              <li>«Sin optimizar» es repartir los pedidos en el orden en que se registraron.</li>
              <li>Combustible: diésel a S/ 17.50 por galón. Mantenimiento: S/ 1.20 por km.</li>
              <li>CO₂: 2.68 kg por litro de diésel (factor de referencia IPCC / GHG Protocol, base de la ISO 14083).</li>
              <li>Árboles: se asume que un árbol absorbe unos 22 kg de CO₂ al año (supuesto del proyecto).</li>
              <li>El tráfico es una simulación por franjas horarias (horas punta 7–9 AM y 5–8 PM).</li>
            </ul>
          </details>
        </>
      )}
    </>
  )
}