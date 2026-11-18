# Contrato de API Cyber-HydroVolt

**Estado: propuesta de diseño en revisión. Existe una implementación de referencia en
`backend/` que respeta este contrato; las decisiones marcadas como pendientes siguen sin
aprobarse.**

Esta documentación define el contrato REST + WebSocket previsto para el prototipo académico de central hidroeléctrica simulada. La línea base de requisitos es la sección 1 del documento del proyecto Cyber-HydroVolt: **33 requisitos funcionales (RF-01 a RF-33)** y **27 no funcionales (RNF-01 a RNF-27)**, con sus actividades y responsables. Esa especificación no está versionada en este repositorio, que tampoco contiene la arquitectura aprobada ni el modelo relacional. La matriz de trazabilidad recoge la línea base y la evidencia documental disponible.

## Documentos

- [Arquitectura](arquitectura_api.md), [endpoints](endpoints.md), [autenticación](autenticacion.md), [WebSocket](websocket.md).
- [Modelos](modelos_datos.md), [contratos JSON](contratos_json.md), [errores](codigos_error.md), [reglas](reglas_negocio.md), [trazabilidad](matriz_trazabilidad.md), [decisiones pendientes](decisiones_pendientes.md).
- Contratos máquina: [OpenAPI 3.1](openapi.yaml) y [AsyncAPI 3.0](asyncapi.yaml).
- Mermaid: `docs/03_architecture/diagrams/`.

Las rutas y modelos son propuestas contractuales. La alineación del contrato con los 60 requisitos, los umbrales físicos y la matriz formal de autorización requieren revisión del equipo antes de considerarse definitivos. Los ejemplos son ilustrativos, no datos reales.

## Visores y validación local

Los visores son estáticos y se ejecutan en el propio equipo. No necesitan backend,
contenedores ni un servicio de documentación alojado. Requieren Node.js 24 y npm; la
primera validación o renderizado descarga Redocly CLI y AsyncAPI CLI en la caché de npm
del usuario, por lo que necesita acceso inicial a npm Registry. Después pueden ejecutarse
sin red, salvo que se borre esa caché. Los contratos no se envían a servicios externos.

### Windows PowerShell

Ejecutar desde la raíz del repositorio:

```powershell
npm.cmd --prefix docs/08_api/local-viewer ci
npm.cmd --prefix docs/08_api/local-viewer run validate
npm.cmd --prefix docs/08_api/local-viewer run render:asyncapi
npm.cmd --prefix docs/08_api/local-viewer run serve
```

Deja esa terminal abierta mientras consultes los visores. Para detener el servidor, pulsa `Ctrl+C`.

### Git Bash

Ejecutar desde la raíz del repositorio:

```bash
npm --prefix docs/08_api/local-viewer ci
npm --prefix docs/08_api/local-viewer run validate
npm --prefix docs/08_api/local-viewer run render:asyncapi
npm --prefix docs/08_api/local-viewer run serve
```

Detén el servidor con `Ctrl+C` en esa terminal.

### Direcciones y puertos

- Swagger UI: <http://localhost:8080/docs/08_api/local-viewer/>. Carga `openapi.yaml`
  original en solo lectura y permite enviar operaciones al backend local en
  <http://localhost:8000>. Abre el visor con `localhost` (no `127.0.0.1`) para que la
  cookie `session`, emitida por AUTH-01, se envíe en las peticiones.
- Visor AsyncAPI: <http://localhost:8080/docs/08_api/asyncapi-site/>. Explora el documento
  generado localmente desde `asyncapi.yaml`.
- Ambos se sirven desde `127.0.0.1:8080`; no se abren puertos de red externos.

`validate` ejecuta Redocly CLI `2.79.0` con reglas mínimas sobre `openapi.yaml` y AsyncAPI
CLI `6.3.1` sobre `asyncapi.yaml`. El `localhost` del servidor de ejemplo OpenAPI puede
causar una advertencia de estilo, no un error de especificación. La sugerencia de actualizar
a AsyncAPI 3.1.0 se suprime de forma explícita: el contrato se mantiene en 3.0.0 porque la
plantilla HTML fijada `3.5.6` declara soporte para AsyncAPI 3.0. `render:asyncapi` genera
`asyncapi-site/`, directorio ignorado por Git. Después de cambiar `asyncapi.yaml`, vuelve a
ejecutar `render:asyncapi` y recarga el navegador. Swagger UI carga el YAML al abrirse o
recargarse; `npm run serve` descarga una sola vez los activos de Swagger UI `5.35.0` a
`local-viewer/vendor/`, también ignorado por Git, y los sirve localmente. Para que
"Try it out" funcione, el backend debe estar en ejecución y su CORS debe incluir el origen
del visor.

### Solución de problemas

- `npm` no se reconoce en PowerShell: usa `npm.cmd`, como en los comandos anteriores; Node.js debe estar instalado.
- `EADDRINUSE` al iniciar el servidor: el puerto 8080 ya está ocupado. Cierra el proceso local que lo utiliza o ejecuta `PORT=8090 npm run serve` en Git Bash; en PowerShell usa `$env:PORT = '8090'; npm.cmd --prefix docs/08_api/local-viewer run serve`. Después cambia `:8080` por `:8090` en las direcciones.
- No aparecen canales o mensajes actualizados: vuelve a generar AsyncAPI y recarga la página.
- Falla la primera validación o renderizado: comprueba el acceso a npm Registry y que la caché de npm del usuario sea escribible. El visor no instala dependencias locales.
- No se descargan los activos de Swagger UI: ejecuta `npm.cmd --prefix docs/08_api/local-viewer run swagger:assets` y comprueba el acceso a jsDelivr; después `npm run serve` los sirve desde `vendor/`.
- Un contrato no valida: Redocly o AsyncAPI CLI imprimen archivo, ruta y línea. Revisa ese punto y corrige deliberadamente el YAML; la validación no lo modifica.
- Swagger UI no puede autenticarse: abre el visor con `http://localhost:8080` y confirma que el backend escucha en `http://localhost:8000`.
