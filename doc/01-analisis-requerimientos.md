# Documento de Análisis de Requerimientos
## EcoLogística Lima – Optimizador de Rutas Sostenibles para DistriRápido S.A.C.

- **Autor:** Jair Esteban Felix Romero – Universidad Continental
- **Asignatura:** Taller de Proyectos 2
- **Docente:** Gamarra
- **Versión:** 1.0 – 15/12/2026

---

## 1. Contexto del problema

DistriRápido S.A.C. es un operador logístico de San Juan de Lurigancho (Lima). Realiza más de 250 entregas diarias en San Juan de Lurigancho, El Agustino, Santa Anita y Ate, con una flota de 15 camionetas (mayormente diésel).

| Problema | Dato de la consigna |
|---|---|
| Congestión vehicular | Av. Próceres de la Independencia y Av. Fernando Belaúnde Terry en horas punta |
| Costos operativos | Combustible y mantenimiento = 35 % de los costos totales |
| Impacto ambiental | ≈ 3.5 t de CO₂ al mes |
| Incumplimiento de ventanas de tiempo | 22 % de entregas fuera de horario (penalidades y pérdida de clientes) |

## 2. Objetivos

**General:** desarrollar una plataforma web que optimice rutas de última milla resolviendo un VRPTW con enfoque Green VRP.

**Específicos:**
1. Gestionar flota, pedidos y (en alcance futuro) conductores y clientes.
2. Calcular rutas que minimicen distancia, combustible, CO₂ y penalizaciones por tardanza.
3. Visualizar rutas en un mapa interactivo con congestión y zonas de riesgo.
4. Mostrar indicadores de sostenibilidad en lenguaje simple.
5. Generar reportes PDF del impacto ambiental y económico.

## 3. Alcance

| Alcance | Requerimientos |
|---|---|
| **MVP implementado** | RF-01 a RF-07 (70 % o más de los RF, según el entregable c) |
| **Implementación parcial** | RF-10 (cálculo de árboles a plantar, integrado al dashboard y al reporte) |
| **Alcance futuro (documentado)** | RF-08 (gestión completa de conductores) y RF-09 (módulo de clientes). El descanso de conductores se modela en el MVP como parámetro de jornada por vehículo |

**Justificación del recorte:** el tiempo de la evaluación es limitado (270 min). Se prioriza el núcleo de valor (optimización, mapa, dashboard, reportes) y se deja diseñado el modelo de datos para incorporar RF-08 y RF-09 sin rediseño.

## 4. Supuestos y parámetros del modelo

Todo dato no entregado por la consigna se declara aquí. Todos los valores son **configurables** (archivo de configuración del backend).

| Parámetro | Valor | Origen |
|---|---|---|
| Precio del diésel | S/ 17.50 por galón (≈ S/ 4.62 por litro, 1 galón = 3.785 L) | Consigna (RF-06, RES-01) |
| Mantenimiento | S/ 1.20 por km | Consigna |
| Factor de emisión del diésel | 2.68 kg CO₂ por litro | Valor de referencia IPCC / GHG Protocol; base del cálculo según ISO 14083 |
| Factor de emisión por km | consumo (L/km) × 2.68 | Derivado, por vehículo |
| Absorción de CO₂ por árbol | 22 kg CO₂/año | Supuesto de referencia usado comúnmente; se documenta como estimación |
| Factor de corrección de distancia | 1.30 × distancia haversine | Supuesto: aproxima la red vial urbana sin depender de APIs |
| Velocidad base urbana | 35 km/h | Supuesto |
| Tráfico en tiempo real | **Simulado por franjas horarias** (ver abajo) | No se dispone de API key de Waze/Google (RES-09) |
| Tiempo de servicio por entrega | 10 min | Supuesto |
| Restricción por último dígito de placa | Regla configurable: 1-2 lunes, 3-4 martes, 5-6 miércoles, 7-8 jueves, 9-0 viernes | Supuesto de simulación basado en lo indicado en la consigna (RF-03, RES-04); la tabla real puede cargarse por configuración |
| Jornada de conducción | Máx. 8 h, descanso de 1 h por cada 4 h | Consigna (RES-04) |

**Simulación de tráfico por franjas (factor multiplicador del tiempo de viaje):**

| Franja | Factor | Nivel |
|---|---|---|
| 05:00 – 07:00 | 1.0 | Verde |
| 07:00 – 09:00 (hora punta) | 1.8 | Rojo |
| 09:00 – 17:00 | 1.2 | Amarillo |
| 17:00 – 20:00 (hora punta) | 1.9 | Rojo |
| 20:00 – 22:00 | 1.0 | Verde |

**Justificación:** las APIs de tráfico en tiempo real requieren credenciales con costo y su cobertura en Lima es variable (RES-09). La simulación por franjas reproduce el comportamiento documentado de horas punta y permite probar el algoritmo de forma reproducible. La arquitectura aísla este cálculo en un módulo reemplazable por una API real.

## 5. Requerimientos funcionales

| Código | Requerimiento | Condición local considerada | Estado |
|---|---|---|---|
| RF-01 | **Gestión de flota:** registrar vehículos con placa, tipo (camioneta, furgón, moto), capacidad (kg), consumo (km/L), factor de emisión (kg CO₂/km) y año de fabricación | Vehículos de más de 15 años con alto factor de emisión; restricción de diésel en el Centro Histórico (bandera por vehículo) | MVP |
| RF-02 | **Gestión de pedidos:** ID de cliente, dirección, coordenadas GPS, peso, volumen, ventana de tiempo, prioridad (express, estándar, económico) y tipo de producto (perecedero, no perecedero) | Direcciones sin nomenclatura estándar en SJL; campo de **punto de referencia** | MVP |
| RF-03 | **Generación de rutas optimizadas:** algoritmo genético para VRPTW con capacidad, ventanas, penalización por tardanza, restricción por dígito de placa, descanso de conductores, combustible y CO₂ | Franjas de tráfico simuladas; restricción vehicular por placa | MVP |
| RF-04 | **Visualización en mapa:** rutas, puntos de entrega, tiempo por tramo y congestión verde/amarillo/rojo (Leaflet/OpenStreetMap) | Límites distritales y zonas de riesgo (ej. Ciudades Satélite de Santa Anita) | MVP |
| RF-05 | **Dashboard de indicadores:** km totales, CO₂, combustible ahorrado, cumplimiento de ventanas, ahorro vs ruta secuencial y equivalente ambiental | Lenguaje accesible ("Has ahorrado S/ XX en combustible hoy") | MVP |
| RF-06 | **Reportes de sostenibilidad (PDF):** CO₂ por ruta, costo del ciclo de vida, ahorro y metas de cero carbono | Diésel S/ 17.50/galón y mantenimiento S/ 1.20/km | MVP |
| RF-07 | **Re-optimización dinámica** ante nuevos pedidos, cancelaciones, accidentes o averías | Incidentes simulados (SIMAT/Waze CCP como fuente futura) | MVP |
| RF-08 | Gestión de conductores (nombre, DNI, licencia, experiencia, disponibilidad, contacto) | Jornadas máximas y punto de partida del conductor | Alcance futuro |
| RF-09 | Módulo de clientes (preferencias de entrega) | Bodegas con horarios de 6:00 a 21:00 | Alcance futuro |
| RF-10 | Plan de compensación de carbono (árboles necesarios) | Reforestación en Lima (ej. Lomas de Lima) | Parcial |

### Criterios de aceptación del MVP

| Código | Criterio verificable |
|---|---|
| RF-01 | Se puede crear, listar, editar y eliminar un vehículo; se rechazan placas duplicadas y valores no positivos |
| RF-02 | Se puede registrar un pedido con ventana válida (inicio < fin) y coordenadas dentro de Lima; el punto de referencia es opcional |
| RF-03 | Con 150 pedidos y 15 vehículos devuelve una solución válida en < 45 s; no excede capacidad ni usa vehículos restringidos ese día |
| RF-04 | Cada ruta se dibuja con un color distinto; los tramos se pintan según la congestión de su franja |
| RF-05 | El dashboard muestra los 6 indicadores y la frase de equivalencia en árboles |
| RF-06 | Se descarga un PDF con CO₂ por ruta y resumen económico |
| RF-07 | Tras agregar un pedido o reportar una avería, se recalcula en < 30 s y se actualiza el mapa |

## 6. Requerimientos no funcionales

| Código | Requerimiento | Métrica | Cómo se verifica |
|---|---|---|---|
| RNF-01 | Rendimiento | Solución en ≤ 45 s (150 pedidos, 15 vehículos); re-optimización en < 30 s | Prueba de rendimiento automatizada (Fase 7) |
| RNF-02 | Seguridad | OWASP Top 10: consultas parametrizadas, validación de entradas, CORS restringido, secretos fuera del repo; Ley N° 29733 | Revisión de código y casos de prueba |
| RNF-03 | Accesibilidad | WCAG 2.1 AA: contraste, etiquetas, navegación por teclado, iconos grandes | Lista de verificación WCAG |
| RNF-04 | Escalabilidad | Hasta 1,000 pedidos/día y 50 vehículos; backend sin estado | Diseño de arquitectura (API sin estado, BD relacional) |
| RNF-05 | Usabilidad | "Modo conductor" simplificado: solo ruta, entregas pendientes y alertas | Prueba de aceptación |
| RNF-06 | Disponibilidad | 99.5 % en horario 5:00–22:00; contingencia ante cortes de energía | Documentada: respaldo local en el dispositivo (alcance futuro) |
| RNF-07 | Documentación | Proceso, arquitectura, manuales, API y contexto logístico de Lima | Carpeta `/doc` |

## 7. Restricciones adaptadas a Lima

| Código | Restricción | Tratamiento en el proyecto | Estado |
|---|---|---|---|
| RES-01 | Costo del ciclo de vida (TCO) | Parámetros de combustible, mantenimiento y depreciación (20 % anual) en el reporte | Implementado |
| RES-02 | Cero carbono neto en 3 años | Plan en el reporte: optimización, GNV/eléctrico y compensación con árboles | Parcial |
| RES-03 | Áreas ecológicas y zonas sensibles | Zonas de exclusión como polígonos configurables | Parcial |
| RES-04 | Descansos y restricción por placa | Parámetros de jornada y regla de placa en el algoritmo | Implementado |
| RES-05 | Presupuesto S/ 500,000 (MVP) y S/ 120,000 anuales | Análisis en la sección 8 | Documentado |
| RES-06 | Stack de código abierto y baja conectividad | FastAPI, React, PostgreSQL, Leaflet; interfaz ligera y responsive | Implementado |
| RES-07 | Español peruano e iconos universales | Textos como "Vamos a la ruta"; iconos grandes y semáforo de tráfico | Implementado |
| RES-08 | Normativa (Ley N° 29733 y normas de tránsito) | Datos mínimos de conductores; roles y acceso por perfil | Parcial |
| RES-09 | Datos georreferenciados y tráfico | Coordenadas GPS; tráfico simulado por franjas (ver sección 4) | Implementado |
| RES-10 | Seguridad vial | Zonas de riesgo definidas por el equipo con penalización en el costo de ruta | Implementado |
| RES-11 | Clima (neblina de invierno) | Parámetro de velocidad reducida en la franja 6:00–8:00 (junio–septiembre) | Documentado |
| RES-12 | Infraestructura vial | Campo de tipo de vía en el modelo; vehículos pesados evitan vías no pavimentadas | Documentado |

> **Nota normativa:** las leyes y decretos se citan según la consigna. Las reglas de tránsito y jornada se implementan como **parámetros configurables**, de modo que puedan ajustarse al texto vigente sin cambiar el código. Las zonas de riesgo del MVP son datos de ejemplo definidos por el equipo, no información oficial de la PNP.

## 8. Análisis de factibilidad

### 8.1 Técnica

Se usan tecnologías de código abierto maduras (Python, FastAPI, React, PostgreSQL, Leaflet). El algoritmo genético es implementable con NumPy y cumple el tiempo exigido para 150 pedidos y 15 vehículos. **Riesgo:** medio (tiempo de ejecución del algoritmo). **Mitigación:** cálculo vectorizado, matriz de distancias precalculada y límite de tiempo configurable.

### 8.2 Económica

- Presupuesto del MVP: S/ 500,000. Costo operativo anual: S/ 120,000.
- Infraestructura en la nube: ≈ USD 500/mes (≈ S/ 22,000 al año a un tipo de cambio de 3.7).
- Impacto esperado: reducir combustible y mantenimiento (35 % de los costos) y evitar penalidades del 22 % de entregas tardías.
- **Compensación de carbono:** 3.5 t/mes = 42 t/año. Con 22 kg CO₂/árbol/año se requieren ≈ **1,910 árboles al año**.
- **Hallazgo sobre GNV:** con los datos de la consigna, el consumo mensual por camioneta es ≈ 87 L de diésel (3.5 t ÷ 2.68 ÷ 15 vehículos), es decir ≈ S/ 400 al mes. Con GNV a S/ 12.50 por m³ y una equivalencia aproximada de 1 m³ de GNV por litro de diésel, el GNV costaría más que el diésel y la conversión (S/ 5,000 por vehículo) no recuperaría la inversión. El precio indicado parece inconsistente con la afirmación de que el GNV es más económico. El sistema deja el precio del GNV como parámetro y el reporte incluye la fórmula del ROI a 3 años para recalcularla con el dato verificado.

### 8.3 Operativa

La plataforma reemplaza la planificación manual de rutas. El modo conductor reduce la curva de aprendizaje. **Riesgo:** resistencia al cambio; se mitiga con interfaz simple y capacitación mediante el manual de usuario.

### 8.4 Legal

Cumplimiento de la Ley N° 29733: solo se almacenan los datos mínimos necesarios, con acceso por roles. Las normas de tránsito se aplican como parámetros configurables (ver nota normativa).

### 8.5 Ambiental

El sistema reduce emisiones al disminuir kilómetros recorridos y mide la huella según ISO 14083. Con Green Software se minimiza el consumo del propio sistema (consultas eficientes, respuestas livianas).

### 8.6 Cronograma

Desarrollo del MVP dentro de la ventana de evaluación de 270 minutos, en fases (análisis, diseño, backend, optimización, frontend, reportes, pruebas, documentación y cierre).

## 9. Estándares y normas

| Estándar | Aplicación | Justificación local |
|---|---|---|
| W3C | HTML, CSS y JS validados | Compatibilidad con navegadores antiguos en dispositivos de bajo costo |
| ISO/IEC 25010 | Evaluación de las 8 características de calidad en la Fase 7 | Fiabilidad en entornos con internet inestable |
| OWASP Top 10 | Validación de entradas, consultas parametrizadas, CORS restringido, secretos fuera del repo | Protección de datos de clientes y conductores |
| Green Software | Consultas SQL eficientes, respuestas livianas, sin dependencias innecesarias | Reducir la huella del propio sistema |
| WCAG 2.1 AA | Alto contraste, etiquetas, foco visible, iconos grandes | Conductores con limitaciones visuales o motrices |
| ISO 14083 | Cálculo de CO₂ por ruta (consumo × factor de emisión) | Alineado con las NDC del Perú |

## 10. Riesgos

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---:|
| El algoritmo supera los 45 s | Media | Alto | Vectorización, límite de tiempo, semilla inicial voraz |
| Falta de datos reales de tráfico | Alta | Medio | Simulación por franjas, módulo reemplazable |
| Datos de prueba poco realistas | Media | Medio | Coordenadas aproximadas por distrito, documentadas como supuesto |
| Tiempo insuficiente | Media | Alto | Recorte documentado de RF-08 y RF-09 |
| Inconsistencias en normativa o datos de la consigna | Media | Bajo | Parámetros configurables y notas en el documento |

## 12. Supuestos del motor de optimización

- **Costo fijo por vehículo usado:** S/ 57.69 por día (sueldo de S/ 1,500 mensuales entre 26 días laborables, según RES-01). Incentiva usar menos vehículos.
- **Costo sombra del CO2:** S/ 0.15 por kg, un supuesto para que el algoritmo prefiera rutas y vehículos con menos emisiones. No se suma al costo operativo reportado.
- **Penalidad por tardanza:** S/ 1.50 por minuto, multiplicada por 3 (express), 1 (estándar) o 0.5 (económico).
- **Jornada:** máximo 8 h por conductor, con descanso de 1 h tras 4 h de conducción continua y regreso al depósito antes de las 22:00.
- **Salida diferida:** cada conductor sale del depósito justo a tiempo para su primera entrega (no antes de las 06:00).
- **Zonas de riesgo:** tres zonas de ejemplo definidas por el equipo (no son datos oficiales de la PNP). Se penaliza el tramo cuya mitad cae dentro de la zona.
- **Ruta secuencial (línea base):** pedidos atendidos en orden de registro, sin optimizar. El ahorro del dashboard se calcula contra esa línea base, y el ahorro en soles se reporta solo sobre combustible y mantenimiento (las penalidades evitadas se muestran aparte).
- **Combustible de la moto:** se valora al precio del diésel por simplicidad. Es una moto entre 15 vehículos, con impacto despreciable.
- **Almacenamiento de planes:** rutas y paradas se guardan como JSON dentro de la tabla `plan_ruta`, una simplificación del MVP respecto al diseño relacional de rutas y paradas.
