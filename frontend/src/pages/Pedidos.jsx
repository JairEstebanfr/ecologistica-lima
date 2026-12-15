import { useState } from 'react'
import { api } from '../api/cliente'
import Campo from '../components/Campo'
import Estado from '../components/Estado'
import { useApi } from '../hooks/useApi'

// Centros aproximados de cada distrito (los mismos del seed). Sirven para autocompletar el GPS
// cuando el cliente no tiene dirección formal (RF-02, condición local de SJL).
const DISTRITOS = {
  'San Juan de Lurigancho': [-11.985, -77.003],
  'El Agustino': [-12.0435, -77.0105],
  'Santa Anita': [-12.044, -76.971],
  Ate: [-12.026, -76.92],
}

const ESTADOS = {
  pendiente: { texto: '🕒 Pendiente', clase: 'amarillo' },
  asignado: { texto: '🗺️ Asignado', clase: 'verde' },
  entregado: { texto: '✅ Entregado', clase: 'verde' },
  cancelado: { texto: '❌ Cancelado', clase: 'gris' },
}
const PRIORIDAD = {
  express: { texto: '⚡ Express', clase: 'rojo' },
  estandar: { texto: 'Estándar', clase: 'gris' },
  economico: { texto: '🌱 Económico', clase: 'verde' },
}

const VACIO = {
  cliente_id: '', direccion: '', referencia: '', lat: '', lon: '', peso_kg: '', volumen_m3: '',
  ventana_inicio: '08:00', ventana_fin: '12:00', prioridad: 'estandar', tipo_producto: 'no_perecedero',
}

const hhmm = (t) => t.slice(0, 5)   // "08:00:00" -> "08:00"

function aFormulario(p) {
  return {
    cliente_id: p.cliente_id, direccion: p.direccion, referencia: p.referencia ?? '',
    lat: String(p.lat), lon: String(p.lon), peso_kg: String(p.peso_kg), volumen_m3: String(p.volumen_m3),
    ventana_inicio: hhmm(p.ventana_inicio), ventana_fin: hhmm(p.ventana_fin),
    prioridad: p.prioridad, tipo_producto: p.tipo_producto,
  }
}

function aCuerpo(f) {
  return {
    cliente_id: f.cliente_id, direccion: f.direccion, referencia: f.referencia.trim() === '' ? null : f.referencia,
    lat: Number(f.lat), lon: Number(f.lon), peso_kg: Number(f.peso_kg), volumen_m3: Number(f.volumen_m3),
    ventana_inicio: f.ventana_inicio, ventana_fin: f.ventana_fin,
    prioridad: f.prioridad, tipo_producto: f.tipo_producto,
  }
}

const POR_PAGINA = 25

export default function Pedidos() {
  const { datos: pedidos, cargando, error: errorCarga, recargar } = useApi(() => api.pedidos())
  const [filtro, setFiltro] = useState('todos')
  const [visibles, setVisibles] = useState(POR_PAGINA)
  const [form, setForm] = useState(null)
  const [editandoId, setEditandoId] = useState(null)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState(null)
  const [mensaje, setMensaje] = useState(null)

  const cambiar = (campo) => (e) => setForm((f) => ({ ...f, [campo]: e.target.value }))

  function abrirNuevo() {
    setForm(VACIO); setEditandoId(null); setError(null); setMensaje(null)
  }
  function abrirEdicion(p) {
    setForm(aFormulario(p)); setEditandoId(p.id); setError(null); setMensaje(null)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  function cerrar() {
    setForm(null); setEditandoId(null); setError(null)
  }
  function usarDistrito(e) {
    const centro = DISTRITOS[e.target.value]
    if (centro) setForm((f) => ({ ...f, lat: String(centro[0]), lon: String(centro[1]) }))
  }

  async function guardar(e) {
    e.preventDefault()
    setError(null)
    setGuardando(true)
    try {
      const cuerpo = aCuerpo(form)
      if (editandoId) await api.editar('pedidos', editandoId, cuerpo)
      else await api.crear('pedidos', cuerpo)
      setMensaje(editandoId ? '✅ Pedido actualizado' : '✅ Pedido registrado')
      cerrar()
      recargar()
    } catch (err) {
      setError(err.message)
    } finally {
      setGuardando(false)
    }
  }

  async function cancelarPedido(p) {
    if (!window.confirm(`¿Cancelar el pedido #${p.id} de ${p.cliente_id}?`)) return
    try {
      await api.borrar('pedidos', p.id)
      setMensaje(`✅ Pedido #${p.id} cancelado`)
      recargar()
    } catch (err) {
      setError(err.message)
    }
  }

  async function reactivar(p) {
    try {
      await api.cambiarEstadoPedido(p.id, 'pendiente')
      setMensaje(`✅ Pedido #${p.id} vuelve a estar pendiente`)
      recargar()
    } catch (err) {
      setError(err.message)
    }
  }

  const filtrados = (pedidos ?? []).filter((p) => filtro === 'todos' || p.estado === filtro)

  return (
    <>
      <div className="barra">
        <div>
          <h1>📦 Pedidos</h1>
          <p>Registra los pedidos del día. Si el cliente no tiene dirección formal, usa el punto de referencia.</p>
        </div>
        {!form && <button className="boton" onClick={abrirNuevo}>➕ Nuevo pedido</button>}
      </div>

      {mensaje && <p className="aviso ok" role="status">{mensaje}</p>}
      {error && !form && <p className="aviso error" role="alert">⚠️ {error}</p>}

      {form && (
        <form className="formulario" onSubmit={guardar} aria-label={editandoId ? 'Editar pedido' : 'Nuevo pedido'}>
          <h2>{editandoId ? '✏️ Editar pedido' : '➕ Nuevo pedido'}</h2>
          {error && <p className="aviso error" role="alert">⚠️ {error}</p>}
          <div className="campos">
            <Campo id="cliente" etiqueta="Cliente (ID o nombre)">
              <input id="cliente" required maxLength={30} autoFocus value={form.cliente_id} onChange={cambiar('cliente_id')} />
            </Campo>
            <Campo id="direccion" etiqueta="Dirección de entrega" ayuda="Ejemplo: Mz. C, Lote 5, cuadra 20">
              <input id="direccion" aria-describedby="direccion-ayuda" required minLength={3} maxLength={200}
                value={form.direccion} onChange={cambiar('direccion')} />
            </Campo>
            <Campo id="referencia" etiqueta="Punto de referencia (opcional)" ayuda="Ejemplo: frente a la bodega El Ahorro">
              <input id="referencia" aria-describedby="referencia-ayuda" maxLength={200}
                value={form.referencia} onChange={cambiar('referencia')} />
            </Campo>
            <Campo id="distrito" etiqueta="Autocompletar ubicación por distrito" ayuda="Pone un punto aproximado; luego puedes ajustar el GPS">
              <select id="distrito" aria-describedby="distrito-ayuda" defaultValue="" onChange={usarDistrito}>
                <option value="" disabled>Elige un distrito…</option>
                {Object.keys(DISTRITOS).map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            </Campo>
            <Campo id="lat" etiqueta="Latitud (GPS)" ayuda="Entre -12.50 y -11.70">
              <input id="lat" aria-describedby="lat-ayuda" type="number" step="any" min="-12.5" max="-11.7" required
                value={form.lat} onChange={cambiar('lat')} />
            </Campo>
            <Campo id="lon" etiqueta="Longitud (GPS)" ayuda="Entre -77.20 y -76.70">
              <input id="lon" aria-describedby="lon-ayuda" type="number" step="any" min="-77.2" max="-76.7" required
                value={form.lon} onChange={cambiar('lon')} />
            </Campo>
            <Campo id="peso" etiqueta="Peso (kg)">
              <input id="peso" type="number" step="any" min="0.1" max="5000" required value={form.peso_kg} onChange={cambiar('peso_kg')} />
            </Campo>
            <Campo id="volumen" etiqueta="Volumen (m³)">
              <input id="volumen" type="number" step="any" min="0.01" max="50" required value={form.volumen_m3} onChange={cambiar('volumen_m3')} />
            </Campo>
            <Campo id="vi" etiqueta="Entregar desde las">
              <input id="vi" type="time" required value={form.ventana_inicio} onChange={cambiar('ventana_inicio')} />
            </Campo>
            <Campo id="vf" etiqueta="Entregar hasta las">
              <input id="vf" type="time" required value={form.ventana_fin} onChange={cambiar('ventana_fin')} />
            </Campo>
            <Campo id="prioridad" etiqueta="Prioridad">
              <select id="prioridad" value={form.prioridad} onChange={cambiar('prioridad')}>
                <option value="express">⚡ Express</option>
                <option value="estandar">Estándar</option>
                <option value="economico">🌱 Económico</option>
              </select>
            </Campo>
            <Campo id="producto" etiqueta="Tipo de producto">
              <select id="producto" value={form.tipo_producto} onChange={cambiar('tipo_producto')}>
                <option value="no_perecedero">No perecedero</option>
                <option value="perecedero">🥬 Perecedero</option>
              </select>
            </Campo>
          </div>
          <div className="acciones">
            <button className="boton" type="submit" disabled={guardando}>
              {guardando ? 'Guardando…' : '💾 Guardar'}
            </button>
            <button className="boton secundario" type="button" onClick={cerrar}>Cancelar</button>
          </div>
        </form>
      )}

      <div className="barra">
        <Campo id="filtro" etiqueta="Ver pedidos">
          <select id="filtro" value={filtro} onChange={(e) => { setFiltro(e.target.value); setVisibles(POR_PAGINA) }}>
            <option value="todos">Todos</option>
            <option value="pendiente">🕒 Pendientes</option>
            <option value="asignado">🗺️ Asignados</option>
            <option value="entregado">✅ Entregados</option>
            <option value="cancelado">❌ Cancelados</option>
          </select>
        </Campo>
        {pedidos && <p role="status">{filtrados.length} pedido(s)</p>}
      </div>

      <Estado cargando={cargando} error={errorCarga} onReintentar={recargar} />

      {pedidos && (
        <>
          <div className="tabla-scroll">
            <table>
              <caption className="sr-only">Lista de pedidos</caption>
              <thead>
                <tr>
                  <th scope="col">N°</th><th scope="col">Cliente</th><th scope="col">Dirección</th>
                  <th scope="col">Peso</th><th scope="col">Horario</th><th scope="col">Prioridad</th>
                  <th scope="col">Estado</th><th scope="col">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {filtrados.slice(0, visibles).map((p) => (
                  <tr key={p.id}>
                    <td>#{p.id}</td>
                    <td>{p.cliente_id}{p.tipo_producto === 'perecedero' && <small>🥬 Perecedero</small>}</td>
                    <td>{p.direccion}{p.referencia && <small>📍 {p.referencia}</small>}</td>
                    <td>{p.peso_kg} kg</td>
                    <td>{hhmm(p.ventana_inicio)} – {hhmm(p.ventana_fin)}</td>
                    <td><span className={`insignia ${PRIORIDAD[p.prioridad].clase}`}>{PRIORIDAD[p.prioridad].texto}</span></td>
                    <td><span className={`insignia ${ESTADOS[p.estado].clase}`}>{ESTADOS[p.estado].texto}</span></td>
                    <td>
                      <div className="acciones">
                        {p.estado !== 'entregado' && (
                          <button className="boton chico secundario" onClick={() => abrirEdicion(p)}
                            aria-label={`Editar pedido ${p.id}`}>✏️ Editar</button>
                        )}
                        {(p.estado === 'pendiente' || p.estado === 'asignado') && (
                          <button className="boton chico peligro" onClick={() => cancelarPedido(p)}
                            aria-label={`Cancelar pedido ${p.id}`}>❌ Cancelar</button>
                        )}
                        {p.estado === 'cancelado' && (
                          <button className="boton chico" onClick={() => reactivar(p)}
                            aria-label={`Reactivar pedido ${p.id}`}>♻️ Reactivar</button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {filtrados.length > visibles && (
            <p>
              <button className="boton secundario" onClick={() => setVisibles((v) => v + POR_PAGINA)}>
                Ver más pedidos
              </button>
            </p>
          )}
        </>
      )}
    </>
  )
}