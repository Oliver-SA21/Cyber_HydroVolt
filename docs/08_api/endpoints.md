# Catálogo REST

Contrato propuesto; todas las rutas llevan prefijo `/api/v1`. `Auth` significa bearer JWT válido; roles indicados son **propuesta por aprobar** (no definidos en README): `admin`, `operator`, `analyst`, `viewer`. No hay registro público: alta inicial/gestión de usuarios corresponde a administrador hasta aprobar otro proceso. En todos los ejemplos de body se omiten campos opcionales no enviados. Los errores comunes se describen en `codigos_error.md`.

## Convenciones de request/response

JSON de entrada sigue el esquema de recurso en `modelos_datos.md`; respuestas individuales `{ "data": recurso }`; colecciones `{ "data": [recurso], "page": {"limit":50,"offset":0,"total":0} }`; creación HTTP 201; comandos HTTP 200/202 según sincronicidad. Parámetros no listados: ninguno. Restricciones compartidas: UUID, timestamps UTC, `limit` 1–100 predeterminado 50, `offset` ≥0. Errores: 400/401/403/404/409/422/429/500.

| ID / Nombre | Módulo | Método y ruta | Auth / roles propuestos | Propósito; parámetros | Entrada y respuesta exitosa | Validaciones, reglas, entidades; trazabilidad |
|---|---|---|---|---|---|---|
| AUTH-01 Iniciar sesión | auth | POST `/auth/token` | No | Emite JWT; sin parámetros | `username`, `password` strings requeridos. 200 `{"data":{"access_token":"<jwt>","token_type":"bearer","expires_in":1800}}` | Argon2; respuesta genérica para usuario/clave incorrectos; no registrar secreto. User. RF/RNF: pendiente de mapa. |
| AUTH-02 Usuario actual | auth | GET `/auth/me` | Auth, cualquier rol activo | Perfil/roles propios | Sin body. 200 `{"data":{"id":"uuid","username":"demo","display_name":"Demo","roles":["viewer"],"is_active":true}}` | No divulgar hash; User/Role. |
| USER-01 Listar usuarios | users | GET `/users` | Auth, admin propuesta | `limit`, `offset`, `sort` allowlist `created_at|username`, `order` `asc|desc` | Sin body. 200 colección de perfiles | No incluir hash; User/Role. |
| USER-02 Crear usuario | users | POST `/users` | Auth, admin propuesta | Alta administrativa | `username` 3–80 único; `password` 12–128; `display_name` 1–120; `roles` arreglo no vacío de nombres existentes. 201 usuario | Hash Argon2; roles allowlist; User/Role; no autoasignación privilegiada. |
| USER-03 Obtener usuario | users | GET `/users/{user_id}` | Auth admin; propio usuario solo si se aprueba | Ruta `user_id: UUID` | 200 perfil | User/Role; 404 no encontrado. |
| USER-04 Actualizar usuario | users | PATCH `/users/{user_id}` | Auth admin propuesta | Ruta UUID | Al menos uno: `display_name`, `is_active`, `roles`; tipos correspondientes | Transición auditada; último admin no desactivable (propuesta); User/Role. |
| DEV-01 Listar dispositivos | devices | GET `/devices` | Auth, todos | filtros `status`, `limit`, `offset` | 200 colección Device | `status` allowlist; Device. |
| DEV-02 Crear dispositivo | devices | POST `/devices` | Auth admin/operator propuesta | Alta simulada | `name` 1–120; `code` 1–64 único; `description?` ≤500; `status?` `active|inactive|maintenance` | No equivale a dispositivo real; Device. |
| DEV-03 Consultar dispositivo | devices | GET `/devices/{device_id}` | Auth, todos | UUID | 200 Device | Device; 404. |
| DEV-04 Modificar dispositivo | devices | PATCH `/devices/{device_id}` | Auth admin/operator | UUID | Al menos uno entre `name`,`description`,`status` | `status` enum; Device; auditado. |
| SEN-01 Listar sensores | sensors | GET `/sensors` | Auth, todos | `device_id?`, `status?`, `limit`, `offset` | 200 colección Sensor | Filtros UUID/enum; Sensor/Device. |
| SEN-02 Crear sensor | sensors | POST `/sensors` | Auth admin/operator | Alta sensor ficticio | `device_id` UUID, `name` 1–120, `code` 1–64, `measurement_type` string allowlist administrada, `unit` 1–24; `status?` | Device existe; código único por dispositivo; tipo/unidad compatibles. Variable y rango pendiente de aprobación. Sensor/Device. |
| SEN-03 Consultar sensor | sensors | GET `/sensors/{sensor_id}` | Auth, todos | UUID | 200 Sensor | Sensor/Device. |
| SEN-04 Modificar sensor | sensors | PATCH `/sensors/{sensor_id}` | Auth admin/operator | UUID | `name?`, `status?`; al menos uno | No cambiar tipo/unidad si hay lecturas, salvo migración explícita (propuesta). Sensor. |
| TEL-01 Ingestar lote | telemetry | POST `/telemetry/measurements:batch` | Auth admin/operator propuesta; simulador usa credencial de operador | Recepción de mediciones | `measurements`: 1–500 objetos `sensor_id:UUID`, `observed_at:date-time`, `value:number` finito, `unit:string`, `source_id:string` 1–128, `sequence?: integer ≥0`. 202 `{"data":{"accepted":1,"duplicates":0,"rejected":0,"measurement_ids":["uuid"]}}` | Unidad/tipo y sensor válido; `(sensor_id,source_id)` único; admitir parcial con detalle propuesto queda pendiente de decisión. Measurement; dispara análisis posterior, jamás control físico. |
| TEL-02 Consultar mediciones | telemetry | GET `/telemetry/measurements` | Auth, todos | `sensor_id?`, `device_id?`, `from?`, `to?`, `limit`,`offset`,`sort?` (`observed_at`), `order?` | 200 colección Measurement | UTC, `from < to`; filtro dispositivo resuelto por relación; Measurement/Sensor/Device. |
| TEL-03 Consultar medición | telemetry | GET `/telemetry/measurements/{measurement_id}` | Auth, todos | UUID | 200 Measurement | Measurement/Sensor; 404. |
| EVT-01 Registrar evento | events | POST `/events` | Auth admin/operator propuesta | Evento simulado/manual | `event_type` string ≤80; `occurred_at` date-time; `severity` `info|low|medium|high|critical`; `description` 1–2000; `source?` ≤128; `device_id?` UUID; `metadata?` objeto ≤16 KB | No aceptar instrucciones de control; referencias existentes; Event. |
| EVT-02 Consultar eventos | events | GET `/events` | Auth analyst/operator/admin propuesta; viewer lectura si aprueba | `from?`,`to?`,`severity?`,`event_type?`,`limit`,`offset` | 200 colección Event | Rango de fechas y allowlists; Event. |
| EVT-03 Consultar evento | events | GET `/events/{event_id}` | Auth, todos | UUID | 200 Event | Event; 404. |
| ANO-01 Listar anomalías | anomalies | GET `/anomalies` | Auth, todos | `sensor_id?`,`status?`,`from?`,`to?`,`limit`,`offset` | 200 colección Anomaly | Umbral no expuesto como verdad universal; Anomaly/Measurement. |
| ANO-02 Consultar anomalía | anomalies | GET `/anomalies/{anomaly_id}` | Auth, todos | UUID | 200 Anomaly | Anomaly/Measurement; 404. |
| ALT-01 Listar alertas | alerts | GET `/alerts` | Auth, todos | `status?`,`severity?`,`from?`,`to?`,`limit`,`offset` | 200 colección Alert | filtros enums; Alert/Event/Anomaly. |
| ALT-02 Consultar alerta | alerts | GET `/alerts/{alert_id}` | Auth, todos | UUID | 200 Alert | Alert; 404. |
| ALT-03 Cambiar estado | alerts | PATCH `/alerts/{alert_id}` | Auth analyst/operator/admin propuesta | UUID | `status` requerido `acknowledged|resolved|dismissed`; `resolution_note?` 1–1000 | Transición permitida, actor/timestamp auditados; no borrar; Alert/User. |
| REP-01 Generar reporte | reports | POST `/reports` | Auth analyst/operator/admin propuesta | Crea tarea de reporte | `report_type` `telemetry|events|anomalies|alerts`; `from`,`to` date-time; `filters?` objeto ≤8 KB; `format?` `json` (MVP) | Rango válido, límites de extracción; 202 `{"data":{"id":"uuid","status":"queued","report_type":"events","created_at":"..."}}`; Report. |
| REP-02 Listar reportes | reports | GET `/reports` | Auth, propios; admin todos propuesto | `status?`,`limit`,`offset` | 200 colección Report | Scope por usuario salvo admin; Report/User. |
| REP-03 Consultar reporte | reports | GET `/reports/{report_id}` | Auth propietario/admin propuesta | UUID | 200 Report | Control de propiedad; Report. |
| REP-04 Descargar resultado | reports | GET `/reports/{report_id}/content` | Auth propietario/admin propuesta | UUID | 200 JSON reportado `{"data":{...}}` | 409 mientras no complete; tamaño limitado; Report. |
| SIM-01 Obtener estado | simulation | GET `/simulation` | Auth, todos | Ninguno | 200 `{"data":{"enabled":false,"status":"stopped","scenario_id":null,"updated_at":"..."}}` | No implica actuadores; estado persistido o configuración documentada. Scenario si se aprueba. |
| SIM-02 Iniciar simulación | simulation | POST `/simulation/start` | Auth admin/operator propuesta | Inicia escenario local | `scenario_id?` UUID; `interval_ms?` entero 1000–60000, default aprobado pendiente | Única ejecución activa; solo generador ficticio; 202 estado. Scenario/User. |
| SIM-03 Detener simulación | simulation | POST `/simulation/stop` | Auth admin/operator propuesta | Detiene generación | Sin body. 200 estado stopped | Idempotente; no borra históricos. Scenario/User. |

## Trazabilidad

Cada fila se vinculará a RF/RNF concretos al recibir los documentos fuente. Ninguna asociación se infiere por numeración. Los módulos `simulation` son propuesta derivada de “simulación” en README y quedan sujetos a que RF justifique comandos dedicados.
