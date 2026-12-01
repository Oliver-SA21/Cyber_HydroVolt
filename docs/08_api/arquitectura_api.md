# Arquitectura híbrida

## Alcance y límites

Una aplicación FastAPI sobre Uvicorn expone REST versionado en `/api/v1` y WebSocket bajo `/api/v1/ws`. Ambos adaptadores invocan los mismos servicios de dominio, esquemas Pydantic, autorización y sesión SQLAlchemy/Psycopg 3 sobre PostgreSQL. Alembic administra cambios de esquema. Python 3.13 es el runtime previsto; Pandas/NumPy preparan series y el detector implementado calcula una puntuación robusta con mediana y MAD. Scikit-learn figura en el stack previsto, pero el código actual no lo usa. React consume REST con Axios y WebSocket nativo. JWT con python-jose y contraseñas Argon2.

PostgreSQL es la fuente principal y única fuente de verdad relacional. MongoDB es un almacenamiento documental **complementario y opcional**: conserva el contexto variable de una anomalía (estadísticas de ventana y referencias a los identificadores relacionales) sin duplicar telemetría, eventos, alertas ni resultados de modelos. Si `CHV_MONGODB_URI` está vacío o falta `pymongo`, el almacén documental queda deshabilitado y la API opera sólo con PostgreSQL; ninguna consulta relacional cae a MongoDB. Redis, TensorFlow y Docker no forman parte del MVP. La simulación representa una instalación ficticia y no se conecta ni controla PLC, SCADA o equipos físicos. **La integración con un servidor MongoDB real no se ha validado en este entorno** (no hay servidor ni controlador instalados); la interfaz existe y está probada sólo en su modo deshabilitado.

## Límites de transporte

REST es la interfaz autoritativa para comandos, validación sincrónica, consultas, paginación e historial. WebSocket lleva notificaciones de datos persistidos y mensajes de suscripción; no reemplaza consultas ni acepta mutaciones de dominio. La ingestión puede ser REST (`POST /telemetry/measurements:batch`) y originar exactamente los mismos servicios/eventos de dominio que la fuente simulador. Evitar lógica divergente mediante servicios compartidos.

## Persistencia antes de publicación

Cada operación de dominio valida y persiste en una transacción PostgreSQL. Las notificaciones se encolan en una tabla outbox dentro de esa misma transacción; un publicador interno consulta filas confirmadas y las envía a conexiones autorizadas. La fila se marca como despachada sólo después del envío. Un fallo de envío incrementa `attempts`, registra `last_error` y fija `available_at` con retroceso exponencial acotado (1, 2, 4… hasta 60 s por omisión); la fila **no se elimina** y se reintenta tras un reinicio. En PostgreSQL la lectura usa `FOR UPDATE SKIP LOCKED` para evitar que dos publicadores despachen la misma fila. Esto impide emitir antes del commit y permite recuperar trabajo pendiente; consumidores deduplican por el `event_id` estable, que es el identificador de la fila de outbox. Para escala MVP no se introduce broker externo. La publicación es al menos una vez, por lo que los clientes deben deduplicar.

## Spool local de telemetría

Si PostgreSQL no está disponible mientras se procesa un lote, los registros **válidos** que no se pudieron confirmar se conservan en archivos JSONL locales (`CHV_TELEMETRY_SPOOL_DIR`, por defecto `.chv-spool`). No es una base de datos ni reemplaza a PostgreSQL: la API informa esos registros como `pending`, nunca como persistidos. La recuperación corre al arrancar y cada `CHV_TELEMETRY_SPOOL_REPLAY_SECONDS` segundos; reutiliza la persistencia idempotente por `(sensor_id, source_id)` y retira un registro del spool sólo después de que PostgreSQL lo confirme (o confirme que ya existía). Los registros dañados o rechazados en la recuperación pasan a un directorio de cuarentena y no detienen el resto. Es un mecanismo distinto del outbox, que sigue publicando eventos de operaciones ya confirmadas. Detalle y límites en `backend/README.md`.

## Almacenamiento documental complementario

Cuando MongoDB está configurado, tras confirmar la anomalía y la alerta en PostgreSQL se escribe un documento `analysis_contexts` con `schema_version`, `anomaly_id`, `measurement_id`, `sensor_id`, `device_id`, detector, versión del modelo, puntuación, marcas de tiempo y estadísticas de la ventana. El documento **referencia** filas relacionales y no las sustituye ni las duplica. La escritura es de mejor esfuerzo: si MongoDB falla, la anomalía y la alerta ya confirmadas permanecen y el error sólo se registra. Los índices previstos son único por `anomaly_id` y compuesto por `sensor_id` y `detected_at` descendente. Esta integración requiere validación contra un servidor real antes de declararse operativa.

## Continuidad tras reinicio

El estado de simulación se persiste en `simulation_state`; al arrancar, cualquier estado `running` sin tarea viva se reconcilia a `stopped` mediante outbox, sin borrar mediciones históricas. Los reportes que quedaron en `running` se devuelven a `queued` y un trabajador interno los procesa; un reporte interrumpido se regenera, no se descarta. El outbox conserva los mensajes pendientes y los reintenta. Ninguna de estas recuperaciones elimina mediciones, evidencias ni operaciones pendientes para liberar recursos.

## Flujos

1. Simulador → mediciones sintéticas → ingestión compartida → validación de sensor/tipo/tiempo/rango → PostgreSQL → análisis → outbox → WebSocket → React.
2. Mediciones persistidas → preprocesamiento Pandas/NumPy → detector mediana/MAD → evaluación → anomalía persistida → regla propuesta genera alerta → publicación por outbox.
3. Evento o detección → política de correlación → alerta persistida → consulta REST y notificación. Una anomalía estadística no demuestra un ciberataque; la interpretación requiere revisión humana.

## Convenciones

UUID en recursos; UTC ISO 8601 RFC 3339 con sufijo `Z`; JSON `snake_case`; cantidades físicas separadas en `value` y `unit`; errores `application/json`; paginación por `limit`/`offset`; ordenamiento allowlist; filtros tipados; respuestas y reglas en `contratos_json.md`. Versionar cambios incompatibles en `/api/v2`. No se prometen garantías operacionales de infraestructura industrial real.
