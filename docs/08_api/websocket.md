# Contrato WebSocket

WebSocket es transporte de notificaciones y suscripciones, no API de comandos de dominio. Ruta común propuesta: `wss://host/api/v1/ws`. Auth igual a REST. Mensajes JSON UTF-8 máximo 64 KiB; tasa propuesta 20 mensajes cliente/s por conexión; mensajes servidor de telemetría máximo 10/s por sensor y coalescencia configurable. Valores son límites propuestos a confirmar. Ping/pong protocolo y heartbeat aplicación cada 30 s; desconectar tras 2 heartbeats perdidos.

## Sobre común

Cliente: `{"type":"subscribe","event_id":"uuid","timestamp":"2026-01-01T00:00:00Z","data":{"channel":"telemetry","resource_id":"uuid"}}`. `event_id` UUID correlaciona comando/respuesta. Servidor: `{"type":"telemetry.measurement","event_id":"uuid","timestamp":"2026-01-01T00:00:00Z","data":{"measurement":{"id":"uuid","sensor_id":"uuid","observed_at":"2026-01-01T00:00:00Z","value":12.4,"unit":"m3/s"}}}`. Timestamps UTC; timestamp es emisión, `observed_at` tiempo de medición. Notificación puede repetirse; deduplicar por `event_id`.

## Canales

| ID | Canal lógico y permiso propuesto | Contenido |
|---|---|---|
| WS-01 | `telemetry`, lectura autenticada; `resource_id` sensor/dispositivo debe estar autorizado | `telemetry.measurement`, con Measurement. Se filtra estrictamente por recurso suscrito. |
| WS-02 | `anomalies`, lectura autenticada; recurso opcional sensor autorizado | `anomaly.created` con Anomaly y referencia a medición. |
| WS-03 | `alerts`, lectura autenticada; sólo recursos visibles | `alert.created`, `alert.updated` con Alert. |
| WS-04 | `events`, permiso de lectura eventos (analyst/operator propuestos) | `event.created` con Event; filtrar recursos. |
| WS-05 | `simulation`, admin/operator propuestos | `simulation.status` con estado público y `scenario_id`, nunca credenciales/config secreta. |

## Mensajes cliente

- Suscribir: `type=subscribe`, data `{channel,resource_id?}`. Confirmación `subscription.ack` con `{channel,resource_id?}`.
- Cancelar: `type=unsubscribe`, misma data. Confirmación `subscription.removed`.
- Heartbeat opcional: `type=ping`, data `{}`; respuesta `pong`.
- No se admiten comandos para crear eventos, alertas, cambiar estados ni accionar equipos; usar REST.

Servidor: `subscription.ack`, `subscription.removed`, `pong`, los tipos de evento arriba y `error` `{code,message,retryable}`. Error conserva `event_id` si se puede asociar. Mensajes desconocidos o schema inválido se rechazan.

## Validación, cierres y reconexión

Autenticar antes de aceptar suscripciones; UUID y canal allowlist; validar ownership/permisos al suscribir y al publicar. No aceptar comodines globales sin permiso. Códigos de cierre convencionales: 1000 cierre normal, 1008 política/mensaje inválido, 1009 demasiado grande, 1011 error interno; aplicación 4401 no autenticado/expirado, 4403 prohibido, 4408 límite/heartbeat excedido. Si token expira, cierre 4401. Cliente reintenta con backoff exponencial y jitter, vuelve a autenticar y re-suscribe; recupera huecos consultando REST con último timestamp/event_id. No se garantiza replay WS.

Publicación tras commit vía outbox descrito en `arquitectura_api.md`; backend y REST/WS comparten autorizador, servicios, validadores y datos persistidos.
