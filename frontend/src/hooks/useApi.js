import { useCallback, useEffect, useState } from 'react'

/**
 * Carga datos de la API y maneja los estados de "cargando" y "error".
 * Uso: const { datos, cargando, error, recargar } = useApi(() => api.vehiculos())
 */
export function useApi(funcion) {
  const [datos, setDatos] = useState(null)
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState(null)

  const cargar = useCallback(async () => {
    setCargando(true)
    setError(null)
    try {
      setDatos(await funcion())
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    cargar()
  }, [cargar])

  return { datos, cargando, error, recargar: cargar }
}