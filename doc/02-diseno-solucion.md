# Diseño de la Solución – EcoLogística Lima

- **Versión:** 1.0 – 15/12/2026
- **Autor:** Jair Esteban Felix Romero

---

## 1. Arquitectura del sistema

Arquitectura cliente-servidor en 3 capas, con backend **sin estado** (JWT), lo que permite escalar horizontalmente (RNF-04).

```mermaid
flowchart LR
    subgraph Cliente["Navegador (React + Leaflet)"]
        UI["Interfaz web<br/>Admin / Despachador"]
        MC["Modo conductor"]
    end
    subgraph Servidor["Backend (FastAPI)"]
        R["Routers REST<br/>/api/*"]
        S["Servicios<br/>(reglas de negocio)"]
        O["Motor de optimización<br/>(Algoritmo Genético)"]
        T["Módulo de tráfico simulado<br/>(franjas horarias)"]
        P["Generador de reportes PDF"]
    end
    DB[("PostgreSQL")]
    OSM["OpenStreetMap<br/>(teselas del mapa)"]

    UI --> R
    MC --> R
    R --> S
    S --> O
    O --> T
    S --> P
    S --> DB
    UI --> OSM
```

### Decisiones de diseño

| Decisión | Justificación (contexto Lima) |
|---|---|
| FastAPI | Rápido, valida entradas con Pydantic (OWASP) y genera Swagger/OpenAPI automáticamente |
| PostgreSQL | Relacional, robusto, consultas parametrizadas con SQLAlchemy |
| React + Leaflet | Mapa ligero y gratuito; interfaz responsive para conexiones lentas (RES-06) |
| Algoritmo Genético | Maneja bien capacidad, ventanas y penalizaciones; fácil de limitar por tiempo |
| Distancia haversine × 1.30 | Evita depender de APIs de pago; documentado como supuesto |
| Tráfico por franjas | Sin API key disponible; módulo reemplazable por Waze/Google |
| API sin estado + JWT | Escalabilidad horizontal (RNF-04) |

### Estructura de capas del backend

```text
backend/app/
├── main.py            # Aplicación FastAPI
├── config.py          # Parámetros (precios, factores, franjas)
├── database.py        # Conexión SQLAlchemy
├── models/            # Tablas (SQLAlchemy)
├── schemas/           # Validación de entrada/salida (Pydantic)
├── routers/           # Endpoints REST
├── services/          # Reglas de negocio
└── optimizer/         # Algoritmo genético, tráfico, métricas
```

## 2. Diagrama de casos de uso

Mermaid no tiene un diagrama de casos de uso nativo; se representa con un diagrama de flujo (actores a la izquierda, casos de uso a la derecha).

```mermaid
flowchart LR
    ADM(["👤 Administrador"])
    DES(["👤 Despachador"])
    CON(["👤 Conductor"])

    subgraph Sistema["EcoLogística Lima"]
        CU1(["Gestionar flota (RF-01)"])
        CU2(["Gestionar pedidos (RF-02)"])
        CU3(["Generar rutas optimizadas (RF-03)"])
        CU4(["Ver rutas en el mapa (RF-04)"])
        CU5(["Ver dashboard de indicadores (RF-05)"])
        CU6(["Descargar reporte PDF (RF-06)"])
        CU7(["Re-optimizar ruta (RF-07)"])
        CU8(["Gestionar usuarios y accesos"])
        CU9(["Ver mi ruta y entregas (modo conductor)"])
        CU10(["Reportar incidente"])
    end

    ADM --> CU1
    ADM --> CU8
    ADM --> CU6
    DES --> CU2
    DES --> CU3
    DES --> CU4
    DES --> CU5
    DES --> CU7
    DES --> CU6
    CON --> CU9
    CON --> CU10
    CU10 -.->|dispara| CU7
```

| Caso de uso | Actor | Precondición | Resultado |
|---|---|---|---|
| Generar rutas optimizadas | Despachador | Hay vehículos y pedidos pendientes | Plan de rutas con métricas |
| Re-optimizar ruta | Despachador | Existe un plan activo | Plan recalculado en < 30 s |
| Reportar incidente | Conductor | Tiene ruta asignada | Incidente registrado y re-optimización disponible |
| Descargar reporte PDF | Administrador / Despachador | Existe un plan | Archivo PDF |

## 3. Diagrama de clases

```mermaid
classDiagram
    class Usuario {
        +int id
        +string nombre
        +string email
        +string hash_password
        +string rol
    }
    class Vehiculo {
        +int id
        +string placa
        +string tipo
        +float capacidad_kg
        +float consumo_km_l
        +float factor_emision_kg_km
        +int anio_fabricacion
        +bool restriccion_centro_historico
        +ultimo_digito() int
        +puede_circular(dia) bool
    }
    class Pedido {
        +int id
        +string cliente_id
        +string direccion
        +string referencia
        +float lat
        +float lon
        +float peso_kg
        +float volumen_m3
        +time ventana_inicio
        +time ventana_fin
        +string prioridad
        +string tipo_producto
        +string estado
    }
    class PlanRuta {
        +int id
        +date fecha
        +float distancia_total_km
        +float co2_kg
        +float combustible_l
        +float costo_total
        +float cumplimiento_ventanas
        +float tiempo_calculo_s
    }
    class Ruta {
        +int id
        +float distancia_km
        +float tiempo_min
        +float co2_kg
        +float combustible_l
    }
    class Parada {
        +int orden
        +time llegada_estimada
        +float tardanza_min
        +string nivel_congestion
    }
    class ZonaRiesgo {
        +int id
        +string nombre
        +float lat
        +float lon
        +float radio_m
        +float penalizacion
    }
    class Incidente {
        +int id
        +string tipo
        +string descripcion
    }
    class Optimizador {
        +resolver(pedidos, vehiculos, config) PlanRuta
        +reoptimizar(plan, evento) PlanRuta
    }
    class ModuloTrafico {
        +factor(hora) float
        +nivel(hora) string
    }

    PlanRuta "1" --> "*" Ruta
    Ruta "1" --> "*" Parada
    Ruta "*" --> "1" Vehiculo
    Parada "*" --> "1" Pedido
    PlanRuta "1" --> "*" Incidente
    Optimizador ..> Vehiculo
    Optimizador ..> Pedido
    Optimizador ..> ZonaRiesgo
    Optimizador ..> ModuloTrafico
    Optimizador ..> PlanRuta : genera
```

## 4. Diagramas de secuencia

### 4.1 Generar rutas optimizadas (RF-03, RF-04, RF-05)

```mermaid
sequenceDiagram
    actor D as Despachador
    participant F as Frontend (React)
    participant A as API (FastAPI)
    participant S as Servicio de rutas
    participant O as Optimizador (GA)
    participant B as PostgreSQL

    D->>F: Clic en "Calcular rutas"
    F->>A: POST /api/optimizacion (JWT)
    A->>A: Valida token y entradas
    A->>S: solicitar_plan(fecha)
    S->>B: Consulta vehículos activos y pedidos pendientes
    B-->>S: Datos
    S->>O: resolver(pedidos, vehiculos, config)
    O->>O: Matriz de distancias + tráfico por franja
    O->>O: Evolución (selección, cruce, mutación)
    O-->>S: Mejor solución + métricas
    S->>B: Guarda plan, rutas y paradas
    S-->>A: Plan completo
    A-->>F: 200 OK (JSON)
    F-->>D: Mapa con rutas + dashboard
```

### 4.2 Re-optimización por avería (RF-07)

```mermaid
sequenceDiagram
    actor C as Conductor
    actor D as Despachador
    participant F as Frontend
    participant A as API
    participant O as Optimizador
    participant B as PostgreSQL

    C->>F: Reporta avería (modo conductor)
    F->>A: POST /api/incidentes
    A->>B: Registra incidente
    D->>F: Clic en "Re-optimizar"
    F->>A: POST /api/optimizacion/reoptimizar
    A->>B: Obtiene plan activo y entregas pendientes
    A->>O: reoptimizar(plan, vehículo averiado)
    O-->>A: Nuevo plan (solo pendientes)
    A->>B: Guarda nueva versión del plan
    A-->>F: Plan actualizado
    F-->>D: Mapa y dashboard actualizados
```

## 5. Modelo de base de datos

```mermaid
erDiagram
    USUARIO {
        int id PK
        string nombre
        string email UK
        string hash_password
        string rol
        bool activo
    }
    VEHICULO {
        int id PK
        string placa UK
        string tipo
        float capacidad_kg
        float consumo_km_l
        float factor_emision_kg_km
        int anio_fabricacion
        bool restriccion_centro_historico
        bool activo
    }
    PEDIDO {
        int id PK
        string cliente_id
        string direccion
        string referencia
        float lat
        float lon
        float peso_kg
        float volumen_m3
        time ventana_inicio
        time ventana_fin
        string prioridad
        string tipo_producto
        string estado
    }
    PLAN_RUTA {
        int id PK
        date fecha
        float distancia_total_km
        float co2_kg
        float combustible_l
        float costo_total
        float cumplimiento_ventanas
        float tiempo_calculo_s
        bool es_base_secuencial
    }
    RUTA {
        int id PK
        int plan_id FK
        int vehiculo_id FK
        float distancia_km
        float tiempo_min
        float co2_kg
        float combustible_l
    }
    PARADA {
        int id PK
        int ruta_id FK
        int pedido_id FK
        int orden
        time llegada_estimada
        float tardanza_min
        string nivel_congestion
    }
    ZONA_RIESGO {
        int id PK
        string nombre
        float lat
        float lon
        float radio_m
        float penalizacion
    }
    INCIDENTE {
        int id PK
        int plan_id FK
        int vehiculo_id FK
        string tipo
        string descripcion
        datetime creado_en
    }
    PLAN_RUTA ||--o{ RUTA : contiene
    VEHICULO ||--o{ RUTA : realiza
    RUTA ||--o{ PARADA : incluye
    PEDIDO ||--o{ PARADA : se_entrega_en
    PLAN_RUTA ||--o{ INCIDENTE : registra
    VEHICULO ||--o{ INCIDENTE : afecta
```

**Notas de diseño:**
- `es_base_secuencial` marca el plan de comparación (ruta secuencial sin optimizar) que usa el dashboard para calcular el ahorro (RF-05).
- Las tablas `CONDUCTOR` y `CLIENTE` (RF-08, RF-09) se agregarán sin modificar las existentes: `RUTA` tendrá un `conductor_id` opcional y `PEDIDO.cliente_id` pasará a ser clave foránea.
- Índices: `vehiculo.placa` (único), `pedido.estado` y `parada.ruta_id` para consultas frecuentes (Green Software).
- Enumeraciones (validadas en la API): `tipo` = camioneta | furgon | moto; `prioridad` = express | estandar | economico; `tipo_producto` = perecedero | no_perecedero; `rol` = admin | despachador | conductor.

## 6. API REST (resumen)

| Método | Ruta | Descripción | RF |
|---|---|---|---|
| POST | /api/auth/login | Inicio de sesión (JWT) | RNF-02 |
| GET/POST | /api/vehiculos | Listar / crear vehículos | RF-01 |
| PUT/DELETE | /api/vehiculos/{id} | Editar / eliminar | RF-01 |
| GET/POST | /api/pedidos | Listar / crear pedidos | RF-02 |
| PUT/DELETE | /api/pedidos/{id} | Editar / cancelar | RF-02 |
| POST | /api/optimizacion | Calcula el plan de rutas | RF-03 |
| GET | /api/planes/{id} | Plan con rutas y paradas | RF-04 |
| GET | /api/planes/{id}/indicadores | Métricas del dashboard | RF-05 |
| GET | /api/planes/{id}/reporte.pdf | Reporte de sostenibilidad | RF-06 |
| POST | /api/optimizacion/reoptimizar | Recalcula ante eventos | RF-07 |
| POST | /api/incidentes | Registra incidente | RF-07 |
| GET | /api/zonas-riesgo | Zonas de riesgo para el mapa | RF-04 |

## 7. Diseño de la interfaz (mockups)

### Lineamientos de diseño (RNF-03, RNF-05, RES-07)

| Elemento | Especificación |
|---|---|
| Tamaño de texto base | 18 px mínimo; títulos 24–32 px |
| Botones | Altura mínima 48 px, con icono + texto |
| Paleta de alto contraste | Verde principal `#1B5E20`, texto `#111111`, fondo `#FFFFFF`, alerta `#B71C1C` |
| Semáforo de tráfico | Verde `#2E7D32` · Amarillo `#F9A825` · Rojo `#C62828` |
| Iconos | Universales: 📦 entrega, 🚚 vehículo, 🚦 tráfico, ⚠️ alerta, ✅ completado |
| Idioma | Español peruano ("Vamos a la ruta", "Chamba de hoy") |
| Responsive | Escritorio 1440×900 y móvil 360×800 |

### Pantallas

| # | Pantalla | Contenido | Dispositivo |
|---|---|---|---|
| P1 | Inicio de sesión | Correo, contraseña, botón grande "Ingresar" | Ambos |
| P2 | Panel principal (dashboard) | Tarjetas: km recorridos, CO₂, combustible ahorrado, cumplimiento de ventanas, ahorro %, árboles equivalentes; frase "Has ahorrado S/ XX en combustible hoy"; botón "Calcular rutas" | Escritorio |
| P3 | Flota | Tabla de vehículos, botón "Nuevo vehículo", formulario (placa, tipo, capacidad, consumo, año) con validación | Escritorio |
| P4 | Pedidos | Tabla filtrable, formulario con dirección, punto de referencia, coordenadas, peso, ventana, prioridad, tipo de producto | Escritorio |
| P5 | Mapa de rutas | Mapa Leaflet con rutas de color por vehículo, marcadores numerados, tramos con semáforo de tráfico, zonas de riesgo como círculos rojos, panel lateral con tiempos por tramo | Escritorio |
| P6 | Modo conductor | Una sola ruta, entregas pendientes como tarjetas grandes con botón "✅ Entregado", alerta de tráfico y botón "⚠️ Reportar problema" | Móvil |
| P7 | Reportes | Selector de plan y botón "Descargar PDF" | Escritorio |