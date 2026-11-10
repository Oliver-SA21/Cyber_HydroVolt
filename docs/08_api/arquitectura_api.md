# Arquitectura híbrida

## Alcance y límites

Una aplicación FastAPI sobre Uvicorn expone REST versionado en `/api/v1` y WebSocket bajo `/api/v1/ws`. Ambos adaptadores invocan los mismos servicios de dominio, esquemas Pydantic, autorización y sesión SQLAlchemy/Psycopg 3 sobre PostgreSQL. Alembic administra cambios de esquema. Python 3.13 es el runtime previsto; Pandas/NumPy preparan series y Scikit-learn evalúa anomalías. React consume REST con Axios y WebSocket nativo. JWT con python-jose y contraseñas Argon2.

No se requieren MongoDB, Redis, TensorFlow ni Docker en el MVP. La simulación representa una instalación ficticia y no se conecta ni controla PLC, SCADA o equipos físicos.

## Límites de transporte

REST es la interfaz autoritativa para comandos, validación sincrónica, consultas, paginación e historial. WebSocket lleva notificaciones de datos persistidos y mensajes de suscripción; no reemplaza consultas ni acepta mutaciones de dominio. La ingestión puede ser REST (`POST /telemetry/measurements:batch`) y originar exactamente los mismos servicios/eventos de dominio que la fuente simulador. Evitar lógica divergente mediante servicios compartidos.

## Persistencia antes de publicación

Cada operación de dominio valida y persiste en una transacción PostgreSQL. Las notificaciones se encolan en una tabla outbox dentro de esa misma transacción; un publicador interno consulta filas confirmadas y las envía a conexiones autorizadas. Marcar como despachado después del envío. Esto impide emitir antes del commit y permite reintentar; consumidores deduplican por `event_id`. Para escala MVP no se introduce broker externo. La publicación es al menos una vez, por lo que clientes deben deduplicar.

## Flujos

1. Simulador → mediciones sintéticas → ingestión compartida → validación de sensor/tipo/tiempo/rango → PostgreSQL → análisis → outbox → WebSocket → React.
2. Mediciones persistidas → preprocesamiento Pandas/NumPy → detector Scikit-learn → evaluación → anomalía persistida → regla propuesta genera alerta → publicación por outbox.
3. Evento o detección → política de correlación → alerta persistida → consulta REST y notificación. Una anomalía estadística no demuestra un ciberataque; la interpretación requiere revisión humana.

## Convenciones

UUID en recursos; UTC ISO 8601 RFC 3339 con sufijo `Z`; JSON `snake_case`; cantidades físicas separadas en `value` y `unit`; errores `application/json`; paginación por `limit`/`offset`; ordenamiento allowlist; filtros tipados; respuestas y reglas en `contratos_json.md`. Versionar cambios incompatibles en `/api/v2`. No se prometen garantías operacionales de infraestructura industrial real.
