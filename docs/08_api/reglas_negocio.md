# Reglas de negocio e integración

## Telemetría

Simulador → catálogo de sensor simulado → API REST de lote o servicio de ingestión interno → validar existencia/estado del sensor, tipo, unidad, UTC, finitud, tamaño y regla de secuencia → deduplicar por `(sensor_id, source_id)` → persistir medición y outbox en transacción → confirmar → análisis → notificar WebSocket. La respuesta identifica aceptadas/pendientes/duplicadas/rechazadas/no almacenadas. La validación es individual: los registros válidos se procesan, los inválidos se rechazan uno a uno con su motivo y los duplicados se cuentan y omiten; la parte de PostgreSQL de un lote se confirma en una sola transacción. Si PostgreSQL no está disponible, los registros válidos se conservan en un spool local JSONL (`CHV_TELEMETRY_SPOOL_DIR`) y se informan como `pending`, nunca como persistidos; se reintentan al arrancar y periódicamente reutilizando la idempotencia `(sensor_id, source_id)`. Un valor fuera del rango operativo no es motivo de rechazo: lo analiza el detector.

No convertir telemetría inválida en una medición válida; registrar motivo y request_id de forma acotada. Telemetría histórica es append-only salvo política de retención aprobada. `observed_at` viene de fuente simulada; `received_at` lo genera servidor.

## Análisis y alertas

Sólo datos persistidos alimentan preprocesamiento Pandas/NumPy y el detector robusto mediana/MAD. Scikit-learn forma parte del stack previsto, pero el detector actual no lo usa; registrar detector/versión/score y referencia de origen; score no se compara entre detectores sin calibración. Evaluación de regla genera cero o más alertas, con idempotency key derivada de anomalía/regla para evitar duplicados. Anomalía estadística no prueba ataque. Usuario autorizado revisa/descarta/resuelve alertas y queda auditado.

## WebSocket y consistencia

Persistencia y outbox en la misma transacción. Publicador sólo lee tras commit; fallo de red incrementa `attempts`, guarda `last_error` y reprograma con retroceso exponencial acotado, sin borrar la fila. `event_id` estable (id de la fila de outbox) permite deduplicación. WebSocket lleva snapshots/eventos autorizados; el cliente rellena pérdidas por REST. Un fallo de MongoDB complementario no revierte la anomalía ni la alerta ya confirmadas en PostgreSQL.

## Seguridad y auditoría

Validación común en servicios; cada acción cambia estado y actor/timestamp con registro auditable. Validar pertenencia del recurso antes de responder y notificar. No control físico, comandos PLC/SCADA ni conexiones industriales. Simulación sólo entorno local ficticio; límites de escenario pendientes.
