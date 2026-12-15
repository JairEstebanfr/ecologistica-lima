// Etiqueta + control de formulario + texto de ayuda, bien enlazados (accesibilidad WCAG).
// Uso: <Campo id="placa" etiqueta="Placa" ayuda="Ej. ABC-123"><input id="placa" .../></Campo>
export default function Campo({ id, etiqueta, ayuda, claseExtra = '', children }) {
  return (
    <div className={`campo ${claseExtra}`}>
      <label htmlFor={id}>{etiqueta}</label>
      {children}
      {ayuda && <small id={`${id}-ayuda`}>{ayuda}</small>}
    </div>
  )
}