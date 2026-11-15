# Decisiones pendientes antes de programar

1. La línea base RF-01…RF-33 y RNF-01…RNF-27 corresponde a las secciones **1.7.1, 1.7.2 y 1.7.3** del documento oficial y ya se reproduce íntegra en `matriz_trazabilidad.md` (requisitos, prioridades, agrupaciones, matriz de actividades y responsables, y precisiones de RF-26, RF-27 y RF-33). Queda pendiente incorporar el documento fuente al repositorio versionado —no se copió en el Bloque 2D— y completar el mapeo endpoint por endpoint.
2. Aprobar roles, permisos, scopes de recurso, alta de usuario y reglas de administración; README no define roles.
3. **[Resuelto en el Bloque 2D]** La celda truncada de responsables de RNF-22 y RNF-25 quedó confirmada con la fuente oficial de 1.7.3: «Marianna (genera y consolida); cada responsable aporta; Diego revisa». La matriz recoge los responsables de las 14 filas sin inferencias.
4. Definir variables del proceso simulado, unidades, rangos, escenarios y tipo de cada sensor. No fijar umbrales de planta por analogía.
5. Decidir si `simulation` requiere endpoints persistentes, qué parámetros permite y si sólo existe una sesión activa.
6. Aprobar ingestión: actor/origen, clave de idempotencia, atomicidad parcial o total, tamaño/tasa y retención.
7. Definir qué genera anomalía, umbrales, versión de detector, revisión humana y correlación/deduplicación de alertas.
8. RF-33: **composición resuelta** — PostgreSQL como base SQL y MongoDB como base NoSQL, sin otras bases de datos. Lo que sigue abierto es la **interpretación** del requisito: si cada una de las cuatro categorías (telemetría, eventos, resultados de modelos y alertas) se almacena en ambas bases —lectura adoptada en la tabla de 1.7.1— o si las categorías se reparten entre una y otra. La fuente exige confirmarlo y reflejarlo en el diseño de las bases de datos (actividad 6) y de la API (actividad 8). Quedan también abiertos retención, borrado y auditoría. **Contradicción documental pendiente:** `arquitectura_api.md` línea 7 afirma «No se requieren MongoDB, Redis, TensorFlow ni Docker en el MVP»; no se corrigió en el Bloque 2D por no estar autorizado ese archivo.
9. Aprobar expiración JWT, almacenamiento de secretos, refresh/revocación y transporte de token WS para despliegue esperado.
10. Fijar límites/tasas WebSocket, replay, orden de eventos y política de desconexión.
11. Definir tipos, contenido, tamaño, generación asíncrona, formato y retención de reportes.
12. Acordar CORS, TLS, límites HTTP, logging, política de errores y metas de disponibilidad/rendimiento; los RNF ya están disponibles como objetivos de aceptación y deben verificarse con pruebas documentadas.
13. Validar la tabla AsyncAPI como contrato de transporte; OpenAPI/AsyncAPI deben modificarse juntos al cambiar modelos.

Las rutas y nombres actuales son una propuesta trabajable para revisión, no decisiones ya aceptadas.
