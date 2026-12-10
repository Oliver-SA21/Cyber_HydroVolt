# Integración frontend ↔ API

Estado de la integración del frontend React con la API FastAPI. No sustituye
al contrato canónico (`docs/08_api/openapi.yaml`) ni a la matriz de
trazabilidad de requisitos. La auditoría funcional completa está en
`docs/08_api/auditoria_frontend.md`.

## Endpoints consumidos por el frontend

| Operación | Método y ruta | Uso en el frontend | Estado |
| --------- | ------------- | ------------------ | ------ |
| AUTH-01 | `POST /api/v1/auth/token` | Inicio de sesión (`src/pages/login/Login.jsx`) | Conectado |
| AUTH-02 | `GET /api/v1/auth/me` | Perfil, roles y restauración de sesión (`AuthContext`) | Conectado |
| USER-01 | `GET /api/v1/users` | Tabla de Usuarios y roles | Conectado (sólo `admin`) |
| USER-02 | `POST /api/v1/users` | Alta de usuario desde la interfaz | Conectado (sólo `admin`) |
| DEV-01 | `GET /api/v1/devices` | Ubicación de sensores en Estado de sensores | Conectado (lectura) |
| SEN-01 | `GET /api/v1/sensors` | Catálogo de sensores | Conectado (lectura) |
| TEL-02 | `GET /api/v1/telemetry/measurements` | Última medición por sensor y listado reciente | Conectado (lectura) |
| ALT-01 | `GET /api/v1/alerts` | Tabla del Centro de alertas | Conectado (lectura) |
| ALT-02 | `GET /api/v1/alerts/{id}` | Reservado para refrescar una alerta | Contrato verificado, sin uso directo |
| ALT-03 | `PATCH /api/v1/alerts/{id}` | Reconocer, cerrar o reabrir una alerta real | Conectado (`admin`/`operator`) |
| ALT-04 | `GET /api/v1/alerts/{id}/observations` | Observaciones del detalle | Conectado (lectura) |
| ALT-05 | `POST /api/v1/alerts/{id}/observations` | Nueva observación | Conectado (`admin`/`operator`) |
| ALT-06 | `GET /api/v1/alerts/{id}/status-history` | Línea de tiempo real | Conectado (lectura) |
| EVT-03 | `GET /api/v1/events/{id}` | Evento de origen de una alerta | Conectado cuando existe `source_event_id` |
| ANO-02 | `GET /api/v1/anomalies/{id}` | Anomalía de origen de una alerta | Conectado cuando existe `source_anomaly_id` |

Las operaciones de dispositivos, sensores, telemetría, eventos, anomalías,
reportes y simulación que no aparecen en la tabla no se consumen todavía desde
la interfaz. El detalle está en la auditoría.

## Configuración

- URL base: `VITE_API_BASE_URL`, por defecto
  `http://localhost:8000/api/v1` (`frontend/src/api/client.js`).
- CORS del backend: ya admite `http://localhost:5173` y
  `http://127.0.0.1:5173` (`backend/config.py`).
- Token: JWT en `sessionStorage`; el backend también emite una cookie
  HttpOnly. Al recargar la pestaña se valida el token con `GET /auth/me`.
- Errores: se normaliza la envoltura
  `{"error": {"code", "message", "details", "request_id"}}`.

## Roles

| Rol del backend | Rol de la interfaz | Observación |
| --------------- | ------------------ | ----------- |
| `admin` | `ADMIN` | Único rol con acceso a Usuarios y roles. |
| `admin_tic` | `ANALISTA` | Sólo lectura; la matriz detallada sigue pendiente en el backend. |
| `operator` | `OPERADOR` | Perfil operativo; puede reconocer y cerrar alertas. |

La pantalla de Usuarios y roles sólo se muestra a `ADMIN`. El botón se oculta
para el resto y el backend responde `403 FORBIDDEN` si se intenta consultar.

## Datos simulados y datos reales

- **Real**: autenticación, usuarios, catálogo de dispositivos y sensores,
  última telemetría, alertas de la API, observaciones e historial de estados.
- **Simulado**: Dashboard completo, métricas y umbrales de Monitoreo,
  ciberseguridad (salvo Usuarios y roles), módulo de IA, reglas de
  notificación, alta manual de alertas y Reportes.
- Las alertas creadas por el módulo local de IA se muestran con la etiqueta
  «Simulación» para no confundirlas con las alertas de la API.

## Pendientes conocidos

- El backend no expone un endpoint de logout/revocación; el cierre de sesión
  descarta el token local y la cookie caduca con el JWT.
- `UserOut` no incluye `last_login_at`; la tabla muestra `created_at` como
  fecha de creación.
- `admin_tic` no tiene matriz de permisos detallada; se representa como
  `ANALISTA`.
- La API no crea alertas manualmente ni expone tipo, componente, responsable o
  clasificación de IA para una alerta.
- Reportes sigue simulado por la diferencia entre PDF/Excel y el contrato
  `json`/`csv`.
- Las pruebas de base de datos se ejecutaron contra PostgreSQL 18.6 y MongoDB 7.0.16 temporales; el frontend no se probó contra esas instancias.
