# Contratos JSON compartidos

Codificación UTF-8, `application/json`, nombres `snake_case`, UUID textual, números JSON finitos, fechas RFC 3339 UTC (`Z`). Campos desconocidos se rechazan en comandos para evitar typos; metadatos están limitados y no admiten secretos. Modelos completos de entidades y atributos están en `modelos_datos.md`.

## Envolturas

Objeto: `{"data":{"id":"00000000-0000-4000-8000-000000000001"}}`.

Lista: `{"data":[],"page":{"limit":50,"offset":0,"total":0}}`.

Error: `{"error":{"code":"VALIDATION_ERROR","message":"La solicitud no es válida.","details":[{"field":"value","issue":"Debe ser un número finito."}],"request_id":"uuid"}}`.

## Ejemplo de lote

`{"measurements":[{"sensor_id":"00000000-0000-4000-8000-000000000001","observed_at":"2026-01-01T00:00:00Z","value":12.4,"unit":"m3/s","source_id":"sim-1:42","sequence":42}]}`

Éxito `202`: `{"data":{"accepted":1,"pending":0,"duplicates":0,"rejected":0,"not_stored":0,"measurement_ids":["00000000-0000-4000-8000-000000000002"],"rejections":[],"duplicate_items":[],"pending_items":[],"unstored_items":[]}}`. Idempotencia por sensor+source_id, incluso entre solicitudes concurrentes y duplicados dentro del mismo lote. La validación es **individual**: cada registro cae en exactamente un grupo —`accepted` (confirmado en PostgreSQL), `pending` (válido, conservado en el spool local y todavía NO persistido), `duplicates` (omitido), `rejected` (inválido, con `index`, `code` y `reason` en `rejections`) o `not_stored` (válido pero sin lugar donde conservarlo; HTTP `503` con `Retry-After`, reintentar es seguro)—. Un registro inválido no impide procesar los demás y un lote totalmente inválido también devuelve `202` con `accepted: 0`: el cliente debe leer los contadores. Sólo un sobre inválido (lista vacía, más de 500 elementos, JSON ilegible) devuelve `422`. `measurement_ids` contiene únicamente mediciones confirmadas en PostgreSQL. Códigos por registro: `INVALID_RECORD`, `UNKNOWN_SENSOR`, `INACTIVE_SENSOR`, `UNIT_MISMATCH`, `SOURCE_PREFIX_FORBIDDEN`, `STORAGE_REJECTED`, `DUPLICATE_IN_BATCH`, `DUPLICATE_STORED`, `SPOOL_FULL`, `SPOOL_UNAVAILABLE`, `SPOOL_DISABLED`. Un emisor técnico autenticado con `X-Emitter-Token` sólo puede usar `source_id` con el prefijo `<code>:`. Los datos inválidos no producen telemetría utilizable ni evento de análisis; auditar rechazo de forma acotada, no almacenar payload sensible.

## Entidades resumidas

Device: `{id,code,name,description,status,created_at,updated_at}`. Sensor: `{id,device_id,code,name,measurement_type,unit,status,created_at,updated_at}`. Measurement: `{id,sensor_id,observed_at,received_at,value,unit,source_id,sequence,quality}`. Event: `{id,event_type,occurred_at,recorded_at,severity,description,source,device_id,metadata,created_by}`. Anomaly: `{id,sensor_id,measurement_id,detected_at,score,detector,model_version,status,explanation}`. Alert: `{id,severity,status,title,description,created_at,updated_at,source_event_id,source_anomaly_id,resolution_note}`. `severity` usa `AlertRisk` (bajo, medio, alto, crítico); `status` usa `AlertStatus` (pending, under_investigation, attended). AlertStatusChange: `{id,alert_id,previous_status,new_status,changed_by,changed_at}`. AlertObservation: `{id,alert_id,content,author_id,created_at}`. Campos nulos indicados por nullable en OpenAPI.

Report y User se describen en modelos; jamás devolver `password_hash`. El contenido de reporte se entrega como JSON o CSV según `format`; PDF queda pendiente. Outbox interno no es público.
