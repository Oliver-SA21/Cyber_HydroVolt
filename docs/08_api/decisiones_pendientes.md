# Decisiones pendientes antes de programar

1. Facilitar los documentos fuente RF-01…RF-31 y RNF-01…RNF-25 y vincularlos endpoint por endpoint; hoy no están en el repo.
2. Aprobar roles, permisos, scopes de recurso, alta de usuario y reglas de administración; README no define roles.
3. Aprobar responsables de los seis integrantes; README sólo trae nombres.
4. Definir variables del proceso simulado, unidades, rangos, escenarios y tipo de cada sensor. No fijar umbrales de planta por analogía.
5. Decidir si `simulation` requiere endpoints persistentes, qué parámetros permite y si sólo existe una sesión activa.
6. Aprobar ingestión: actor/origen, clave de idempotencia, atomicidad parcial o total, tamaño/tasa y retención.
7. Definir qué genera anomalía, umbrales, versión de detector, revisión humana y correlación/deduplicación de alertas.
8. Confirmar PostgreSQL como almacenamiento único de MVP (README menciona SQL y NoSQL como áreas previstas; solicitud actual prohíbe MongoDB obligatorio), retención, borrado y auditoría.
9. Aprobar expiración JWT, almacenamiento de secretos, refresh/revocación y transporte de token WS para despliegue esperado.
10. Fijar límites/tasas WebSocket, replay, orden de eventos y política de desconexión.
11. Definir tipos, contenido, tamaño, generación asíncrona, formato y retención de reportes.
12. Acordar CORS, TLS, límites HTTP, logging, política de errores y metas de disponibilidad/rendimiento una vez disponibles RNF.
13. Validar la tabla AsyncAPI como contrato de transporte; OpenAPI/AsyncAPI deben modificarse juntos al cambiar modelos.

Las rutas y nombres actuales son una propuesta trabajable para revisión, no decisiones ya aceptadas.
