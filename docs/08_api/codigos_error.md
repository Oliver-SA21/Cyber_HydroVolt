# Respuestas y errores

## HTTP

Formato uniforme: `{"error":{"code":"...","message":"...","details":[],"request_id":"uuid"}}`. `details` opcional; no revelar stack traces, SQL, tokens ni secretos. Registrar request_id en logs con actor y ruta, evitando credenciales/payload sensible.

| HTTP | Código | Cuándo |
|---|---|---|
| 400 | `BAD_REQUEST` | Parámetros semánticamente mal formados |
| 401 | `UNAUTHENTICATED` | JWT ausente, inválido o expirado |
| 403 | `FORBIDDEN` | Permiso/recurso denegado |
| 404 | `NOT_FOUND` | Recurso inexistente o no visible según política |
| 409 | `CONFLICT` | Unicidad, transición o estado incompatible |
| 422 | `VALIDATION_ERROR` | Esquema/tipo/rango inválido |
| 429 | `RATE_LIMITED` | Límite excedido, `Retry-After` si aplica |
| 500 | `INTERNAL_ERROR` | Falla inesperada con request_id |
| 503 | `SERVICE_UNAVAILABLE` | PostgreSQL/servicio requerido no disponible |

Errores de dominio adicionales: `DUPLICATE_MEASUREMENT`, `INVALID_SENSOR`, `INVALID_TRANSITION`, `REPORT_NOT_READY`, `SIMULATION_ALREADY_RUNNING`. Ingestión puede responder detalle por elemento sólo después de decidir atomicidad parcial.

## WebSocket

Sobre `{type:"error",event_id?,timestamp,data:{code,message,retryable}}`. Códigos de cierre: 1000 normal, 1008 política, 1009 tamaño, 1011 interno, 4401 no autenticado/token vencido, 4403 prohibido, 4408 rate/heartbeat. Reintentar sólo si `retryable`; al reconectar revalidar permisos y volver a consultar REST para llenar huecos.
