# Contrato WebSocket

WebSocket es transporte de notificaciones y suscripciones, no API de comandos de dominio. Ruta común propuesta: `wss://host/api/v1/ws`. Comparte principal y autorizador con REST; la implementación acepta la cookie HttpOnly `session` o `Authorization: Bearer`, pero el **transporte formal de credenciales del WebSocket sigue pendiente de decisión (H1)** y no se aceptan tokens en query string. Los emisores técnicos (`X-Emitter-Token`) no pueden abrir WebSocket. Mensajes JSON UTF-8 máximo 64 KiB; tasa propuesta 20 mensajes cliente/s por conexión; mensajes servidor de telemetría máximo 10/s por sensor y coalescencia configurable. Valores son límites propuestos a confirmar. Ping/pong de protocolo; se **propone** heartbeat de aplicación cada 30 s y desconexión tras 2 heartbeats perdidos, **pendiente de aprobación (H9)**.

## Sobre común

Cliente: `{"type":"subscribe","event_id":"uuid","timestamp":"2026-01-01T00:00:00Z","data":{"channel":"telemetry","resource_id":"uuid"}}`. `event_id` UUID correlaciona comando/respuesta. Servidor: `{"type":"telemetry.measurement","event_id":"uuid","timestamp":"2026-01-01T00:00:00Z","data":{"measurement":{"id":"uuid","sensor_id":"uuid","observed_at":"2026-01-01T00:00:00Z","value":12.4,"unit":"m3/s"}}}`. Timestamps UTC; timestamp es emisión, `observed_at` tiempo de medición. Notificación puede repetirse; deduplicar por `event_id`. La convención de correlación sigue **pendiente (H6)**: `asyncapi.yaml` declara `correlationIds.requestEventId`, pero ningún mensaje lo usa y `event_id` se emplea a la vez para correlacionar y deduplicar.

En `asyncapi.yaml`, `ServerEnvelope.data` es un objeto genérico (`data: {type: object}`) y los sobres `subscription.ack`/`subscription.removed` no tipan su `data`: el **tipado por evento sigue pendiente (H5)**. Este documento describe el contenido esperado, no un esquema validado.

## Canales

| ID | Canal lógico y permiso propuesto | Contenido |
|---|---|---|
| WS-01 | `telemetry`, lectura autenticada; `resource_id` sensor/dispositivo debe estar autorizado | `telemetry.measurement`, con Measurement. Se filtra estrictamente por recurso suscrito. |
| WS-02 | `anomalies`, lectura autenticada; recurso opcional sensor autorizado | `anomaly.created` con Anomaly y referencia a medición. |
| WS-03 | `alerts`, lectura autenticada; sólo recursos visibles | `alert.created`, `alert.updated` con Alert. El payload no incluye `device_id` ni `sensor_id` (H8): se obtienen por REST con `GET /events/{event_id}` (EVT-03), `GET /anomalies/{anomaly_id}` (ANO-02) y `GET /sensors/{sensor_id}` (SEN-03). |
| WS-04 | `events`, permiso de lectura de eventos (cualquier rol activo) | `event.created` con Event; filtrar recursos. |
| WS-05 | `simulation`, admin/operator | `simulation.status` con estado público y `scenario_id`, nunca credenciales/config secreta. |

## Mensajes cliente

- Suscribir: `type=subscribe`, data `{channel,resource_id?}`. Confirmación `subscription.ack` con `{channel,resource_id?}`.
- Cancelar: `type=unsubscribe`, misma data. Confirmación `subscription.removed`.
- Heartbeat **propuesto** como opcional: `type=ping`, data `{}`; respuesta `pong` (política pendiente, H9).
- No se admiten comandos para crear eventos, alertas, cambiar estados ni accionar equipos; usar REST.
- Las observaciones de alerta (RF-27) se registran y consultan por REST (`ALT-04`, `ALT-05`); este contrato **no define eventos WebSocket** para observaciones.
- `alert.updated`: su contenido definitivo está **pendiente (H3)**; el historial de transiciones de estado se consulta por REST (`ALT-06`).

Servidor: `subscription.ack`, `subscription.removed`, `pong`, los tipos de evento de arriba y el mensaje de error. El error usa su **propio sobre**, no el enum de `ServerEnvelope`: `{"type":"error","event_id":"uuid","timestamp":"...","data":{"code":"...","message":"...","retryable":true}}`, donde `event_id` es opcional (solo si puede asociarse al comando del cliente) y `code` sigue `codigos_error.md` §WebSocket. Mensajes desconocidos o schema inválido se rechazan.

## Validación, cierres y reconexión

Autenticar antes de aceptar suscripciones; UUID y canal allowlist; validar ownership/permisos al suscribir y al publicar. No aceptar comodines globales sin permiso. **Propuesta pendiente de aprobación (H11):** códigos de cierre 1000 normal, 1008 política/mensaje inválido, 1009 demasiado grande, 1011 error interno; aplicación 4401 no autenticado/expirado, 4403 prohibido, 4408 límite/heartbeat excedido. Si la credencial expira, cierre 4401. **Propuesta:** el cliente reintenta con backoff exponencial y jitter, vuelve a autenticar y re-suscribe; recupera huecos consultando REST con último timestamp/event_id. No se garantiza replay WS.

Publicación tras commit vía outbox descrito en `arquitectura_api.md`; el publicador reintenta con retroceso exponencial y conserva las filas pendientes tras un reinicio. Backend y REST/WS comparten autorizador, servicios, validadores y datos persistidos.

## Decisiones pendientes en este contrato

H1 (transporte de credenciales), H3 (contenido de `alert.updated`), H5 (tipado de payloads y referencias), H6 (correlación), H9 (obligatoriedad, frecuencia e iniciador del heartbeat) y H12 (dialecto JSON Schema y `unevaluatedProperties`). Se registran en `matriz_trazabilidad.md` §Decisiones que permanecen abiertas y en `decisiones_pendientes.md` (puntos 9, 10 y 17); este documento no elige ninguna alternativa.
