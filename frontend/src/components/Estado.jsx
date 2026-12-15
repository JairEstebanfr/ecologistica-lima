// Muestra mensajes de "cargando" o de error de forma accesible (lectores de pantalla).
export default function Estado({ cargando, error, onReintentar }) {
  if (cargando) {
    return <p className="aviso info" role="status">⏳ Cargando datos…</p>
  }
  if (error) {
    return (
      <div className="aviso error" role="alert">
        <p>⚠️ {error}</p>
        {onReintentar && <button className="boton secundario" onClick={onReintentar}>Reintentar</button>}
      </div>
    )
  }
  return null
}