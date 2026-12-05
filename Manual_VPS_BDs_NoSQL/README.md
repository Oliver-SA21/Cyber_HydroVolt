# Arquitectura Híbrida SQL + NoSQL (Cyber HydroVolt - Unidad 2)

Despliegue unificado en VPS mediante Docker Compose que integra **PostgreSQL 17** (`db_cyber_hydrovolt`) con **MongoDB 7.0** (`db_ecommerce_nosql`), administración web (**pgAdmin 4** y **Mongo Express**) y una **API GraphQL** con Apollo Server.

## Servicios y Puertos
| Servicio | Contenedor | Puerto Host | Descripción |
| :--- | :--- | :---: | :--- |
| PostgreSQL 17 | `postgres_240272` | `40272` | Base relacional (`db_cyber_hydrovolt`) |
| pgAdmin 4 | `pgadmin_240272` | `50272` | Administración visual de PostgreSQL |
| MongoDB 7.0 | `mongodb_240272` | `50273` | Base documental con autenticación (`--auth`) y JSON Schema |
| Mongo Express | `mongo_express_240272` | `50274` | Administración visual de colecciones NoSQL |
| API GraphQL | `graphql_240272` | `50275` | Endpoint Apollo Server con trazabilidad en `col_logs` |
