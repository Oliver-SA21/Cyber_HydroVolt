# Auditoría funcional del frontend y matriz de integración

Fecha: 2026-12-08. Alcance: frontend React recuperado desde `origin/main`,
contrastado contra los routers y esquemas del backend en `0b9f948`.

Este documento describe qué módulos son demostración, cuáles consumen la API
real y qué falta para conectar el resto. No sustituye al contrato canónico
(`docs/08_api/openapi.yaml`) ni autoriza cambios de modelo de datos.

## Matriz por módulo

| # | Módulo | Pantallas / componentes | Datos antes | Endpoints disponibles | Estado tras esta revisión | Permisos |
| - | ------ | ----------------------- | ----------- | --------------------- | ------------------------- | -------- |
| 1 | Dashboard | `pages/dashboard/Dashboard.jsx`, `AlertasAbiertas.jsx`, `EmbalseConduccion.jsx`, `Generador.jsx`, `NivelRiesgo.jsx`, `Turbina.jsx` | Todo simulado | `ALT-01`, `DEV-01`, `TEL-02` | Sigue simulado. No hay endpoint de KPIs agregados ni una serie de potencia por periodo; la pantalla se mantiene rotulada como entorno de simulación. | Todos los roles pueden verlo. |
| 2 | Monitoreo | `pages/monitoreo/Monitoreo.jsx`, `SensorTemperatura.jsx`, `ConfigurarUmbrales.jsx`, `EstadoSensores.jsx` | Sensores, umbrales y series simuladas | `SEN-01`, `DEV-01`, `TEL-02` | **Estado de sensores conectado**. La vista principal y los umbrales siguen simulados porque no existe endpoint de umbrales ni series históricas por turbina. | Lectura: cualquier rol autenticado. |
| 3 | Dispositivos y sensores | No hay pantalla independiente; `EstadoSensores.jsx` es la vista de catálogo | Catálogo simulado de 6 sensores | `DEV-01`..`DEV-04`, `SEN-01`..`SEN-04`, `TEL-02` | **Lectura conectada** en `EstadoSensores`: dispositivos, sensores, última medición y ubicación. No hay formulario de alta/edición, así que DEV-02/04 y SEN-02/04 no se usan. | Lectura: cualquier rol. Escritura: `admin` y `operator`. |
| 4 | Centro de alertas | `CentroAlertas.jsx`, `DetalleAlerta.jsx`, `AlertasCerradas.jsx`, `ReglasNotificaciones.jsx`, `AlertasDatos.js` | 10 alertas simuladas y reglas locales | `ALT-01`..`ALT-06`, `EVT-03`, `ANO-02` | **Listado, detalle, cambio de estado, observaciones e historial conectados**. Las alertas simuladas del módulo de IA se conservan y se marcan como «Simulación». Reglas y alta manual siguen siendo simulación porque la API no tiene endpoint de creación de alertas. | Lectura: cualquier rol. PATCH y observaciones: `admin` y `operator`. |
| 5 | Eventos | No hay pantalla de eventos | — | `EVT-01`..`EVT-03` | Sin pantalla que conectar. El detalle de una alerta muestra el evento de origen cuando `source_event_id` existe. | Crear: `admin`/`operator`. Leer: cualquier rol. |
| 6 | Ciberseguridad | `Ciberseguridad.jsx`, `TraficoRed.jsx`, `RegistroAccesos.jsx`, `DetalleIP.jsx`, `IntegridadMensajes.jsx`, `UsuariosRoles.jsx` | Logs, tráfico, IP e integridad simulados | Sólo `USER-01`/`USER-02` (Usuarios y roles) | **Usuarios y roles conectado**. No existen endpoints de accesos, tráfico, bloqueo de IP ni integridad de mensajes; esas vistas siguen simuladas. | Usuarios: sólo `admin`. |
| 7 | Inteligencia artificial | `InteligenciaArtificial.jsx`, `EntrenarModelo.jsx`, `SimularLectura.jsx`, `DatosEntrenamiento.jsx`, `MatrizConfusion.jsx`, `DetalleModelo.jsx`, `DetalleClasificacion.jsx` | Modelos, entrenamiento y clasificación simulados | `ANO-01`, `ANO-02` (sólo lectura) | Sigue simulado. El backend no expone entrenamiento, modelos ni clasificación. El detalle de alerta muestra la anomalía de origen cuando existe, sin presentarla como modelo entrenado. | Lectura de anomalías: cualquier rol. |
| 8 | Reportes | `Reportes.jsx`, `GenerarReporte.jsx`, `HistorialReportes.jsx`, `VistaPrevia.jsx`, `ExportarDatos.jsx`, `EstadisticasAlertas.jsx` | Historial y generación simulados en PDF/Excel | `REP-01`..`REP-04` | **No conectado**: el contrato sólo admite `telemetry`, `events`, `anomalies`, `alerts` y formatos `json`/`csv`; la interfaz ofrece tipos no canónicos y PDF/Excel. Conectarlo exigiría rediseñar el generador y la vista previa. | Crear: `admin`/`operator`. Listar/ver: `admin` ve todos; el resto sólo los propios. |
| 9 | Usuarios y roles | `UsuariosRoles.jsx` | Tabla simulada | `USER-01`, `USER-02` (y `USER-03`/`USER-04` sin UI) | **Conectado** desde la fase anterior: listado y alta reales. No hay edición ni desactivación en la interfaz. | Sólo `admin`. |

## Contratos y campos usados

### Sensores, dispositivos y telemetría

`GET /devices` (`DEV-01`): `id`, `code`, `name`, `description`, `status`,
`created_at`, `updated_at`.

`GET /sensors` (`SEN-01`): `id`, `device_id`, `code`, `name`,
`measurement_type`, `unit`, `status`, `created_at`, `updated_at`.

`GET /telemetry/measurements` (`TEL-02`, filtros `sensor_id`, `device_id`,
`from`, `to`, `limit`, `offset`): `id`, `sensor_id`, `observed_at`,
`received_at`, `value`, `unit`, `source_id`, `sequence`, `quality`.

La vista `EstadoSensores` usa `status` (`active`/`inactive`/`maintenance`),
`code`, `name`, `measurement_type`, `unit`, `device_id` y la última medición.
No inventa latencia MQTT ni mensajes: la sección antes llamada «Mensajes MQTT»
ahora muestra las últimas mediciones reales o un estado vacío.

### Alertas

`GET /alerts` (`ALT-01`): `id`, `severity`, `status`, `title`, `description`,
`created_at`, `updated_at`, `source_event_id`, `source_anomaly_id`,
`resolution_note`.

`PATCH /alerts/{id}` (`ALT-03`) sólo acepta:
`status` = `under_investigation` | `attended` y `resolution_note` opcional.
Transiciones válidas: `pending → under_investigation → attended →
under_investigation`.

`GET/POST /alerts/{id}/observations` (`ALT-04`/`ALT-05`): `id`, `alert_id`,
`content`, `author_id`, `created_at`.

`GET /alerts/{id}/status-history` (`ALT-06`): `previous_status`, `new_status`,
`changed_by`, `changed_at`.

Mapeo de la interfaz: `low/medium/high/critical` → `Baja/Media/Alta/Crítica`;
`pending/under_investigation/attended` → `Nueva/Revisión/Cerrada`. El ID visual
es `ALT-` + los primeros 8 caracteres del UUID; el UUID completo se conserva
para las llamadas. `tipo`, `componente`, `asignada a` y clasificación de IA
**no existen en la API** y se muestran como no disponibles.

### Eventos y anomalías

`GET /events/{id}` (`EVT-03`) devuelve `event_type`, `occurred_at`, `severity`,
`description`, `source`, `device_id`, `metadata`.

`GET /anomalies/{id}` (`ANO-02`) devuelve `sensor_id`, `measurement_id`,
`detected_at`, `score`, `detector`, `model_version`, `status`, `explanation`.
El detector real es mediana/MAD (`robust_zscore`); no es un modelo de machine
learning entrenado.

### Usuarios

`GET /users` (`USER-01`) y `POST /users` (`USER-02`) usan `username`,
`display_name`, `roles`, `is_active`, `created_at`, `updated_at`; el alta exige
contraseña de 12 a 128 caracteres y roles `admin`, `admin_tic` u `operator`.

## Pruebas realizadas en esta revisión

| Prueba | Resultado |
| ------ | --------- |
| `pytest -q` | 86 passed, 1 warning (`StarletteDeprecationWarning` por `httpx`). |
| `npm run build` | Exit 0. Advertencia de chunk > 500 kB y directivas `"use client"` de `lucide-react`. |
| `npm run lint` | Exit 0; sólo advertencias preexistentes de imports sin usar y espacios irregulares. |
| `GET /devices` y `GET /sensors` contra SQLite temporal | 1 dispositivo, 3 sensores (`SEN-FLOW-01`, `SEN-LEVEL-01`, `SEN-PRESS-01`). |
| `POST /telemetry/measurements:batch` | 6 registros aceptados; el último generó una anomalía y una alerta `critical`. |
| `GET /alerts` | Alerta real visible con `source_anomaly_id`; sin `source_event_id`. |
| `POST /alerts/{id}/observations` | Observación creada y recuperada. |
| `PATCH /alerts/{id}` `pending → attended` | 409 `INVALID_TRANSITION` (comportamiento esperado). |
| `PATCH pending → under_investigation → attended` | 200 en ambos pasos; historial con 2 transiciones. |
| Navegador: Monitoreo › Estado de sensores | Muestra 3/3 sensores, ubicación real, última lectura real y estado vacío para sensores sin mediciones. |
| Navegador: Centro de alertas | La alerta real aparece con Fuente «API» y riesgo «Crítica»; las simuladas con Fuente «Simulación». |
| Navegador: detalle de alerta real | Muestra anomalía de origen, historial, nota de resolución y observaciones; no muestra clasificación de IA inventada. |
| Navegador: nueva observación | Se guarda en la API y aparece en la lista. |
| Navegador: reabrir alerta | La alerta pasa a `under_investigation` en la API. |

No se ejecutaron migraciones, seeds sobre bases reales ni operaciones de
escritura sobre PostgreSQL/MongoDB. La prueba usó una SQLite temporal con
`CHV_AUTO_CREATE_TABLES=true`.

## Pendientes concretos

1. **Dashboard**: definir un endpoint de KPIs agregados o una consulta de
   telemetría por componente/periodo antes de sustituir las cifras simuladas.
2. **Monitoreo**: no hay endpoint de umbrales; `ConfigurarUmbrales` sigue
   guardando sólo en memoria. Las series por turbina requerirían asociar
   sensores a componentes y elegir una ventana temporal.
3. **Dispositivos y sensores**: faltan formularios de alta/edición para usar
   DEV-02/DEV-04 y SEN-02/SEN-04; no se crearon para no alterar el diseño.
4. **Centro de alertas**: la API no permite crear alertas manualmente ni
   asignar responsable, tipo o componente. Las reglas de notificación no tienen
   endpoint. La simulación de IA sigue creando alertas locales marcadas como
   «Simulación».
5. **Eventos**: no hay pantalla de historial de eventos; sólo se consulta el
   evento de origen de una alerta.
6. **Ciberseguridad**: no existen endpoints de accesos, tráfico, bloqueo de IP
   ni integridad de mensajes. Todo sigue simulado salvo Usuarios y roles.
7. **Inteligencia artificial**: no hay endpoints de modelos, entrenamiento ni
   clasificación. El único dato real es la anomalía mediana/MAD, que se muestra
   como contexto de la alerta.
8. **Reportes**: el contrato `REP-01` sólo acepta `telemetry`, `events`,
   `anomalies`, `alerts` y formatos `json`/`csv`; la interfaz usa PDF/Excel y
   tipos no canónicos. Falta rediseñar el generador y la vista previa.
9. **Usuarios**: faltan edición y desactivación en la interfaz para USER-03/04.
10. **Base de datos**: PostgreSQL/MongoDB reales no están disponibles en este
    entorno; la validación definitiva queda pendiente de la integración del
    modelo de Claude Web.
