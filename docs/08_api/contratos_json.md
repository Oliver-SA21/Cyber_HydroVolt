# Contratos JSON compartidos

Codificación UTF-8, `application/json`, nombres `snake_case`, UUID textual, números JSON finitos, fechas RFC 3339 UTC (`Z`). Campos desconocidos se rechazan en comandos para evitar typos; metadatos están limitados y no admiten secretos. Modelos completos de entidades y atributos están en `modelos_datos.md`.

## Envolturas

Objeto: `{"data":{"id":"00000000-0000-4000-8000-000000000001"}}`.

Lista: `{"data":[],"page":{"limit":50,"offset":0,"total":0}}`.

Error: `{"error":{"code":"VALIDATION_ERROR","message":"La solicitud no es válida.","details":[{"field":"value","issue":"Debe ser un número finito."}],"request_id":"uuid"}}`.

## Ejemplo de lote

`{"measurements":[{"sensor_id":"00000000-0000-4000-8000-000000000001","observed_at":"2026-01-01T00:00:00Z","value":12.4,"unit":"m3/s","source_id":"sim-1:42","sequence":42}]}`

Éxito `202`: `{"data":{"accepted":1,"duplicates":0,"rejected":0,"measurement_ids":["00000000-0000-4000-8000-000000000002"]}}`. Idempotencia por sensor+source_id. Los datos inválidos no producen telemetría utilizable ni evento de análisis; auditar rechazo de forma acotada, no almacenar payload sensible. Política parcial del lote requiere aprobación.

## Entidades resumidas

Device: `{id,code,name,description,status,created_at,updated_at}`. Sensor: `{id,device_id,code,name,measurement_type,unit,status,created_at,updated_at}`. Measurement: `{id,sensor_id,observed_at,received_at,value,unit,source_id,sequence,quality}`. Event: `{id,event_type,occurred_at,recorded_at,severity,description,source,device_id,metadata,created_by}`. Anomaly: `{id,sensor_id,measurement_id,detected_at,score,detector,model_version,status,explanation}`. Alert: `{id,severity,status,title,description,created_at,updated_at,source_event_id,source_anomaly_id,resolution_note}`. `severity` usa `AlertRisk` (bajo, medio, alto, crítico); `status` usa `AlertStatus` (pending, under_investigation, attended). AlertStatusChange: `{id,alert_id,previous_status,new_status,changed_by,changed_at}`. AlertObservation: `{id,alert_id,content,author_id,created_at}`. Campos nulos indicados por nullable en OpenAPI.

Report y User se describen en modelos; jamás devolver `password_hash`. El contenido de reporte se entrega como JSON o CSV según `format`; PDF queda pendiente. Outbox interno no es público.
