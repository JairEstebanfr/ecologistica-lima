import { NavLink, Outlet } from 'react-router-dom'

// Opciones del menú: icono grande + texto (RNF-03, RES-07)
const OPCIONES = [
  { a: '/', icono: '🏠', texto: 'Inicio', fin: true },
  { a: '/flota', icono: '🚚', texto: 'Flota' },
  { a: '/pedidos', icono: '📦', texto: 'Pedidos' },
  { a: '/mapa', icono: '🗺️', texto: 'Rutas en mapa' },
  { a: '/dashboard', icono: '🌱', texto: 'Ahorro' },
  { a: '/conductor', icono: '🧑‍✈️', texto: 'Modo conductor' },
]

export default function Layout() {
  return (
    <div className="app">
      <a className="saltar" href="#contenido">Saltar al contenido</a>
      <header className="cabecera">
        <strong>🌿 EcoLogística Lima</strong> · DistriRápido S.A.C.
      </header>
      <nav className="menu" aria-label="Menú principal">
        {OPCIONES.map((o) => (
          <NavLink key={o.a} to={o.a} end={o.fin} className={({ isActive }) => (isActive ? 'activo' : '')}>
            <span className="icono" aria-hidden="true">{o.icono}</span>
            {o.texto}
          </NavLink>
        ))}
      </nav>
      <main id="contenido" className="contenido">
        <Outlet />
      </main>
    </div>
  )
}