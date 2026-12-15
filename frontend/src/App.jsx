import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Conductor from './pages/Conductor'
import Dashboard from './pages/Dashboard'
import Flota from './pages/Flota'
import Inicio from './pages/Inicio'
import Mapa from './pages/Mapa'
import Pedidos from './pages/Pedidos'
import Pendiente from './pages/Pendiente'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Inicio />} />
          <Route path="flota" element={<Flota />} />
          <Route path="pedidos" element={<Pedidos />} />
          <Route path="mapa" element={<Mapa />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="*" element={<Pendiente titulo="Página no encontrada" />} />
        </Route>
        {/* El modo conductor va aparte: pantalla simple, sin el menú del administrador */}
        <Route path="conductor" element={<Conductor />} />
      </Routes>
    </BrowserRouter>
  )
}