# Contrato de API Cyber-HydroVolt

**Estado: propuesta de diseño para revisión; no implica implementación ni aprobación.**

Esta documentación define el contrato REST + WebSocket previsto para el prototipo académico de central hidroeléctrica simulada. La fuente disponible al redactar este contrato es el `README.md` raíz: establece telemetría simulada, análisis de anomalías, alertas, integración por API y ausencia de conexión a instalaciones reales. No están presentes las especificaciones RF-01…RF-31, RNF-01…RNF-25, arquitectura aprobada, modelo relacional ni asignaciones de trabajo. La matriz deja constancia de esa falta y no interpreta los identificadores.

## Archivos

- [Arquitectura](arquitectura_api.md), [endpoints](endpoints.md), [autenticación](autenticacion.md), [WebSocket](websocket.md).
- [Modelos](modelos_datos.md), [contratos JSON](contratos_json.md), [errores](codigos_error.md), [reglas](reglas_negocio.md), [trazabilidad](matriz_trazabilidad.md), [decisiones pendientes](decisiones_pendientes.md).
- Contratos máquina: [OpenAPI 3.1](openapi.yaml) y [AsyncAPI 3.0](asyncapi.yaml).
- Mermaid: `docs/03_architecture/diagrams/`.

Las rutas y modelos son propuestas contractuales derivadas del README y de la solicitud del equipo. RF/RNF, responsables, umbrales físicos y matriz formal de autorización requieren revisión del equipo antes de considerarse definitivos. Los ejemplos son ilustrativos, no datos reales.
