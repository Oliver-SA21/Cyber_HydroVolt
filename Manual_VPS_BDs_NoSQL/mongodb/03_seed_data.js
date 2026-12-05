db = db.getSiblingDB("db_ecommerce_nosql");

db.col_users_adress.insertMany([
  { pg_user_id: Int32(1), alias: "Casa Principal", calle: "Av. Benito Juárez", numero_ext: "104", colonia: "Centro", ciudad: "Xicotepec", estado: "Puebla", codigo_postal: "73080", pais: "México", es_principal: true, fecha_registro: new Date() },
  { pg_user_id: Int32(2), alias: "Oficina Arq", calle: "Calle Zaragoza", numero_ext: "45", colonia: "La Rivera", ciudad: "Xicotepec", estado: "Puebla", codigo_postal: "73080", pais: "México", es_principal: true, fecha_registro: new Date() },
  { pg_user_id: Int32(3), alias: "Departamento", calle: "Blvd. 5 de Mayo", numero_ext: "210", colonia: "Analco", ciudad: "Puebla", estado: "Puebla", codigo_postal: "72500", pais: "México", es_principal: true, fecha_registro: new Date() },
  { pg_user_id: Int32(4), alias: "Domicilio Norte", calle: "Calle Hidalgo", numero_ext: "88", colonia: "Centro", ciudad: "Huauchinango", estado: "Puebla", codigo_postal: "73160", pais: "México", es_principal: true, fecha_registro: new Date() },
  { pg_user_id: Int32(5), alias: "Residencia IA", calle: "Av. Universidad", numero_ext: "1000", colonia: "San José", ciudad: "Xicotepec", estado: "Puebla", codigo_postal: "73080", pais: "México", es_principal: true, fecha_registro: new Date() },
  { pg_user_id: Int32(6), alias: "Laboratorio Cyber", calle: "Calle Morelos", numero_ext: "12", colonia: "El Tabacal", ciudad: "Xicotepec", estado: "Puebla", codigo_postal: "73080", pais: "México", es_principal: true, fecha_registro: new Date() },
  { pg_user_id: Int32(7), alias: "Planta Operativa", calle: "Carretera Federal", numero_ext: "Km 4", colonia: "Necaxa", ciudad: "Juan Galindo", estado: "Puebla", codigo_postal: "73200", pais: "México", es_principal: true, fecha_registro: new Date() },
  { pg_user_id: Int32(8), alias: "Subestación Turno", calle: "Calle Reforma", numero_ext: "33", colonia: "Nuevo Necaxa", ciudad: "Juan Galindo", estado: "Puebla", codigo_postal: "73200", pais: "México", es_principal: true, fecha_registro: new Date() },
  { pg_user_id: Int32(1), alias: "Bodega Secundaria", calle: "Calle Independencia", numero_ext: "77", colonia: "Santa Cruz", ciudad: "Xicotepec", estado: "Puebla", codigo_postal: "73080", pais: "México", es_principal: false, fecha_registro: new Date() },
  { pg_user_id: Int32(5), alias: "Casa Familiar", calle: "Privada Las Flores", numero_ext: "9", colonia: "El Mirador", ciudad: "Poza Rica", estado: "Veracruz", codigo_postal: "93200", pais: "México", es_principal: false, fecha_registro: new Date() }
]);

db.col_products_reviews.insertMany([
  { pg_product_id: Int32(1), pg_user_id: Int32(1), calificacion: Int32(5), titulo: "Excelente rendimiento", comentario: "La central hidroeléctrica NEC-CH-01 opera con estabilidad total.", verificado: true, estado: "publicado", fecha_creacion: new Date() },
  { pg_product_id: Int32(1), pg_user_id: Int32(2), calificacion: Int32(4), titulo: "Muy buena telemetría", comentario: "Los sensores responden rápido, solo requiere calibración mensual.", verificado: true, estado: "publicado", fecha_creacion: new Date() },
  { pg_product_id: Int32(2), pg_user_id: Int32(3), calificacion: Int32(5), titulo: "Embalse en nivel óptimo", comentario: "El monitoreo del embalse principal NEC-EMB-01 es muy preciso.", verificado: true, estado: "publicado", fecha_creacion: new Date() },
  { pg_product_id: Int32(2), pg_user_id: Int32(4), calificacion: Int32(4), titulo: "Buen almacenamiento", comentario: "Capacidad adecuada para temporada de lluvias.", verificado: true, estado: "publicado", fecha_creacion: new Date() },
  { pg_product_id: Int32(3), pg_user_id: Int32(5), calificacion: Int32(5), titulo: "Turbina eficiente", comentario: "La unidad generadora NEC-UG-01 mantiene baja vibración.", verificado: true, estado: "publicado", fecha_creacion: new Date() },
  { pg_product_id: Int32(3), pg_user_id: Int32(6), calificacion: Int32(3), titulo: "Ruido moderado", comentario: "Funciona bien pero el aislamiento acústico puede mejorar.", verificado: true, estado: "publicado", fecha_creacion: new Date() },
  { pg_product_id: Int32(1), pg_user_id: Int32(7), calificacion: Int32(5), titulo: "Sin fallos en turno", comentario: "Operación continua durante toda la semana sin alertas críticas.", verificado: true, estado: "publicado", fecha_creacion: new Date() },
  { pg_product_id: Int32(2), pg_user_id: Int32(8), calificacion: Int32(4), titulo: "Compuertas seguras", comentario: "Respuesta inmediata ante apertura remota controlada.", verificado: true, estado: "publicado", fecha_creacion: new Date() },
  { pg_product_id: Int32(3), pg_user_id: Int32(1), calificacion: Int32(5), titulo: "Alta generación MW", comentario: "Superó las expectativas de generación en hora pico.", verificado: false, estado: "en_revision", fecha_creacion: new Date() },
  { pg_product_id: Int32(1), pg_user_id: Int32(4), calificacion: Int32(2), titulo: "Falsa alarma de sensor", comentario: "Se reportó un pico aislado que ya fue corregido en firmware.", verificado: true, estado: "oculto", fecha_creacion: new Date() }
]);

db.col_shipment_tracking.insertMany([
  { numero_guia: "CHV-100001", pg_user_id: Int32(1), pg_product_id: Int32(1), paqueteria: "DHL", estatus_actual: "entregado", historial_eventos: [{ ubicacion: "CDMX", descripcion: "Paquete recolectado", fecha: new Date() }, { ubicacion: "Xicotepec", descripcion: "Entregado en sitio", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100002", pg_user_id: Int32(2), pg_product_id: Int32(2), paqueteria: "FedEx", estatus_actual: "en_transito", historial_eventos: [{ ubicacion: "Monterrey", descripcion: "En ruta terrestre", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100003", pg_user_id: Int32(3), pg_product_id: Int32(3), paqueteria: "Estafeta", estatus_actual: "en_reparto", historial_eventos: [{ ubicacion: "Puebla", descripcion: "En vehículo de entrega local", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100004", pg_user_id: Int32(4), pg_product_id: Int32(1), paqueteria: "Logistica_Interna", estatus_actual: "preparando", historial_eventos: [{ ubicacion: "Almacén Central", descripcion: "Empaquetando refacciones", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100005", pg_user_id: Int32(5), pg_product_id: Int32(2), paqueteria: "DHL", estatus_actual: "entregado", historial_eventos: [{ ubicacion: "Xicotepec", descripcion: "Recibido por personal autorizado", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100006", pg_user_id: Int32(6), pg_product_id: Int32(3), paqueteria: "FedEx", estatus_actual: "incidencia", historial_eventos: [{ ubicacion: "Tulancingo", descripcion: "Retraso por clima en carretera", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100007", pg_user_id: Int32(7), pg_product_id: Int32(1), paqueteria: "Estafeta", estatus_actual: "entregado", historial_eventos: [{ ubicacion: "Necaxa", descripcion: "Entregado en caseta de control", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100008", pg_user_id: Int32(8), pg_product_id: Int32(2), paqueteria: "Logistica_Interna", estatus_actual: "en_transito", historial_eventos: [{ ubicacion: "Huauchinango", descripcion: "En traslado a subestación", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100009", pg_user_id: Int32(1), pg_product_id: Int32(3), paqueteria: "DHL", estatus_actual: "preparando", historial_eventos: [{ ubicacion: "Guadalajara", descripcion: "Guía generada", fecha: new Date() }], fecha_estimada: new Date() },
  { numero_guia: "CHV-100010", pg_user_id: Int32(5), pg_product_id: Int32(1), paqueteria: "FedEx", estatus_actual: "en_reparto", historial_eventos: [{ ubicacion: "Poza Rica", descripcion: "Próximo a entrega", fecha: new Date() }], fecha_estimada: new Date() }
]);

print("col_users_adress: " + db.col_users_adress.countDocuments());
print("col_products_reviews: " + db.col_products_reviews.countDocuments());
print("col_shipment_tracking: " + db.col_shipment_tracking.countDocuments());
