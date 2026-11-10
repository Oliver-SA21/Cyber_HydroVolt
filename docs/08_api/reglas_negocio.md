# Reglas de negocio e integración

## Telemetría

Simulador → catálogo de sensor simulado → API REST de lote o servicio de ingestión interno → validar existencia/estado del sensor, tipo, unidad, UTC, finitud, tamaño y regla de secuencia → deduplicar por `(sensor_id, source_id)` → persistir medición y outbox en transacción → confirmar → análisis → notificar WebSocket. La respuesta identifica aceptadas/duplicadas/rechazadas. Política de atomicidad por lote pendiente: propuesta es validación completa y commit atómico; alternativamente informar cada elemento y commit parcial con errores indexados.

No convertir telemetría inválida en una medición válida; registrar motivo y request_id de forma acotada. Telemetría histórica es append-only salvo política de retención aprobada. `observed_at` viene de fuente simulada; `received_at` lo genera servidor.

## Análisis y alertas

Sólo datos persistidos alimentan preprocesamiento Pandas/NumPy y detector Scikit-learn. Registrar detector/versión/score y referencia de origen; score no se compara entre detectores sin calibración. Evaluación de regla genera cero o más alertas, con idempotency key derivada de anomalía/regla para evitar duplicados. Anomalía estadística no prueba ataque. Usuario autorizado revisa/descarta/resuelve alertas y queda auditado.

## WebSocket y consistencia

Persistencia y outbox en la misma transacción. Publicador sólo lee tras commit; fallo de red reintenta y puede duplicar. `event_id` estable permite deduplicación. WebSocket lleva snapshots/eventos autorizados; el cliente rellena pérdidas por REST.

## Seguridad y auditoría

Validación común en servicios; cada acción cambia estado y actor/timestamp con registro auditable. Validar pertenencia del recurso antes de responder y notificar. No control físico, comandos PLC/SCADA ni conexiones industriales. Simulación sólo entorno local ficticio; límites de escenario pendientes.
