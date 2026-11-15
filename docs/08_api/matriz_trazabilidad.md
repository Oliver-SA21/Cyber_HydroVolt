# Matriz de trazabilidad RF/RNF

**Línea base:** secciones **1.7.1 (requisitos funcionales), 1.7.2 (requisitos no funcionales) y 1.7.3 (trazabilidad entre requisitos y actividades)** del documento oficial `Cyber-HydroVolt_Seccion_1.7_Requisitos.pdf`. Comprende **33 requisitos funcionales (RF-01 a RF-33)** y **27 requisitos no funcionales (RNF-01 a RNF-27)**, con sus prioridades, las agrupaciones oficiales por capacidad (1.7.1) y por atributo de calidad (1.7.2), y la matriz de actividades y responsables (1.7.3). Su contenido se reproduce sin sustitución, resumen ni alteración. Las precisiones técnicas de RF-26, RF-27 y RF-33 se transcriben en este documento como **propuestas sujetas a validación del equipo**, no como decisiones aprobadas.

**Alcance de la evidencia:** exclusivamente `docs/08_api/` y los diagramas de `docs/03_architecture/diagrams/`. No se evalúan frontend, backend, base de datos ni implementación.

**Advertencia:** que un requisito figure como cubierto documentalmente **no significa que esté implementado ni validado**. El repositorio no contiene backend; la cobertura se refiere solo a lo que el contrato y la documentación describen.

## Convenciones de estado

| Estado | Significado |
|---|---|
| **Cubierto documentalmente** | El contrato o la documentación describe el aspecto del requisito; no implica implementación ni prueba. |
| **Parcialmente cubierto** | Existe evidencia documental de una parte del requisito; falta al menos un aspecto relevante. |
| **Sin cobertura documental** | No se localizó evidencia en `docs/08_api/`. |
| **No corresponde directamente a la API** | Requisito de interfaz, simulación, implementación o análisis interno que el contrato no debe resolver por sí solo. |
| **Pendiente de decisión** | La cobertura depende de una decisión técnica o de alcance no aprobada. |

Cuando la prioridad no aparece en la fuente, se indica **No indicada**.

## Resumen de cobertura

| Estado | RF | RNF | Total |
|---|---:|---:|---:|
| Cubierto documentalmente | 7 | 6 | 13 |
| Parcialmente cubierto | 17 | 10 | 27 |
| Sin cobertura documental | 1 | 5 | 6 |
| No corresponde directamente a la API | 2 | 6 | 8 |
| Pendiente de decisión | 6 | 0 | 6 |
| **Total** | **33** | **27** | **60** |

---

## Requisitos funcionales (RF-01 a RF-33)

| ID | Requisito oficial | Prioridad | Actividades | Responsables | Evidencia documental | Endpoint, operación, esquema o mensaje | Estado | Observaciones y decisiones pendientes |
|---|---|---|---|---|---|---|---|---|
| RF-01 | El sistema deberá permitir el inicio de sesión mediante usuario y contraseña. | Alta | 8, 9 | Diego; Jonathan (accesos y permisos); Josue (pantallas de acceso) | `endpoints.md` AUTH-01; `openapi.yaml` `/auth/token`, `LoginRequest`, `TokenResponse`; `autenticacion.md` (propuesta de autenticación) | `POST /auth/token` (AUTH-01) | Cubierto documentalmente | El contrato define credenciales y emisión de JWT; no implementa ni valida credenciales. Armonización con RF-32 pendiente. |
| RF-02 | El sistema deberá permitir cerrar la sesión del usuario. | Alta | 8, 9 | Diego; Jonathan (accesos y permisos); Josue (pantallas de acceso) | `autenticacion.md` (revocación no resuelta); no hay operación de logout | Ninguno | Pendiente de decisión | No existe cierre de sesión ni revocación. Decidir descarte local, revocación o refresh. No inventar endpoint sin aprobación. |
| RF-03 | El sistema deberá administrar roles de usuario, como administrador, analista y operador. | Alta | 8, 9 | Diego; Jonathan (accesos y permisos); Josue (pantallas de acceso) | `modelos_datos.md` (entidades User y Role); `openapi.yaml` `User.roles`, `UserCreate.roles`; `endpoints.md` §Convenciones de request/response | `GET/POST/PATCH /users` (USER-01 a USER-04); `GET /auth/me` (AUTH-02) | Parcialmente cubierto | Los nombres `admin`, `operator`, `analyst`, `viewer` son propuesta. RF-03 usa «como», por lo que no es una lista exhaustiva. Aprobación de roles pendiente. |
| RF-04 | El sistema deberá restringir el acceso a las funciones según los permisos asignados a cada rol. | Alta | 8, 9 | Diego; Jonathan (accesos y permisos); Josue (pantallas de acceso) | `openapi.yaml` `security: BearerAuth`; `endpoints.md` columna Auth/roles; `codigos_error.md` 401/403 | Seguridad global; requisitos de rol solo en prosa | Parcialmente cubierto | No hay scopes ni requisitos de rol legibles por máquina; `403` está declarado en 1 de 32 operaciones. No implica implementación. |
| RF-05 | El sistema deberá simular una central hidroeléctrica con sus componentes principales. | Alta | 7 | Oliver | `openapi.yaml` `/simulation`, `Simulation`, `SimulationStart`; `endpoints.md` SIM-01 a SIM-03; `reglas_negocio.md` | `GET /simulation`; `POST /simulation/start`; `POST /simulation/stop` | Parcialmente cubierto | El contrato expone estado y comandos de simulación, no los componentes de la central. Persistencia y parámetros pendientes. |
| RF-06 | El sistema deberá generar datos simulados del nivel del embalse, caudal, presión y temperatura. | Alta | 7 | Oliver | `openapi.yaml` `Measurement`, `MeasurementInput`, `MeasurementBatch`; `endpoints.md` TEL-01; `modelos_datos.md` (entidad Measurement) | `POST /telemetry/measurements:batch` (TEL-01); `GET /telemetry/measurements` (TEL-02) | Parcialmente cubierto | El contrato es genérico (`measurement_type`, `unit`); variables, unidades y rangos no están fijados. Decisión pendiente. |
| RF-07 | El sistema deberá simular información sobre la velocidad de las turbinas y la generación eléctrica. | Alta | 7 | Oliver | `openapi.yaml` `Measurement`, `MeasurementInput`; `endpoints.md` TEL-01; `modelos_datos.md` (entidad Measurement) | `POST /telemetry/measurements:batch` (TEL-01); `GET /telemetry/measurements` (TEL-02) | Parcialmente cubierto | Misma limitación que RF-06: no hay variables ni unidades aprobadas para turbina o potencia. |
| RF-08 | El sistema deberá mostrar las mediciones de los sensores en un dashboard. | Alta | 5, 9, 16 | Josue; Marianna; Jeysi; Diego (integración) | `openapi.yaml` `GET /telemetry/measurements`; `websocket.md` WS-01 | `GET /telemetry/measurements` (TEL-02); mensaje `telemetry.measurement` | Parcialmente cubierto | Cobertura de datos para la interfaz; la visualización es frontend y no se evalúa aquí. |
| RF-09 | El sistema deberá actualizar periódicamente la información recibida de los sensores simulados. | Alta | 7; 5, 9, 16 | Oliver; Josue; Marianna; Jeysi; Diego (integración) | `openapi.yaml` `/simulation/start`; `websocket.md` WS-01; `reglas_negocio.md` §Telemetría | `POST /simulation/start` (SIM-02); mensaje `telemetry.measurement` | Parcialmente cubierto | `interval_ms` tiene `default: 5000` en OpenAPI, pero el valor por defecto está pendiente de aprobación. |
| RF-10 | El sistema deberá identificar cuando un sensor simulado deje de transmitir información. | Media | 8, 12 | Diego; Jeysi | `openapi.yaml` `Sensor.status`; `modelos_datos.md` (entidad Sensor); `websocket.md` WS-01 | `GET /sensors`; `PATCH /sensors/{sensor_id}` | Parcialmente cubierto | No hay campo ni evento explícito de «sensor sin transmisión»; el estado del sensor no equivale a detección automática. |
| RF-11 | El sistema deberá permitir consultar el historial de mediciones por sensor y periodo. | Alta | 10, 16 | Diego; Jonathan; Josue | `openapi.yaml` `GET /telemetry/measurements` con `sensor_id`, `from`, `to`; `endpoints.md` TEL-02; `modelos_datos.md` (entidad Measurement; índice `(sensor_id, observed_at)`) | `GET /telemetry/measurements` (TEL-02) | Cubierto documentalmente | El contrato define filtros y paginación; no se ha ejecutado ninguna consulta real. |
| RF-12 | El sistema deberá registrar eventos de seguridad simulados. | Alta | 4, 8, 12 | Jeysi; Jonathan; Diego | `openapi.yaml` `POST /events`, `Event`, `EventCreate`; `endpoints.md` EVT-01 | `POST /events` (EVT-01) | Cubierto documentalmente | El contrato define el registro; no implementa la simulación. |
| RF-13 | El sistema deberá registrar intentos de acceso exitosos y fallidos en la plataforma. | Alta | 4, 8, 12 | Jeysi; Jonathan; Diego | `openapi.yaml` `EventCreate.event_type`; `endpoints.md` EVT-01 | `POST /events` (EVT-01) | Parcialmente cubierto | `event_type` es texto libre; no hay catálogo ni campos específicos que distingan acceso exitoso de fallido. |
| RF-14 | El sistema deberá identificar patrones de acceso inusuales dentro de los escenarios simulados. | Alta | 4, 8, 12 | Jeysi; Jonathan; Diego | Sin evidencia específica; `Event` podría almacenar accesos, pero no hay regla ni consulta | Ninguno | No corresponde directamente a la API | Es análisis interno. El contrato no define detección ni consulta de patrones. No añadir endpoints sin decisión. |
| RF-15 | El sistema deberá registrar eventos relacionados con alteraciones simuladas de datos y pérdida de comunicación. | Alta | 8, 12 | Diego; Jeysi | `openapi.yaml` `EventCreate.event_type`; `endpoints.md` EVT-01 | `POST /events` (EVT-01) | Parcialmente cubierto | Falta catálogo de tipos de evento para alteración y pérdida de comunicación. |
| RF-16 | El sistema deberá permitir consultar el historial de eventos de seguridad. | Alta | 10, 16 | Diego; Jonathan; Josue | `openapi.yaml` `GET /events`; `endpoints.md` EVT-02 | `GET /events` (EVT-02) | Cubierto documentalmente | El contrato permite filtrar por fecha y severidad; no implementa la consulta. |
| RF-17 | El sistema deberá procesar los datos recopilados para analizarlos mediante modelos de inteligencia artificial. | Alta | 11, 14, 18 | Oliver; Josue (visualización de resultados) | `openapi.yaml` `Anomaly`; `reglas_negocio.md` §Análisis y alertas; `arquitectura_api.md` §Flujos | `Anomaly`; `GET /anomalies` (ANO-01) | Parcialmente cubierto | El procesamiento es interno; el contrato solo expone resultados de anomalía. No implica implementación. |
| RF-18 | El sistema deberá clasificar los registros analizados como normales o anómalos. | Alta | 11, 14, 18 | Oliver; Josue (visualización de resultados) | `openapi.yaml` `Anomaly.score`, `detector`, `status`; `reglas_negocio.md` §Análisis y alertas | `Anomaly`; `GET /anomalies` (ANO-01) | Parcialmente cubierto | No hay etiqueta explícita `normal`/`anómalo`; la existencia de `Anomaly` se interpreta como anómalo. Aclarar en el modelo. |
| RF-19 | El sistema deberá permitir utilizar modelos SVM, KNN y redes neuronales para evaluar los datos. | Media | 11, 14, 18 | Oliver; Josue (visualización de resultados) | `arquitectura_api.md` menciona Scikit-learn; no hay contrato de modelos | Ninguno | No corresponde directamente a la API | Es una decisión de implementación; el contrato no debe enumerar algoritmos. |
| RF-20 | El sistema deberá almacenar los resultados obtenidos por los modelos. | Alta | 11, 14, 18 | Oliver; Josue (visualización de resultados) | `openapi.yaml` `Anomaly.score`, `detector`, `model_version`; `modelos_datos.md` (entidad Anomaly) | `Anomaly`; `GET /anomalies` (ANO-01) | Parcialmente cubierto | Solo se almacena el resultado de anomalía; no hay entidad de resultados o métricas de modelos. RF-21 y RF-29 requieren decisión. |
| RF-21 | El sistema deberá mostrar los resultados de clasificación y las métricas de evaluación de los modelos. | Alta | 11, 14, 18 | Oliver; Josue (visualización de resultados) | `openapi.yaml` `Anomaly` (resultado parcial); no hay recurso de métricas | `Anomaly` | Pendiente de decisión | No existe recurso de métricas. Decidir si se expone por REST, reporte o dashboard. No inventar endpoint. |
| RF-22 | El sistema deberá generar alertas cuando se identifiquen comportamientos anómalos. | Alta | 17, 10, 18 | Oliver; Diego; Josue | `openapi.yaml` `Alert`; `endpoints.md` ALT-01 a ALT-03; `reglas_negocio.md` §Análisis y alertas | `Alert`; `GET /alerts` (ALT-01) | Cubierto documentalmente | La generación es interna; no hay `POST /alerts`, lo cual es coherente con una alerta derivada. |
| RF-23 | El sistema deberá clasificar las alertas según su nivel de riesgo estimado: bajo, medio, alto o crítico. | Alta | 17, 10, 18 | Oliver; Diego; Josue | `openapi.yaml` `Alert.severity` y `Severity`; `modelos_datos.md` (entidad Alert) | `Alert.severity`; `GET /alerts` (ALT-01) | Parcialmente cubierto | `Severity` tiene 5 valores (`info`, `low`, `medium`, `high`, `critical`); `info` no es nivel de RF-23. Separar severidad de evento y riesgo de alerta. |
| RF-24 | El sistema deberá mostrar la fecha, hora, dispositivo y descripción del evento detectado. | Alta | 17, 10, 18 | Oliver; Diego; Josue | `openapi.yaml` `Alert.created_at`, `description`, `source_event_id`, `source_anomaly_id`; `modelos_datos.md` (entidad Alert) | `Alert`; `GET /alerts` (ALT-01) | Parcialmente cubierto | `Alert` no tiene `device_id` ni `sensor_id`; el dispositivo solo es derivable vía evento o anomalía y no está documentado. |
| RF-25 | El sistema deberá permitir consultar el historial de alertas. | Alta | 10, 16 | Diego; Jonathan; Josue | `openapi.yaml` `GET /alerts`; `endpoints.md` ALT-01 | `GET /alerts` (ALT-01) | Cubierto documentalmente | El contrato define filtros por estado y severidad; no implementa la consulta. |
| RF-26 | El sistema deberá permitir cambiar el estado de una alerta a pendiente, en investigación o atendida. | Alta | 17, 10, 18 | Oliver; Diego; Josue | `openapi.yaml` `PATCH /alerts/{alert_id}`, `AlertStatus`, `AlertPatch`; `modelos_datos.md` (entidad Alert) | `PATCH /alerts/{alert_id}` (ALT-03); `AlertStatus`; `AlertPatch` | Pendiente de decisión | El contrato usa `open`, `acknowledged`, `resolved`, `dismissed`; no coincide con los 3 estados oficiales ni hay matriz de transiciones. Nomenclatura y transiciones abiertas. No confundir con `Anomaly.status` (`new`, `reviewed`, `dismissed`). |
| RF-27 | El sistema deberá permitir registrar observaciones sobre la investigación de una alerta. | Media | 17, 10, 18 | Oliver; Diego; Josue | `openapi.yaml` `Alert.resolution_note`; `modelos_datos.md` (entidad Alert) | `Alert.resolution_note`; `PATCH /alerts/{alert_id}` (ALT-03) | Pendiente de decisión | `resolution_note` es una nota final opcional; no hay observaciones con autor, fecha ni historial. Estructura abierta. No asumir cumplimiento. |
| RF-28 | El sistema deberá generar reportes de las mediciones registradas. | Media | 10, 18 | Diego; Jonathan; Josue | `openapi.yaml` `POST /reports`, `ReportCreate.report_type=telemetry`; `endpoints.md` REP-01 | `POST /reports` (REP-01) | Cubierto documentalmente | El reporte es una tarea asíncrona; el contenido de mediciones no está tipado en `Report`. |
| RF-29 | El sistema deberá mostrar estadísticas de anomalías detectadas. | Alta | 10, 18 | Diego; Jonathan; Josue | `openapi.yaml` `GET /anomalies` (consulta paginada); no hay agregados | `GET /anomalies` (ANO-01) | Pendiente de decisión | No hay endpoint de estadísticas ni criterio de agregación. Decidir agregado REST, reporte o cálculo en dashboard. |
| RF-30 | El sistema deberá permitir consultar los eventos por fecha, dispositivo y tipo de anomalía. | Alta | 10, 16 | Diego; Jonathan; Josue | `openapi.yaml` `GET /events` con `from`, `to`, `severity`; `endpoints.md` EVT-02 añade `event_type` pero no `device_id` | `GET /events` (EVT-02) | Parcialmente cubierto | Faltan `device_id` y `event_type` en OpenAPI. «Tipo de anomalía» debe aclararse: ¿tipo de evento o tipo de anomalía? No inventar el filtro sin aclaración. |
| RF-31 | El sistema deberá permitir exportar reportes en formato CSV o PDF. | Media | 10, 18 | Diego; Jonathan; Josue | `openapi.yaml` `ReportCreate.format` solo admite `json`; `endpoints.md` REP-01 «format? json (MVP)» | `ReportCreate.format`; `POST /reports` (REP-01); `GET /reports/{report_id}/content` (REP-04) | Sin cobertura documental | El contrato solo admite JSON; no hay CSV ni PDF. Decidir cuál de los dos formatos se implementa y su tipo de contenido. |
| RF-32 | El sistema deberá recibir la telemetría simulada mediante una API REST que autentique a los emisores de datos mediante tokens de seguridad (JWT). | Alta | 3, 6, 8 | Jonathan; Diego | `openapi.yaml` `POST /telemetry/measurements:batch`, `security: BearerAuth`, `MeasurementBatch`; `endpoints.md` TEL-01; `autenticacion.md` (propuesta de autenticación) | `POST /telemetry/measurements:batch` (TEL-01); `BearerAuth` | Parcialmente cubierto | JWT Bearer está declarado globalmente; el emisor se describe como credencial de operador, sin identidad ni scope propio. Armonización RF-01/RF-32 y permisos de emisores abiertos. |
| RF-33 | El sistema deberá almacenar la telemetría, los eventos, los resultados de los modelos y las alertas en bases de datos SQL y NoSQL. | Alta | 3, 6, 8 | Jonathan; Diego | `arquitectura_api.md` §Alcance y límites y §Persistencia antes de publicación (solo PostgreSQL); `README.md` raíz (SQL y NoSQL); `decisiones_pendientes.md` decisión 8 | PostgreSQL en la arquitectura; sin almacén NoSQL | Pendiente de decisión | Contradicción: RF-33 exige SQL y NoSQL; la arquitectura solo PostgreSQL. No añadir MongoDB ni eliminar RF-33. Opciones: documentar la desviación, incorporar un almacén NoSQL aprobado o solicitar ajuste del requisito. |

---

## Requisitos no funcionales (RNF-01 a RNF-27)

| ID | Requisito oficial | Prioridad | Actividades | Responsables | Evidencia documental | Endpoint, operación, esquema o mensaje | Estado | Observaciones y decisiones pendientes |
|---|---|---|---|---|---|---|---|---|
| RNF-01 | El sistema deberá almacenar las contraseñas utilizando algoritmos de hash seguros, como Argon2id o bcrypt. | No indicada | 8, 9 | Diego; Jonathan (accesos y permisos); Josue (pantallas de acceso) | `autenticacion.md` (propuesta de autenticación) (Argon2id); `modelos_datos.md` (entidad User; `password_hash`) | `LoginRequest`; `User`; `POST /auth/token` (AUTH-01) | Cubierto documentalmente | El algoritmo está documentado; no hay implementación que verificar. |
| RNF-02 | Las comunicaciones entre el frontend y el backend deberán protegerse mediante HTTPS en el entorno desplegado. | No indicada | 3, 4, 8 | Diego; Jeysi; Jonathan | `autenticacion.md` (propuesta de autenticación) (HTTPS fuera de localhost); `openapi.yaml` servidor `http://localhost` | Servidor OpenAPI | Parcialmente cubierto | El único servidor declarado es local HTTP; no hay servidor desplegado ni requisito TLS en OpenAPI. |
| RNF-03 | El sistema deberá implementar controles de autenticación y autorización basados en roles. | No indicada | 8, 9 | Diego; Jonathan (accesos y permisos); Josue (pantallas de acceso) | `autenticacion.md` (roles y permisos); `openapi.yaml` `security: BearerAuth`; `endpoints.md` §Convenciones de request/response | Seguridad global; roles en prosa | Parcialmente cubierto | RBAC es propuesta; no hay scopes ni matriz de permisos aprobada. |
| RNF-04 | El sistema deberá validar los datos recibidos mediante las APIs para evitar entradas incorrectas o maliciosas. | No indicada | 3, 4, 8 | Diego; Jeysi; Jonathan | `openapi.yaml` esquemas con `additionalProperties: false` y respuestas 422; `codigos_error.md`; `reglas_negocio.md` §Seguridad y auditoría | Esquemas de entrada; `422` | Cubierto documentalmente | La validación está descrita; no se ha ejecutado ningún validador. |
| RNF-05 | El sistema deberá registrar las acciones relevantes realizadas por los usuarios. | No indicada | 4, 8, 12 | Jeysi; Jonathan; Diego | `reglas_negocio.md` §Seguridad y auditoría; `endpoints.md` ALT-03 «auditado» | Sin entidad ni consulta de auditoría | Parcialmente cubierto | No hay entidad de auditoría ni consulta; no se especifica qué acciones ni retención. |
| RNF-06 | Los servicios y bases de datos no deberán exponer credenciales ni claves de acceso en el código fuente. | No indicada | 3, 4, 8 | Diego; Jeysi; Jonathan | `autenticacion.md` (propuesta de autenticación); `reglas_negocio.md` §Seguridad y auditoría; `contratos_json.md` | Sin secretos en ejemplos | Cubierto documentalmente | Es una regla documental; no hay código que auditar. |
| RNF-07 | El dashboard deberá cargar sus indicadores principales en un máximo de 3 segundos bajo las condiciones de prueba establecidas. | No indicada | 5, 9, 16 | Josue; Marianna; Jeysi; Diego (integración) | Sin evidencia en `docs/08_api` | Ninguno | No corresponde directamente a la API | Requisito de interfaz y rendimiento; el contrato no lo mide. No inventar criterios. |
| RNF-08 | El backend deberá procesar una solicitud de consulta habitual en un máximo de 2 segundos bajo la carga de prueba definida. | No indicada | 13, 20 | Diego (coordina); responsables de componente | Sin evidencia; OpenAPI no expresa tiempos | Ninguno | Sin cobertura documental | Falta definir «consulta habitual», carga y método de medida. |
| RNF-09 | El simulador deberá generar y transmitir registros periódicamente sin bloquear la interfaz. | No indicada | 7 | Oliver | `reglas_negocio.md` §Telemetría; `arquitectura_api.md` §Flujos | `POST /telemetry/measurements:batch` (TEL-01) | No corresponde directamente a la API | Requisito del simulador; el contrato solo define la ingesta. |
| RNF-10 | El análisis de un registro mediante el modelo de IA deberá completarse en un máximo de 2 segundos en el entorno de prueba. | No indicada | 11, 14, 18 | Oliver; Josue (visualización de resultados) | `reglas_negocio.md` §Análisis y alertas; sin criterio temporal | `Anomaly` | Sin cobertura documental | Falta criterio de aceptación y método de medida. |
| RNF-11 | El sistema deberá mantener su funcionamiento durante pruebas de operación continua de al menos 2 horas. | No indicada | 13, 20 | Diego (coordina); responsables de componente | Sin evidencia; no hay plan de prueba | Ninguno | Sin cobertura documental | No hay escenario ni registro de continuidad. |
| RNF-12 | El sistema deberá identificar y registrar los errores de comunicación entre sus componentes. | No indicada | 4, 8, 12 | Jeysi; Jonathan; Diego | `codigos_error.md`; `websocket.md` §Validación, cierres y reconexión; `contratos_json.md` §Envolturas | Modelo de error HTTP y WebSocket | Parcialmente cubierto | Hay modelo de error, pero no un registro específico de fallos de comunicación ni su consulta. |
| RNF-13 | El sistema deberá evitar la pérdida de registros ante errores temporales de comunicación mediante almacenamiento y reintentos. | No indicada | 3, 4, 8 | Diego; Jeysi; Jonathan | `arquitectura_api.md` §Persistencia antes de publicación antes de publicación; `reglas_negocio.md` §Telemetría; `contratos_json.md` §Ejemplo de lote | Outbox transaccional; idempotencia `(sensor_id, source_id)` | Cubierto documentalmente | El mecanismo está descrito; no se ha probado. |
| RNF-14 | El sistema deberá conservar la integridad de los registros almacenados. | No indicada | 3, 4, 8 | Diego; Jeysi; Jonathan | `modelos_datos.md` (entidad Measurement; unique e índices); `arquitectura_api.md` §Persistencia antes de publicación; `contratos_json.md` | Restricciones de unicidad e idempotencia | Parcialmente cubierto | Idempotencia y outbox no equivalen a verificación de integridad (hashes o auditoría). |
| RNF-15 | La interfaz deberá presentar información organizada y comprensible para los usuarios. | No indicada | 5, 9, 16 | Josue; Marianna; Jeysi; Diego (integración) | Sin evidencia en `docs/08_api` | Ninguno | No corresponde directamente a la API | Requisito de interfaz. |
| RNF-16 | El sistema deberá contar con una interfaz adaptable a computadoras y tabletas. | No indicada | 5, 9, 16 | Josue; Marianna; Jeysi; Diego (integración) | Sin evidencia en `docs/08_api` | Ninguno | No corresponde directamente a la API | Requisito de interfaz. |
| RNF-17 | Las alertas deberán distinguirse visualmente según su clasificación de riesgo. | No indicada | 5, 9, 16; 17, 10, 18 | Josue; Marianna; Jeysi; Diego (integración); Oliver; Diego; Josue | `openapi.yaml` `Alert.severity`; `websocket.md` WS-03 | `Alert.severity`; mensajes `alert.created` y `alert.updated` | Parcialmente cubierto | El contrato entrega `severity`, pero el enum de 5 valores no coincide con los 4 niveles de RF-23; la distinción visual es frontend. |
| RNF-18 | Las funciones principales deberán poder utilizarse sin conocimientos avanzados de programación. | No indicada | 5, 9, 16 | Josue; Marianna; Jeysi; Diego (integración) | Sin evidencia en `docs/08_api` | Ninguno | No corresponde directamente a la API | Requisito de interfaz. |
| RNF-19 | La arquitectura deberá permitir agregar nuevos sensores y variables sin reconstruir todo el sistema. | No indicada | 7 | Oliver | `openapi.yaml` `POST /sensors`, `Sensor`, `MeasurementInput`; `endpoints.md` SEN-01 y SEN-02; `modelos_datos.md` (entidad Sensor) | `POST /sensors` (SEN-02); `GET /sensors` (SEN-01) | Cubierto documentalmente | El catálogo es genérico; variables y unidades dependen de la decisión sobre el escenario. |
| RNF-20 | El código deberá organizarse por módulos para facilitar su mantenimiento y actualización. | No indicada | 2, 13 | Jonathan; Diego | Sin evidencia en `docs/08_api` | Ninguno | No corresponde directamente a la API | Requisito de implementación. |
| RNF-21 | Los servicios deberán permitir la incorporación de nuevos modelos de inteligencia artificial. | No indicada | 11, 14, 18 | Oliver; Josue (visualización de resultados) | `openapi.yaml` `Anomaly.detector`, `model_version`; `modelos_datos.md` (entidad Anomaly) | `Anomaly.detector`; `Anomaly.model_version` | Parcialmente cubierto | Solo hay cadenas libres; no hay registro de modelos ni versión aprobada. |
| RNF-22 | El sistema deberá contar con documentación técnica de instalación, configuración y uso. | No indicada | 22, 24 | Marianna (genera y consolida); cada responsable aporta; Diego revisa | `docs/08_api/README.md`; no hay guía de instalación, configuración o uso del sistema | Documentación de API | Parcialmente cubierto | La documentación del contrato no sustituye la documentación técnica del sistema. |
| RNF-23 | El prototipo deberá utilizar datos simulados y evitar la recopilación de información operativa confidencial de instalaciones reales. | No indicada | 7 | Oliver | `README.md` raíz; `docs/08_api/README.md`; `reglas_negocio.md` §Seguridad y auditoría | Sin datos reales en ejemplos | Cubierto documentalmente | Es una declaración de alcance; no hay recopilación que auditar. |
| RNF-24 | El acceso a la información deberá limitarse según los permisos de cada usuario. | No indicada | 8, 9 | Diego; Jonathan (accesos y permisos); Josue (pantallas de acceso) | `endpoints.md` columna Auth/roles; `openapi.yaml` `security: BearerAuth`; `autenticacion.md` (roles y permisos) | Seguridad global; roles en prosa | Parcialmente cubierto | Misma limitación que RF-04: roles en prosa, sin scopes ni `403` sistemático. |
| RNF-25 | El sistema deberá documentar el tratamiento y almacenamiento de los datos utilizados durante las pruebas. | No indicada | 22, 24 | Marianna (genera y consolida); cada responsable aporta; Diego revisa | No localizada en `docs/08_api` | Ninguno | Sin cobertura documental | No se afirma que no exista fuera de este directorio; no se localizó aquí. |
| RNF-26 | La API de ingesta deberá procesar y almacenar cada registro de telemetría en un tiempo menor a 500 ms bajo las condiciones de prueba establecidas. | No indicada | 3, 6, 8 | Jonathan; Diego | `endpoints.md` TEL-01; `openapi.yaml` `POST /telemetry/measurements:batch`; `reglas_negocio.md` §Telemetría | `POST /telemetry/measurements:batch` (TEL-01) | Sin cobertura documental | No hay criterio de aceptación, escenario ni método de medida. Es un objetivo, no un resultado medido. No afirmar cumplimiento. |
| RNF-27 | La arquitectura deberá poder desplegarse en servicios de nube dentro de un entorno controlado de pruebas. | No indicada | 3, 6, 8 | Jonathan; Diego | `arquitectura_api.md` §Alcance y límites (FastAPI, Uvicorn, PostgreSQL; sin Docker) | Arquitectura descripta | Parcialmente cubierto | La arquitectura es compatible con nube, pero no hay documento de despliegue. RNF-27 no exige Docker; no añadirlo como requisito. |

---

## Agrupación oficial por capacidad (1.7.1)

Transcripción literal de la tabla «Agrupación de los requisitos funcionales por capacidad».

| Capacidad | Requisitos funcionales | Qué demuestra el prototipo | Requisitos no funcionales asociados | Actividades |
|---|---|---|---|---|
| Ingesta de datos | RF-05 a RF-07, RF-09, RF-10, RF-32 y RF-33 | Simulación periódica de telemetría, recepción mediante API protegida y almacenamiento en SQL y NoSQL. | RNF-04, RNF-09, RNF-13, RNF-26 | 3, 6, 7, 8 |
| Autenticación y control de acceso (JWT) | RF-01 a RF-04 y RF-32 | Inicio y cierre de sesión, roles y permisos; JWT para los emisores de telemetría. | RNF-01, RNF-03, RNF-08, RNF-24 | 8, 9 |
| Detección mediante inteligencia artificial | RF-17 a RF-21 | Clasificación normal/anómalo, modelos SVM, KNN y redes neuronales, métricas y almacenamiento de resultados. | RNF-10, RNF-21 | 11, 14, 18 |
| Generación de alertas | RF-22 a RF-27 | Alertas por nivel de riesgo, estado de investigación, observaciones e historial. | RNF-17 | 10, 17, 18 |
| Registros y trazabilidad | RF-11 a RF-16 y RF-30 | Historial de mediciones y eventos, registro de accesos y consulta por fecha, dispositivo y tipo. | RNF-05, RNF-12, RNF-14 | 4, 8, 10, 12, 16 |
| Visualización y reportes | RF-08, RF-28, RF-29 y RF-31 | Dashboard, estadísticas de anomalías y exportación a CSV o PDF. | RNF-07, RNF-15 a RNF-18 | 5, 9, 10, 16, 18 |

> **Pendiente de validación (texto oficial de 1.7.1).** RF-32 especifica JWT para los emisores de telemetría, mientras que RF-01 define el inicio de sesión mediante usuario y contraseña. El equipo debe confirmar si las sesiones del dashboard también utilizarán tokens JWT; el diseño de la API (actividad 8) deberá reflejar esa decisión.

Esta agrupación asigna actividades por capacidad y **no contradice** la matriz de 1.7.3, que las asigna por requisito: son dos tablas distintas del mismo documento.

---

## Agrupación oficial por atributo de calidad (1.7.2)

Transcripción literal de la tabla «Agrupación de los requisitos no funcionales por atributo de calidad».

| Atributo | Requisitos | Enfoque en el prototipo | Actividades |
|---|---|---|---|
| Escalabilidad en la nube | RNF-19, RNF-20, RNF-21 y RNF-27 | Arquitectura modular que permite agregar sensores, variables y modelos, y desplegarse en servicios de nube de pruebas. | 2, 3, 13 |
| Tiempos de respuesta | RNF-07, RNF-08, RNF-09, RNF-10 y RNF-26 | Dashboard en 3 s, consulta en 2 s, análisis por IA en 2 s e ingesta en menos de 500 ms, medidos bajo condiciones de prueba. | 13, 20 |
| Disponibilidad y continuidad | RNF-11, RNF-12, RNF-13 y RNF-14 | Operación continua de al menos 2 horas en pruebas, registro de errores, reintentos e integridad de los registros. | 13, 20 |
| Seguridad | RNF-01 a RNF-06, RNF-23 y RNF-24 | Contraseñas con hash seguro, HTTPS, roles, validación de entradas, auditoría, secretos fuera del código y datos simulados. | 4, 8, 12 |
| Usabilidad, documentación y datos | RNF-15 a RNF-18, RNF-22 y RNF-25 | Interfaz comprensible y adaptable, alertas diferenciadas, documentación técnica y registro del tratamiento de datos. | 5, 9, 22, 24 |

> **Advertencia oficial de 1.7.2.** Los umbrales cuantitativos de rendimiento, disponibilidad y continuidad indicados en esta sección son objetivos iniciales de aceptación para el prototipo. Su cumplimiento deberá comprobarse mediante pruebas controladas y documentarse; no deben interpretarse como mediciones ya obtenidas en producción.

---

## Actividades y responsables oficiales

La siguiente tabla reproduce las 14 filas de la matriz de la sección 1.7.3 y sirve para verificar que las columnas anteriores no inventan asignaciones. Cuando un requisito aparece en más de una fila (RF-09 y RNF-17), se conservan ambas.

Transcripción literal de la tabla; los paréntesis descriptivos forman parte de la celda «Requisitos» en la fuente y se conservan.

| Fila | Requisitos | Actividades | Responsables |
|---|---|---|---|
| 1 | RF-01 a RF-04, RNF-01, RNF-03, RNF-24 (sesión, roles, permisos y protección de credenciales) | 8, 9 | Diego; Jonathan (accesos y permisos); Josue (pantallas de acceso) |
| 2 | RF-05 a RF-07, RF-09, RNF-09, RNF-19, RNF-23 (simulación y generación periódica de datos) | 7 | Oliver |
| 3 | RF-32, RF-33, RNF-26, RNF-27 (ingesta mediante API, almacenamiento SQL/NoSQL, tiempo de ingesta y despliegue en nube) | 3, 6, 8 | Jonathan; Diego |
| 4 | RF-08, RF-09 (visualización y actualización), RNF-07, RNF-15 a RNF-18 (interfaz, adaptabilidad y accesibilidad) | 5, 9, 16 | Josue; Marianna; Jeysi; Diego (integración) |
| 5 | RF-10, RF-15 (sensor sin transmisión y alteraciones simuladas) | 8, 12 | Diego; Jeysi |
| 6 | RF-11, RF-16, RF-25, RF-30 (consulta de historiales y filtros) | 10, 16 | Diego; Jonathan; Josue |
| 7 | RF-12 a RF-14, RNF-05, RNF-12 (eventos de seguridad, accesos y registros de acciones) | 4, 8, 12 | Jeysi; Jonathan; Diego |
| 8 | RF-17 a RF-21, RNF-10, RNF-21 (procesamiento, clasificación y evaluación con IA) | 11, 14, 18 | Oliver; Josue (visualización de resultados) |
| 9 | RF-22 a RF-24, RF-26, RF-27, RNF-17 (generación, clasificación, estado y observaciones de alertas) | 17, 10, 18 | Oliver; Diego; Josue |
| 10 | RF-28, RF-29, RF-31 (reportes, estadísticas y exportación) | 10, 18 | Diego; Jonathan; Josue |
| 11 | RNF-02, RNF-04, RNF-06, RNF-13, RNF-14 (comunicación protegida, validación, secretos e integridad) | 3, 4, 8 | Diego; Jeysi; Jonathan |
| 12 | RNF-08, RNF-11 (rendimiento y continuidad en pruebas) | 13, 20 | Diego (coordina); responsables de componente |
| 13 | RNF-20 (código modular) | 2, 13 | Jonathan; Diego |
| 14 | RNF-22, RNF-25 (documentación técnica y del tratamiento de datos) | 22, 24 | Marianna (genera y consolida); cada responsable aporta; Diego revisa |

**Cobertura de la matriz oficial:** las 14 filas cubren los **33 RF** y los **27 RNF**. No hay requisitos sin fila.

**Datos no disponibles:**

- La fuente no asigna prioridad a los RNF; se indica «No indicada».
- Los números de la columna «Actividades» corresponden al cronograma de la sección 2.5, que no forma parte de esta línea base y no se reproduce aquí.

---

## Precisiones técnicas de RF-26, RF-27 y RF-33 (propuesta sujeta a validación)

> **Texto oficial de 1.7.1.** Las siguientes precisiones desarrollan el planteamiento técnico de estos tres requisitos sin modificar su redacción oficial ni agregar requisitos nuevos. Todo lo identificado como propuesta técnica es una propuesta del equipo, no una decisión aprobada, y debe validarse durante el diseño de las bases de datos (actividad 6), la API (actividad 8), los servicios backend (actividad 10) y el motor de alertas (actividad 17).

**Regla de lectura aplicada en este documento:** lo marcado como *oficial* es definición del requisito; lo marcado como *propuesta* **no está aprobado** y no se ha convertido en decisión, enum ni contrato.

### RF-26: estados de la alerta

*Oficial:* «El seguimiento de una alerta se representa únicamente con los tres estados oficiales: pendiente, en investigación y atendida; no se incorporan estados adicionales. Los tres resultan suficientes para el alcance del prototipo porque el nivel de riesgo (RF-23) es un atributo independiente del estado, y las observaciones (RF-27) documentan el avance de la investigación sin necesidad de estados intermedios.»

*Propuesta técnica (pendiente):* «toda alerta generada según RF-22 se registra inicialmente como pendiente; pasa a en investigación cuando una persona analista inicia su revisión y a atendida cuando concluye. Cada cambio de estado puede registrarse con su autor, fecha y hora, en línea con RNF-05.»

### RF-27: observaciones de investigación

*Propuesta técnica (pendiente):* «cada observación se almacena como un registro independiente asociado a una única alerta, de modo que una misma alerta pueda acumular varias observaciones durante su investigación (relación de una alerta a muchas observaciones).» Cada observación conserva:

- la alerta a la que corresponde, para mantener el vínculo entre la observación y la alerta;
- el contenido de la observación, en texto;
- el autor, que corresponde al usuario autenticado que la registra;
- la fecha y la hora de registro, asignadas por el sistema.

«El historial de observaciones de una alerta se consulta en orden cronológico desde el detalle de la alerta en el dashboard (actividad 18), a través de los servicios backend (actividad 10). Las observaciones son independientes del estado de la alerta: registrar una observación no modifica el estado, y cambiar el estado (RF-26) no crea una observación. Tampoco forman parte de los resultados de los modelos de IA ni de su procesamiento.»

### RF-33: distribución del almacenamiento en PostgreSQL y MongoDB

*Oficial (composición de la línea base):* «El proyecto utiliza PostgreSQL como base SQL y MongoDB como base NoSQL; no se incorporan otras bases de datos. El requisito exige almacenar las cuatro categorías de información en bases SQL y NoSQL.»

*Propuesta técnica (pendiente):* «se asigna a cada categoría una función en ambas: PostgreSQL conserva los registros estructurados que requieren integridad, relaciones y consultas por filtros, y MongoDB conserva los datos originales o detallados de estructura variable, útiles para el histórico y el análisis.»

Transcripción de la tabla oficial «Propuesta de distribución de datos entre PostgreSQL y MongoDB (RF-33)»:

| Categoría | PostgreSQL (SQL) | MongoDB (NoSQL) | Justificación técnica |
|---|---|---|---|
| Telemetría | Registro estructurado de cada medición: sensor o dispositivo, variable, valor y marca de tiempo. Sustenta la consulta por sensor y periodo (RF-11), los reportes (RF-28) y las estadísticas (RF-29). | Mensaje original recibido por la API de ingesta (carga completa del emisor), como registro histórico sin transformar y fuente de los datos que consumen los modelos de IA. | Las consultas por sensor y periodo requieren campos tipados e índices; el mensaje original puede variar según el emisor y conviene conservarlo íntegro. |
| Eventos | Evento de seguridad con campos comunes: fecha y hora, dispositivo, tipo y descripción. Permite consultar por fecha, dispositivo y tipo (RF-16 y RF-30) y enlazar el evento con la alerta que lo origina. | Detalle del evento con atributos propios de cada tipo (accesos fallidos, alteración de datos, pérdida de comunicación), cuya estructura no es uniforme. | Los campos comunes se filtran mejor en SQL; los atributos variables por tipo de evento se almacenan sin esquema fijo en NoSQL. |
| Resultados de los modelos de IA | Resultado por registro analizado: clasificación normal o anómala (RF-18), modelo evaluado, fecha y referencia al registro de origen; métricas de evaluación resumidas para su comparación (RF-21). | Salida completa de cada modelo (SVM, KNN y redes neuronales): puntuaciones, parámetros y métricas detalladas, con estructura distinta según el modelo. | La comparación entre modelos y su relación con alertas requieren integridad referencial; la salida detallada varía por modelo y se adapta a documentos (RF-20). |
| Alertas | Registro principal de la alerta: estado (RF-26), nivel de riesgo (RF-23), fecha, hora, dispositivo y descripción (RF-24), referencias al evento y al resultado de modelo que la originaron. Incluye las observaciones de investigación (RF-27) como registros relacionados. | Instantánea de contexto de la alerta: telemetría, evento y resultado de modelo asociados en el momento de generarla, para análisis posterior de la investigación. | El estado, el historial (RF-25) y las observaciones exigen integridad y consulta cronológica, por lo que PostgreSQL es el registro de referencia; MongoDB conserva el contexto sin alterar la alerta. |

> **Pendiente de validación (texto oficial de 1.7.1).** (1) El equipo debe confirmar las transiciones permitidas entre los tres estados de RF-26 (por ejemplo, si una alerta atendida puede volver a en investigación) y qué roles pueden cambiar el estado y registrar observaciones. (2) Debe definirse si las observaciones podrán editarse o solo agregarse; se propone conservarlas sin sobrescritura para mantener un historial confiable. (3) RF-33 puede interpretarse como almacenamiento de cada categoría en ambas bases, que es la lectura adoptada en la tabla, o como reparto de las categorías entre una base y otra; el equipo debe confirmar la interpretación y reflejarla en el diseño de las bases de datos (actividad 6) y de la API (actividad 8).

---

## Trazabilidad de estados: anomalía y alerta

No son el mismo ciclo de vida y no deben sustituirse entre sí.

| Concepto | Estados actuales en el contrato | Requisito aplicable | Observación |
|---|---|---|---|
| Anomalía (`Anomaly.status`) | `new`, `reviewed`, `dismissed` | RF-17, RF-18, RF-20 | Ciclo interno de detección. No es el estado oficial de una alerta. |
| Alerta (`AlertStatus`) | `open`, `acknowledged`, `resolved`, `dismissed` | RF-26 | Debe alinearse con **pendiente**, **en investigación** y **atendida**. Nomenclatura y transiciones pendientes. |
| Observaciones de alerta | Solo `resolution_note` | RF-27 | No hay historial ni autor/fecha por observación. Estructura pendiente. |

---

## Decisiones que permanecen abiertas

| Tema | Requisitos afectados | Estado |
|---|---|---|
| Interpretación del almacenamiento SQL/NoSQL | RF-33 | Abierta según la fuente. PostgreSQL + MongoDB es la composición oficial y no se añaden otras bases; falta confirmar si cada categoría se almacena en ambas bases (lectura adoptada en la tabla oficial) o si las categorías se reparten entre una y otra. También quedan abiertos retención, borrado y auditoría. `arquitectura_api.md` línea 7 aún niega MongoDB: contradicción documental detectada, no corregida en este bloque. |
| Transiciones y roles de los estados de alerta | RF-26 | Abierta y marcada «Pendiente de validación» en la fuente. Los tres estados oficiales están fijados; faltan transiciones permitidas y roles habilitados. |
| Estructura e historial de observaciones | RF-27 | Abierta y marcada «Pendiente de validación» en la fuente. `resolution_note` no se considera suficiente; falta definir si las observaciones se editan o solo se agregan. |
| Semántica de cierre de sesión | RF-02 | Abierta. No hay operación de logout ni revocación. |
| Exposición de métricas y estadísticas | RF-21, RF-29 | Abierta. No hay recurso en el contrato. |
| Identidad y permisos de emisores de telemetría | RF-32; armonización con RF-01 | Abierta. JWT Bearer existe, pero el modelo de emisor no está definido. |
| Autenticación WebSocket y su relación con JWT | RNF-03, RF-32; `websocket.md` | Abierta. Cookie, token de un solo uso o Bearer no están decididos. |
| Roles, permisos y scopes | RF-03, RF-04, RNF-03, RNF-24 | Abierta. Los nombres actuales son propuesta. |
| Variables, unidades, rangos y escenarios | RF-06, RF-07, RNF-19 | Abierta. |
| Persistencia y parámetros de simulación | RF-05, RF-09 | Abierta. Incluye `interval_ms`. |
| Ingestión: actor, idempotencia, atomicidad, tasa y retención | RF-32, RNF-13, RNF-26 | Abierta. |
| Definición de anomalía, umbrales y correlación | RF-17 a RF-22 | Abierta. |
| Formato, contenido y retención de reportes | RF-28, RF-31 | Abierta. RF-31 exige CSV o PDF. |
| Metas de rendimiento y continuidad | RNF-07, RNF-08, RNF-10, RNF-11, RNF-26 | Abierta. Son objetivos de aceptación, no resultados. |
| Modelado AsyncAPI y canales | `websocket.md`; RNF-03 | Abierta. |

---

## Limitaciones de esta matriz

1. La evidencia se limita a `docs/08_api/` y a los diagramas; no se revisó frontend, backend ni base de datos.
2. No se ejecutaron validadores de OpenAPI ni AsyncAPI; la cobertura es documental, no validada.
3. No se afirma implementación, prueba ni cumplimiento de umbrales.
4. La celda de responsables de RNF-22 y RNF-25 quedó resuelta con la fuente oficial de 1.7.3: «Marianna (genera y consolida); cada responsable aporta; Diego revisa».
5. La prioridad de los RNF no está indicada en la fuente.
6. Las referencias a «decisión 8», «decisión 11», etc. remiten a `decisiones_pendientes.md`; los temas que aún no tienen número en ese archivo se describen por título, sin inventar numeración.
7. Las precisiones técnicas de RF-26, RF-27 y RF-33 se transcriben como propuestas: no son decisiones aprobadas y este documento no las convierte en enums, campos ni contratos.
