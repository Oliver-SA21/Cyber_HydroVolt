# Cyber-HydroVolt backend

Implementación de referencia del contrato REST + WebSocket de
[`docs/08_api`](../docs/08_api/README.md). Es un prototipo académico con datos
simulados: no se conecta a PLC, SCADA ni instalaciones reales.

## Requisitos

- Python 3.13.
- PostgreSQL (única base de datos implementada).
- Node.js sólo para los visores de contrato, no para la API.

## Instalación

Desde la raíz del repositorio:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

## Configuración

Variables de entorno con prefijo `CHV_` (también se admite un archivo `.env`):

| Variable | Predeterminado | Uso |
|---|---|---|
| `CHV_DATABASE_URL` | `postgresql+psycopg://cyber_hydrovolt:cyber_hydrovolt@localhost:5432/cyber_hydrovolt` | Conexión SQLAlchemy/Psycopg 3 |
| `CHV_JWT_SECRET` | vacío | Firma JWT. Si está vacío se genera un secreto efímero por proceso y los tokens dejan de valer al reiniciar |
| `CHV_ACCESS_TOKEN_MINUTES` | `30` | Vida del access token |
| `CHV_COOKIE_SECURE` | `false` | Debe ser `true` con HTTPS fuera de localhost |
| `CHV_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080` | Orígenes permitidos, separados por coma |
| `CHV_AUTO_CREATE_TABLES` | `true` | Crear tablas al arrancar. En un entorno migrado usar `false` y Alembic |
| `CHV_SEED_ADMIN_USERNAME` | vacío | Alta idempotente del administrador local |
| `CHV_SEED_ADMIN_PASSWORD` | vacío | Contraseña del administrador; no se registra en logs |
| `CHV_SEED_DEMO_CATALOG` | `true` | Crea un dispositivo y tres sensores ficticios si no existen |
| `CHV_OUTBOX_PUBLISHER_ENABLED` | `true` | Publica el outbox por WebSocket |
| `CHV_ANOMALY_SCORE_THRESHOLD` | `3.5` | Umbral provisional del detector robusto |
| `CHV_ANOMALY_MIN_SAMPLES` | `5` | Mínimo de mediciones históricas antes de evaluar |

No hay credenciales en el repositorio. Ejemplo sólo para desarrollo local:

```powershell
$env:CHV_DATABASE_URL = 'postgresql+psycopg://cyber_hydrovolt:cyber_hydrovolt@localhost:5432/cyber_hydrovolt'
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
La revisión inicial se validó sobre SQLite en memoria (pruebas) y con
`alembic upgrade head`, `alembic check` y `alembic downgrade base`; **no se validó
contra un servidor PostgreSQL real en este entorno**.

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

Las pruebas usan SQLite en memoria, un administrador sembrado y el catálogo ficticio.
Cubren autenticación, usuarios, catálogo, telemetría idempotente, eventos, detector y
alertas, observaciones, historial de estados, reportes JSON/CSV, simulación, WebSocket y
consistencia entre los contratos y las rutas implementadas.

## Alcance implementado y pendientes

- REST bajo `/api/v1` y WebSocket en `/api/v1/ws`.
- JWT por `Authorization: Bearer` y cookie HttpOnly `session`; Argon2id para contraseñas.
- Roles `admin`, `operator`, `analyst`, `viewer` como **propuesta provisional**; la matriz
  formal de permisos sigue pendiente.
- Detector robusto mediana/MAD con umbral provisional; no es un umbral físico aprobado ni
  demuestra un ataque. Scikit-learn está instalado como parte del stack previsto, pero el
  detector actual usa NumPy/Pandas; la calibración y el modelo con Scikit-learn siguen
  pendientes.
- Reportes JSON y CSV. PDF sigue pendiente y fuera del contrato actual.
- Outbox transaccional en base de datos y publicador WebSocket en proceso. No hay broker
  externo; un despliegue multiproceso requeriría coordinación adicional.
- Sin refresh token ni revocación anticipada de JWT.
- Sin límite de tasa, bloqueo por intentos fallidos ni auditoría completa de accesos.
- Decisiones H1 (transporte de credenciales WS), H5, H6, H9 y H12 siguen sin aprobarse.
- RF-33 no se declara cumplido; PostgreSQL es la única base implementada.
- La validación PostgreSQL, la matriz de permisos y los umbrales físicos requieren un
  entorno y una revisión que este repositorio no proporciona.
