# Autenticación y autorización

Propuesta: OAuth2 password flow sólo para el prototipo académico; `POST /api/v1/auth/token` recibe username/password por TLS y devuelve access JWT firmado con clave externa a repositorio. python-jose valida firma, `iss`, `aud`, `sub`, `iat`, `exp`, `jti`; expiración propuesta 30 min. Argon2id para hash con parámetros de biblioteca revisados al implementar. No incluir secretos en ejemplos ni logs. HTTPS obligatorio fuera de localhost.

Sin refresh token en propuesta MVP: al expirar se vuelve a autenticar. Revocación antes de expiración no está resuelta sin estado; propuesta: comprobar usuario activo en cada operación y limitar vida del token. `401` por token ausente/malformado/expirado; `403` por principal válido sin permiso. No filtrar existencia de usuarios en login.

No existe rol definido en README. La matriz `admin`, `operator`, `analyst`, `viewer` es propuesta, no política aprobada. Permisos mínimos sugeridos: viewer lectura; analyst consulta y seguimiento de alertas/reportes; operator ingestión, simulación y catálogo operativo; admin gestión usuarios/configuración. Acordar si una persona tiene varios roles, alcance de propiedad y auditoría antes de implementación. No habilitar alta pública.

WebSocket: conexión con cookie segura HttpOnly preferida para navegador same-origin, o token de un solo uso obtenido por REST; evitar JWT en query string por exposición en logs. Subprotocolo `cyber-hydrovolt.v1`, autorización de cada suscripción y recurso. En cada mensaje verificar que el usuario sigue activo; si token vence cerrar 4401 y reconectar tras renovar. Nunca elevar privilegio por nombre de canal del cliente.
