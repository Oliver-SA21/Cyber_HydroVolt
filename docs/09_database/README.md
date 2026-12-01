# Modelo de datos recuperado — Cyber-HydroVolt

**Estado: material de referencia, no ejecutado.** Esta carpeta contiene los activos de base
de datos recuperados de la rama `origin/Jonathan_240603`. Se conservan como referencia para
el desarrollo y la correspondencia con el ORM del API. No se ha ejecutado ningún script ni
migración, y no se ha modificado ninguna base de datos.

## Contenido

| Archivo | Tipo | Descripción |
| --- | --- | --- |
| [`sql/db_cyber_hydrovolt.sql`](sql/db_cyber_hydrovolt.sql) | PostgreSQL | Esquema completo (tipos, tablas, restricciones, triggers, funciones, procedimientos e inserciones demo). |
| [`mongodb/telemetria_sensores.json`](mongodb/telemetria_sensores.json) | MongoDB | Documento de muestra recuperado de otra rama; no corresponde a la colección que escribe el API. |
| [`mongodb/modelos_entrenamiento.json`](mongodb/modelos_entrenamiento.json) | MongoDB | Documento de muestra recuperado de otra rama; declara un stack de IA que el API no usa. |
| [`mongodb/predicciones_resultados.json`](mongodb/predicciones_resultados.json) | MongoDB | Documento de muestra recuperado de otra rama; no corresponde a la colección que escribe el API. |
| [`mongodb/analisis_contexto.json`](mongodb/analisis_contexto.json) | MongoDB | Documento de muestra **vigente** de `analysis_contexts`, generado a partir de `backend/mongodb.py`. |
| [`diccionario_datos_cyber_hydrovolt.html`](diccionario_datos_cyber_hydrovolt.html) | HTML | Diccionario de datos interactivo (45 tablas, 37 enums, 83 columnas FK). |
| [`diagrama_eer_cyber_hydrovolt.html`](diagrama_eer_cyber_hydrovolt.html) | HTML | Diagrama entidad-relación interactivo con el mismo conjunto de datos. |

Los dos HTML son autocontenidos: se abren directamente en el navegador y no requieren
servidor ni conexión.

## Procedencia y verificación

Los seis archivos se extrajeron de `origin/Jonathan_240603` (`3f1c8c7`) sin fusionar la
rama. Se copiaron a esta carpeta porque en la rama original vivían en
`backend/database/postgresql/`, `backend/database/mongodb/`, `backend/Diccionario de datos/`
y `backend/EER/`; la ruta `backend/database/` habría chocado con el módulo
`backend/database.py` del API.

La copia se verificó comparando el hash del blob de Git del archivo local con el del
archivo remoto; los seis coinciden (`MATCH`).

| Archivo local | Blob en `origin/Jonathan_240603` |
| --- | --- |
| `sql/db_cyber_hydrovolt.sql` | `d26076db5bcc69bf08a1ec55d062b902eb12eaf1` |
| `mongodb/telemetria_sensores.json` | `c60e365f11654dbb70d56d03b0a75dba474a119e` |
| `mongodb/modelos_entrenamiento.json` | `7b2cae7b521832be091da7ab25ca088b89715992` |
| `mongodb/predicciones_resultados.json` | `0a3f70d5337610826cf4056ebf2d52cbb73303f1` |
| `diccionario_datos_cyber_hydrovolt.html` | `94b19c0b713f648bff2a711032314b7794608687` |
| `diagrama_eer_cyber_hydrovolt.html` | `f57d4576b09c06d07a0208843d51ed82ea73a378` |

## Advertencias

- **No ejecutar** `sql/db_cyber_hydrovolt.sql` sobre ninguna instancia. No es una migración
  versionada: crea tipos y tablas sin `IF NOT EXISTS` en la mayoría de los casos y realiza
  inserciones demo.
- El script **no crea la base de datos** ni fija `search_path`; se ejecuta contra una base
  ya existente y en el esquema por defecto.
- Las contraseñas demo de `tb_users` son el literal `'HASH'`, no hashes Argon2id.
- El esquema físico **no coincide** con el ORM del API. No se debe asumir que uno reemplaza
  al otro; la elección del modelo oficial y la correspondencia de identificadores siguen
  pendientes en [`docs/08_api/decisiones_pendientes.md`](../08_api/decisiones_pendientes.md)
  (punto 18).
- Los tres JSON recuperados (`telemetria_sensores`, `modelos_entrenamiento` y
  `predicciones_resultados`) son **documentos históricos de otra rama**, no el esquema del
  API. Se conservan por trazabilidad. El documento que el API escribe realmente está
  descrito en `backend/mongodb.py` y ejemplificado en `mongodb/analisis_contexto.json`:
  colección `analysis_contexts`, con `schema_version`, referencias a `anomaly_id`,
  `measurement_id`, `sensor_id` y `device_id`, y las estadísticas de la ventana. La
  integración sigue sin validarse contra un servidor real; RF-33 sigue sin cumplirse.
- La validación contra un PostgreSQL real está pendiente: en este entorno no hay servidor
  ni cliente `psql`, por lo que el SQL no se ha ejecutado ni comprobado por el motor.
- Las decisiones de modelo, correspondencia entre capas, retención y validación de MongoDB
  siguen abiertas en [`docs/08_api/decisiones_pendientes.md`](../08_api/decisiones_pendientes.md)
  (puntos 8, 18 y 21).
