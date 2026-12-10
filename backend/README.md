# Cyber-HydroVolt backend

Implementación de referencia del contrato REST + WebSocket de
[`docs/08_api`](../docs/08_api/README.md). Es un prototipo académico con datos
simulados: no se conecta a PLC, SCADA ni instalaciones reales.

## Requisitos

- Python 3.13.
- PostgreSQL como fuente principal.
- MongoDB es opcional y complementario; sin `CHV_MONGODB_URI` y `pymongo` la API funciona sólo con PostgreSQL.
- Node.js sólo para los visores de contrato, no para la API.

## Instalación

Desde la raíz del repositorio:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
# Opcional, sólo con un servidor MongoDB disponible:
# .venv\Scripts\python.exe -m pip install -r backend/requirements-mongodb.txt
```

## Configuración

Variables de entorno con prefijo `CHV_` (también se admite un archivo `.env`):

| Variable | Predeterminado | Uso |
|---|---|---|
| `CHV_DATABASE_URL` | `postgresql+psycopg://localhost:5432/cyber_hydrovolt` | Conexión SQLAlchemy/Psycopg 3. El valor por defecto no incluye usuario ni contraseña (RNF-06); sin usuario, psycopg usa la cuenta del sistema operativo |
| `CHV_JWT_SECRET` | vacío | Firma JWT. Si está vacío se genera un secreto efímero por proceso y los tokens dejan de valer al reiniciar |
| `CHV_ACCESS_TOKEN_MINUTES` | `30` | Vida del access token |
| `CHV_COOKIE_SECURE` | `false` | Debe ser `true` con HTTPS fuera de localhost |
| `CHV_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080` | Orígenes permitidos, separados por coma |
| `CHV_AUTO_CREATE_TABLES` | `false` | Crear tablas al arrancar. Alembic es el gestor autoritativo; usar `true` sólo en pruebas o bases locales desechables |
| `CHV_SEED_ADMIN_USERNAME` | vacío | Alta idempotente del administrador local |
| `CHV_SEED_ADMIN_PASSWORD` | vacío | Contraseña del administrador; no se registra en logs |
| `CHV_SEED_DEMO_CATALOG` | `true` | Crea un dispositivo y tres sensores ficticios si no existen |
| `CHV_SEED_EMITTER_CODE` | vacío | Código del emisor técnico sembrado; junto con la clave habilita la ingesta por bot |
| `CHV_SEED_EMITTER_KEY` | vacío | Secreto del emisor; se guarda con Argon2 y no se registra en logs |
| `CHV_SEED_EMITTER_NAME` | `Emisor técnico local` | Nombre visible del emisor sembrado |
| `CHV_OUTBOX_PUBLISHER_ENABLED` | `true` | Publica el outbox por WebSocket |
| `CHV_OUTBOX_POLL_SECONDS` | `0.5` | Intervalo de sondeo del publicador |
| `CHV_OUTBOX_BATCH_SIZE` | `100` | Filas máximas por ciclo |
| `CHV_OUTBOX_MAX_BACKOFF_SECONDS` | `60` | Tope del retroceso exponencial de reintentos |
| `CHV_REPORT_WORKER_ENABLED` | `true` | Procesa la cola de reportes en proceso |
| `CHV_REPORT_POLL_SECONDS` | `2` | Intervalo del trabajador de reportes |
| `CHV_MONGODB_URI` | vacío | URI de MongoDB; vacío mantiene el almacén documental deshabilitado |
| `CHV_MONGODB_DATABASE` | `cyber_hydrovolt` | Base documental |
| `CHV_MONGODB_ANALYSIS_COLLECTION` | `analysis_contexts` | Colección de contexto de anomalías |
| `CHV_ANOMALY_SCORE_THRESHOLD` | `3.5` | Umbral provisional del detector robusto |
| `CHV_ANOMALY_MIN_SAMPLES` | `5` | Mínimo de mediciones históricas antes de evaluar |

No hay credenciales en el repositorio. Ejemplo sólo para desarrollo local:

```powershell
$env:CHV_DATABASE_URL = 'postgresql+psycopg://<usuario>:<contraseña>@localhost:5432/cyber_hydrovolt'
$env:CHV_JWT_SECRET = '<cadena aleatoria larga fuera del repositorio>'
$env:CHV_SEED_ADMIN_USERNAME = 'admin'
$env:CHV_SEED_ADMIN_PASSWORD = '<contraseña local>'
```

## Base de datos y migraciones

Con PostgreSQL disponible:

```powershell
.venv\Scripts\alembic.exe -c alembic.ini upgrade head
```

`CHV_AUTO_CREATE_TABLES=false` evita que la aplicación cree tablas fuera de Alembic.
Hay cuatro revisiones: `3fbe13d0efed` (esquema inicial del API), `7c2d4f6a9b10`
(restricciones, emisores técnicos y columnas de reintento del outbox), `b5e7c1a94d20`
(tabla `revoked_tokens`, que el ORM declara y la autenticación consulta en cada petición) y
`d41a7e9c3b58` (integridad del modelo: sustitución de sensores, unicidad de anomalías por
módulo/versión, roles no vacíos y protecciones de solo inserción). Se comprobaron las
cabeceras (`alembic heads`, una sola) y el SQL de `upgrade head` en modo offline; la migración
se aplicó, revirtió y volvió a aplicar en **PostgreSQL 18.6** temporal, con `alembic check` sin
diferencias. Tampoco se ejecuta completo sobre SQLite porque `ALTER TABLE ... ADD CONSTRAINT`
requiere modo batch; las pruebas crean el esquema con `Base.metadata.create_all`, y
`test_migrations_consistency.py` comprueba de forma estática que toda tabla del ORM esté
creada por una migración. La migración alinea el ORM del API (14 tablas); el modelo físico de
45 tablas queda archivado y no es fuente de esquema (decisión 18 resuelta en
`docs/09_database/modelo_definitivo.md`). Si la base ya contiene datos,
validar los valores de `status`, `severity`, `quality`, etc. antes de aplicarla: las
restricciones nuevas rechazan valores fuera de las listas documentadas.

## MongoDB opcional

Con `CHV_MONGODB_URI` configurado y `pymongo` instalado, el análisis escribe un documento
`analysis_contexts` por anomalía, con referencias a `anomaly_id`, `measurement_id`,
`sensor_id` y `device_id`. Es complementario: un fallo de MongoDB no revierte la anomalía
ni la alerta ya confirmadas en PostgreSQL. La colección se define con validador `$jsonSchema` y un
`collMod` solo se aplica si los documentos existentes cumplen el esquema. Validado contra
**MongoDB 7.0.16** temporal; sin URI o sin controlador permanece deshabilitado y la API no
cae a MongoDB para datos relacionales.

## Telemetría: validación individual y spool local

`POST /api/v1/telemetry/measurements:batch` valida **cada registro por separado**. Un registro
inválido no impide procesar los demás; sólo un sobre inválido (lista vacía, más de 500
elementos, JSON ilegible) devuelve `422`. Cada registro cae en exactamente un grupo:

| Grupo (contador) | Significado | HTTP |
|---|---|---|
| `accepted` / `measurement_ids` | Confirmado en PostgreSQL (único estado "guardado") | 202 |
| `pending` / `pending_items` | Válido, conservado en el spool local, **todavía no** en PostgreSQL | 202 |
| `duplicates` / `duplicate_items` | Repetido en el lote o ya almacenado; se omite sin modificar el original | 202 |
| `rejected` / `rejections` | Inválido, con `index`, `code` y `reason`; nunca se almacena | 202 |
| `not_stored` / `unstored_items` | Válido pero no cabe/no se pudo escribir ni en PostgreSQL ni en el spool | 503 + `Retry-After` |

Un lote totalmente inválido también devuelve 202 con `accepted: 0`: hay que leer los contadores.
Reintentar un lote es seguro porque la ingestión es idempotente por `(sensor_id, source_id)`.
Un valor fuera del rango operativo **no** se rechaza: se guarda y lo evalúa el detector.
Códigos por registro: `INVALID_RECORD` (esquema, tipo, número finito, campos extra),
`UNKNOWN_SENSOR`, `INACTIVE_SENSOR`, `UNIT_MISMATCH`, `SOURCE_PREFIX_FORBIDDEN` (el emisor
técnico sólo puede usar `<code>:`), `STORAGE_REJECTED` (PostgreSQL rechazó ese registro por una
causa propia del dato), `DUPLICATE_IN_BATCH`, `DUPLICATE_STORED`, `SPOOL_FULL`,
`SPOOL_UNAVAILABLE`, `SPOOL_DISABLED`.

### Spool JSONL

Cuando PostgreSQL falla por conectividad (conexión rechazada o perdida, tiempo de espera del
pool, commit sin confirmar) mientras se procesa un lote, los registros válidos se guardan en
`CHV_TELEMETRY_SPOOL_DIR` y se informan como `pending`. No es una base de datos: no se consulta
ni sustituye a PostgreSQL, y el **outbox** sigue siendo un mecanismo distinto (publica eventos de
operaciones ya confirmadas; no se modificó).

- Un archivo `pending-<fecha>-<id>.jsonl` por lote (como máximo 500 líneas). Cada línea lleva
  versión, id, intentos, `catalog_checked`, el registro y un SHA-256 del registro para detectar
  líneas truncadas o alteradas. Se hace `flush` y `fsync` antes de responder `pending`.
- Si la base estaba caída antes de poder consultar el catálogo, la comprobación de sensor
  existente/activo/unidad se **difiere** a la recuperación (`catalog_checked: false`); lo que no
  la supere se mueve a cuarentena con su motivo.
- Recuperación: al arrancar (tras sembrar datos) y cada `CHV_TELEMETRY_SPOOL_REPLAY_SECONDS`.
  Usa el mismo código de persistencia que la API (misma idempotencia, outbox y análisis
  posterior al commit). Un registro sale del spool **sólo después** de que PostgreSQL confirme
  la inserción o confirme que ya existía; si el proceso muere entre ambos pasos, la siguiente
  pasada lo encuentra como duplicado y lo retira, sin duplicar filas. Si PostgreSQL sigue caído
  la recuperación se detiene sin tocar los archivos.
- Cuarentena (`<dir>/quarantine/`): `corrupt-AAAAMMDD.jsonl` (líneas dañadas, texto original
  preservado), `rejected-AAAAMMDD.jsonl` (rechazados en la recuperación) y `failed-AAAAMMDD.jsonl`
  (agotaron `CHV_TELEMETRY_SPOOL_MAX_ATTEMPTS`). Un archivo ilegible (permisos, E/S) se deja en
  su sitio, se registra una vez y no detiene los demás.
- Crecimiento: se rechazan registros nuevos con `SPOOL_FULL` si se superaría cualquiera de los
  límites siguientes, sin descartar lo ya guardado; se escribe un error en el log al alcanzar
  el límite. La cuarentena tiene su propio tope (10 % de `MAX_BYTES`, mínimo 1 MiB); superado,
  sólo se registra en el log.

| Variable | Defecto | Uso |
|---|---|---|
| `CHV_TELEMETRY_SPOOL_ENABLED` | `true` | `false` desactiva el spool: una caída de PostgreSQL devuelve 503 `SERVICE_UNAVAILABLE` como antes |
| `CHV_TELEMETRY_SPOOL_WORKER_ENABLED` | `true` | Activa la recuperación periódica (la de arranque siempre se intenta) |
| `CHV_TELEMETRY_SPOOL_DIR` | `.chv-spool` | Directorio (se crea al primer uso; ignorado por Git) |
| `CHV_TELEMETRY_SPOOL_REPLAY_SECONDS` | `5.0` | Periodo de la recuperación |
| `CHV_TELEMETRY_SPOOL_MAX_ATTEMPTS` | `10` | Intentos por registro rechazado por PostgreSQL por causa propia del dato antes de cuarentena |
| `CHV_TELEMETRY_SPOOL_LOG_REJECTED` | `true` | Registra en el log los descartes de la recuperación (sin valores, sólo ids y motivo) |
| `CHV_TELEMETRY_SPOOL_MAX_BYTES` | `67108864` | Tamaño máximo de los segmentos pendientes |
| `CHV_TELEMETRY_SPOOL_MAX_RECORDS` | `100000` | Registros pendientes máximos |
| `CHV_TELEMETRY_SPOOL_MIN_FREE_BYTES` | `67108864` | Espacio libre mínimo en disco que debe quedar tras escribir |

Limitaciones: (1) la autenticación del endpoint también consulta PostgreSQL, así que con la
base totalmente caída la solicitud falla con 503 antes de llegar a la ingestión; el spool cubre
lo que falla después de autenticar (decisión 22); (2) se asume un único proceso de API por
directorio; (3) el simulador interno no usa el spool; (4) un cliente que reintente un registro
`pending` produce una segunda línea que la recuperación descarta como duplicado.

## Ejecución

```powershell
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

- OpenAPI generado: <http://localhost:8000/openapi.json>
- Swagger UI del backend: <http://localhost:8000/docs>
- WebSocket: `ws://localhost:8000/api/v1/ws` (cookie `session` o `Authorization: Bearer`).
- Visores de contrato: ver [`docs/08_api/README.md`](../docs/08_api/README.md).

## Pruebas

```powershell
.venv\Scripts\python.exe -m pytest backend/tests -q
```

Las pruebas usan SQLite en memoria, un administrador y un emisor técnico sembrados, y el catálogo ficticio.
Cubren autenticación (incluido logout AUTH-03 y revocación de sesiones), usuarios, roles
aprobados, catálogo, telemetría idempotente incluso con duplicados dentro del mismo lote,
validación individual por registro, spool local (caída de PostgreSQL simulada con mocks,
recuperación, reinicio, líneas dañadas, límites y permisos), emisores técnicos, eventos,
detector y alertas, observaciones, historial de estados, reportes JSON/CSV, recuperación
de reportes, simulación, reconciliación tras reinicio, reintentos del outbox con
`event_id` estable, MongoDB deshabilitado y consistencia entre los contratos y las
rutas implementadas. Las pruebas funcionales habituales usan SQLite en memoria; las
pruebas de integración con servidores PostgreSQL y MongoDB requieren configuración
explícita y entornos de prueba desechables.

## Alcance implementado y pendientes

- REST bajo `/api/v1` y WebSocket en `/api/v1/ws`.
- JWT por `Authorization: Bearer` y cookie HttpOnly `session`; Argon2id para contraseñas.
- Roles aprobados `admin`, `admin_tic` y `operator`; `analyst` y `viewer` retirados. La
  matriz de permisos de `admin_tic` sigue pendiente: hoy sólo tiene lectura y nunca se
  promueve a `admin`.
- Emisores técnicos independientes (`TechnicalEmitter`) con `X-Emitter-Token` y scope
  `telemetry:write`; no reciben JWT ni rol y no tienen endpoint individual de administración.
- Detector robusto mediana/MAD con umbral provisional; no es un umbral físico aprobado ni
  demuestra un ataque. Scikit-learn está instalado como parte del stack previsto, pero el
  detector actual usa NumPy/Pandas; la calibración y el modelo con Scikit-learn siguen
  pendientes.
- Reportes JSON y CSV con trabajador en proceso y recuperación de tareas `running` tras
  reinicio. PDF sigue pendiente y fuera del contrato actual.
- Outbox transaccional con reintentos y retroceso exponencial; `event_id` estable y
  recuperación de pendientes tras reinicio. No hay broker externo; un despliegue
  multiproceso requeriría coordinación adicional.
- MongoDB es complementario y opcional. Se ejecutaron pruebas de integración contra un
  servidor MongoDB 7.0.16 temporal, incluyendo validador, `collMod`, documentos compatibles
  e incompatibles e índices. Esto no valida la instancia MongoDB propia del proyecto ni
  una configuración de producción.
- No hay mecanismo de refresh token. Los access JWT sí admiten revocación anticipada mediante
  `revoked_tokens`; la autenticación REST y los comandos WebSocket comprueban esa tabla.
  `POST /api/v1/auth/logout` (AUTH-03) revoca únicamente la sesión que autenticó la petición,
  sin invalidar sesiones independientes del mismo usuario.
- Sin límite de tasa, bloqueo por intentos fallidos ni auditoría completa de accesos.
- Decisiones H1 (transporte de credenciales WS), H5, H6, H9 y H12 siguen sin aprobarse.
- RF-33 no se declara cumplido. Aunque MongoDB cuenta con validación técnica en un servidor
  temporal, siguen pendientes la definición funcional de `evidencias` y de `documentos
  de estructura flexible`, así como la confirmación de su alcance dentro del requisito.
- Las migraciones y pruebas de integración PostgreSQL se ejecutaron contra PostgreSQL 18.6
  temporal; esto no significa que se haya validado ni modificado la base de datos propia del
  proyecto. También siguen pendientes la matriz de permisos, los umbrales físicos y la
  validación de las instancias de base de datos que se usarán en el entorno del proyecto.
