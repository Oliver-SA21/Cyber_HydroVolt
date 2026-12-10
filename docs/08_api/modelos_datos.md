# Modelos de datos propuestos

Todos los identificadores UUID; timestamps `timestamptz` UTC; nombres `snake_case`; claves foráneas explícitas; borrado lógico/retención por decidir. Las entidades de este documento son el contrato de diseño y coinciden con el ORM de `backend/models.py`, que tiene **14 tablas**: las 13 entidades implementadas de la tabla más `RevokedToken`. `Scenario` sigue siendo una propuesta no implementada y no cuenta como tabla del ORM. El esquema físico de 45 tablas de `docs/09_database/sql/legacy` es un activo de referencia de otra rama y **no** es el esquema que ejecuta la API; su correspondencia quedó resuelta en la decisión 18 (`docs/09_database/modelo_definitivo.md`).

| Entidad | Atributos y restricciones | Relaciones |
|---|---|---|
| User | `id UUID PK`, `username varchar(80) unique`, `password_hash text`, `display_name varchar(120)`, `roles json` (lista de `admin`, `admin_tic`, `operator`), `is_active bool`, `created_at`, `updated_at`, `last_login_at?` | Autor/audit actor de eventos y reportes. Los roles se guardan como lista validada, no como tabla `Role`. |
| RevokedToken (infraestructura) | `jti varchar(36) PK`, `expires_at timestamptz` (indexado), `revoked_at timestamptz` | Registro de JWT revocados que `security.py` consulta en cada petición autenticada. La operación de cierre de sesión que lo alimenta sigue pendiente (RF-02). |
| TechnicalEmitter | `id UUID PK`, `code varchar(64) unique`, `name varchar(120)`, `key_hash text`, `scopes json`, `is_active bool`, `last_used_at?`, timestamps | Emisor técnico independiente de `User`; sólo `telemetry:write`; sin endpoint individual de administración. |
| Device | `id UUID PK`, `code varchar(64)`, `name varchar(120)`, `description?`, `status active|inactive|maintenance`, timestamps | 1:N Sensor; code unique |
| Sensor | `id UUID PK`, `device_id FK`, `code`, `name`, `measurement_type`, `unit`, `status active|inactive|maintenance`, timestamps | N:1 Device; 1:N Measurement |
| Measurement | `id UUID PK`, `sensor_id FK`, `observed_at timestamptz`, `received_at timestamptz`, `value double precision finite`, `unit`, `source_id`, `sequence? bigint`, `quality valid|invalid|suspect` | N:1 Sensor; unique `(sensor_id,source_id)` idempotency; indexed `(sensor_id,observed_at)` |
| Event | `id UUID PK`, `event_type varchar(80)`, `occurred_at`, `recorded_at`, `severity info|low|medium|high|critical`, `description`, `source?`, `device_id? FK`, `metadata jsonb bounded`, `created_by? FK` | N:1 Device/User |
| Anomaly | `id UUID PK`, `sensor_id FK`, `measurement_id? FK`, `detected_at`, `score double precision`, `detector varchar(80)`, `model_version?`, `status new|reviewed|dismissed`, `explanation?` | Sensor, Measurement; un detector reproducible |
| Alert | `id UUID PK`, `severity low|medium|high|critical` (RF-23), `status pending|under_investigation|attended` (RF-26), `title`, `description`, `created_at`, `updated_at`, `source_event_id? FK`, `source_anomaly_id? FK`, `resolution_note?` | Event/Anomaly; estado independiente del riesgo; no overwrite of origin |
| AlertStatusChange | `id UUID PK`, `alert_id FK`, `previous_status`, `new_status`, `changed_by FK`, `changed_at` | N:1 Alert/User; solo las tres transiciones aprobadas; historial inmutable |
| AlertObservation | `id UUID PK`, `alert_id FK`, `content`, `author_id FK`, `created_at` | N:1 Alert/User; 1:N por alerta; inmutable; no cambia estado ni riesgo |
| Report | `id UUID PK`, `report_type`, `status queued|running|completed|failed`, `parameters jsonb`, `format json|csv`, `created_by FK`, timestamps, `result jsonb?`, `failure_code?` | N:1 User; límites de retención/tamaño por aprobar |
| Scenario (propuesta) | `id UUID PK`, `name`, `description?`, `configuration jsonb`, `status stopped|running`, timestamps, `started_by? FK` | Simulation state; incluir sólo si RF confirma persistencia/configuración |
| OutboxMessage (infraestructura) | `id UUID PK`, `event_type`, `aggregate_id UUID`, `payload jsonb`, `created_at`, `available_at?`, `published_at?`, `attempts`, `last_error?` | Persistencia atómica con la entidad origen; reintento con retroceso exponencial; nunca se borra para liberar recursos; `event_id` estable para deduplicación. |
| SimulationState (infraestructura) | `id int PK` (fila única), `enabled bool`, `status stopped|running`, `scenario_id? UUID`, `interval_ms int`, `updated_at` | Estado persistido del generador ficticio; al reiniciar se reconcilia a `stopped` sin borrar históricos. |

## Variables y unidades

El README no define instrumentación, variables, unidades ni rangos. No fijar nombres físicos como caudal, nivel o potencia ni umbrales como aprobados. `measurement_type` y `unit` proceden de catálogo de escenario aprobado; validar compatibilidad. Rangos se deben acordar con el integrante de simulación y reflejar en cada Scenario antes de ingerir. Rechazar NaN/Infinity; rango desconocido no equivale a anomalía cibernética.
