import { useState } from 'react'
import { api } from '../api/cliente'
import Campo from '../components/Campo'
import Estado from '../components/Estado'
import { useApi } from '../hooks/useApi'

const ANIO_MAX = new Date().getFullYear() + 1
const ICONO_TIPO = { camioneta: '🛻', furgon: '🚐', moto: '🏍️' }

const VACIO = {
  placa: '', tipo: 'camioneta', capacidad_kg: '', consumo_km_l: '', anio_fabricacion: '',
  factor_emision_kg_km: '', restriccion_centro_historico: false, activo: true,
}

// Del vehículo que viene de la API al formulario (todo texto, como lo manejan los inputs)
function aFormulario(v) {
  return {
    placa: v.placa, tipo: v.tipo, capacidad_kg: String(v.capacidad_kg), consumo_km_l: String(v.consumo_km_l),
    anio_fabricacion: String(v.anio_fabricacion), factor_emision_kg_km: String(v.factor_emision_kg_km),
    restriccion_centro_historico: v.restriccion_centro_historico, activo: v.activo,
  }
}

// Del formulario al cuerpo que espera la API (números de verdad; factor vacío = lo calcula el backend)
function aCuerpo(f) {
  return {
    placa: f.placa, tipo: f.tipo, capacidad_kg: Number(f.capacidad_kg), consumo_km_l: Number(f.consumo_km_l),
    anio_fabricacion: Number(f.anio_fabricacion),
    factor_emision_kg_km: f.factor_emision_kg_km === '' ? null : Number(f.factor_emision_kg_km),
    restriccion_centro_historico: f.restriccion_centro_historico, activo: f.activo,
  }
}

export default function Flota() {
  const { datos: vehiculos, cargando, error: errorCarga, recargar } = useApi(() => api.vehiculos())
  const [form, setForm] = useState(null)        // null = formulario cerrado
  const [editandoId, setEditandoId] = useState(null)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState(null)
  const [mensaje, setMensaje] = useState(null)

  const cambiar = (campo) => (e) => {
    const valor = e.target.type === 'checkbox' ? e.target.checked : e.target.value
    setForm((f) => ({ ...f, [campo]: valor }))
  }

  function abrirNuevo() {
    setForm(VACIO); setEditandoId(null); setError(null); setMensaje(null)
  }
  function abrirEdicion(v) {
    setForm(aFormulario(v)); setEditandoId(v.id); setError(null); setMensaje(null)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  function cerrar() {
    setForm(null); setEditandoId(null); setError(null)
  }

  async function guardar(e) {
    e.preventDefault()
    setError(null)
    setGuardando(true)
    try {
      const cuerpo = aCuerpo(form)
      if (editandoId) await api.editar('vehiculos', editandoId, cuerpo)
      else await api.crear('vehiculos', cuerpo)
      setMensaje(editandoId ? '✅ Vehículo actualizado' : '✅ Vehículo registrado')
      cerrar()
      recargar()
    } catch (err) {
      setError(err.message)
    } finally {
      setGuardando(false)
    }
  }

  async function darDeBaja(v) {
    if (!window.confirm(`¿Dar de baja el vehículo ${v.placa}? Podrás reactivarlo después.`)) return
    try {
      await api.borrar('vehiculos', v.id)
      setMensaje(`✅ Vehículo ${v.placa} dado de baja`)
      recargar()
    } catch (err) {
      setError(err.message)
    }
  }

  async function reactivar(v) {
    try {
      await api.editar('vehiculos', v.id, aCuerpo({ ...aFormulario(v), activo: true }))
      setMensaje(`✅ Vehículo ${v.placa} reactivado`)
      recargar()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <div className="barra">
        <div>
          <h1>🚚 Flota</h1>
          <p>Registra y revisa tus vehículos. Los de más de 15 años contaminan más y se marcan en amarillo.</p>
        </div>
        {!form && <button className="boton" onClick={abrirNuevo}>➕ Nuevo vehículo</button>}
      </div>

      {mensaje && <p className="aviso ok" role="status">{mensaje}</p>}
      {error && !form && <p className="aviso error" role="alert">⚠️ {error}</p>}

      {form && (
        <form className="formulario" onSubmit={guardar} aria-label={editandoId ? 'Editar vehículo' : 'Nuevo vehículo'}>
          <h2>{editandoId ? '✏️ Editar vehículo' : '➕ Nuevo vehículo'}</h2>
          {error && <p className="aviso error" role="alert">⚠️ {error}</p>}
          <div className="campos">
            <Campo id="placa" etiqueta="Placa" ayuda="Ejemplo: ABC-123">
              <input id="placa" aria-describedby="placa-ayuda" required maxLength={10} autoFocus
                value={form.placa} onChange={cambiar('placa')} />
            </Campo>
            <Campo id="tipo" etiqueta="Tipo de vehículo">
              <select id="tipo" value={form.tipo} onChange={cambiar('tipo')}>
                <option value="camioneta">🛻 Camioneta</option>
                <option value="furgon">🚐 Furgón</option>
                <option value="moto">🏍️ Moto</option>
              </select>
            </Campo>
            <Campo id="capacidad" etiqueta="Capacidad de carga (kg)">
              <input id="capacidad" type="number" step="any" min="1" max="20000" required
                value={form.capacidad_kg} onChange={cambiar('capacidad_kg')} />
            </Campo>
            <Campo id="consumo" etiqueta="Consumo (km por litro)" ayuda="Cuántos km recorre con 1 litro">
              <input id="consumo" aria-describedby="consumo-ayuda" type="number" step="any" min="0.1" max="60" required
                value={form.consumo_km_l} onChange={cambiar('consumo_km_l')} />
            </Campo>
            <Campo id="anio" etiqueta="Año de fabricación">
              <input id="anio" type="number" min="1980" max={ANIO_MAX} required
                value={form.anio_fabricacion} onChange={cambiar('anio_fabricacion')} />
            </Campo>
            <Campo id="factor" etiqueta="Emisión de CO₂ (kg por km)" ayuda="Déjalo vacío para calcularlo solo (2.68 ÷ consumo)">
              <input id="factor" aria-describedby="factor-ayuda" type="number" step="any" min="0.0001" max="5"
                value={form.factor_emision_kg_km} onChange={cambiar('factor_emision_kg_km')} />
            </Campo>
            <Campo id="centro" etiqueta="No puede entrar al Centro Histórico" claseExtra="check">
              <input id="centro" type="checkbox" checked={form.restriccion_centro_historico}
                onChange={cambiar('restriccion_centro_historico')} />
            </Campo>
            <Campo id="activo" etiqueta="Vehículo activo" claseExtra="check">
              <input id="activo" type="checkbox" checked={form.activo} onChange={cambiar('activo')} />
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

      <Estado cargando={cargando} error={errorCarga} onReintentar={recargar} />

      {vehiculos && (
        <div className="tabla-scroll">
          <table>
            <caption className="sr-only">Lista de vehículos de la flota</caption>
            <thead>
              <tr>
                <th scope="col">Placa</th><th scope="col">Tipo</th><th scope="col">Capacidad</th>
                <th scope="col">Consumo</th><th scope="col">CO₂ por km</th><th scope="col">Año</th>
                <th scope="col">Estado</th><th scope="col">Acciones</th>
              </tr>
            </thead>
            <tbody>
              {vehiculos.map((v) => (
                <tr key={v.id}>
                  <td><strong>{v.placa}</strong><small>termina en {v.ultimo_digito ?? '—'}</small></td>
                  <td><span aria-hidden="true">{ICONO_TIPO[v.tipo]} </span>{v.tipo}</td>
                  <td>{v.capacidad_kg} kg</td>
                  <td>{v.consumo_km_l} km/L</td>
                  <td>{v.factor_emision_kg_km} kg</td>
                  <td>
                    {v.anio_fabricacion}
                    {v.mas_de_15_anios && <small><span className="insignia amarillo">⚠️ +15 años</span></small>}
                  </td>
                  <td>
                    {v.activo ? <span className="insignia verde">✅ Activo</span> : <span className="insignia gris">⏸️ De baja</span>}
                    {v.restriccion_centro_historico && <small>🚫 Sin Centro Histórico</small>}
                  </td>
                  <td>
                    <div className="acciones">
                      <button className="boton chico secundario" onClick={() => abrirEdicion(v)}
                        aria-label={`Editar vehículo ${v.placa}`}>✏️ Editar</button>
                      {v.activo
                        ? <button className="boton chico peligro" onClick={() => darDeBaja(v)}
                            aria-label={`Dar de baja vehículo ${v.placa}`}>🗑️ Baja</button>
                        : <button className="boton chico" onClick={() => reactivar(v)}
                            aria-label={`Reactivar vehículo ${v.placa}`}>♻️ Reactivar</button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}