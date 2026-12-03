db = db.getSiblingDB("db_ecommerce_nosql");

// Vista 1: Resumen de calificaciones por activo/producto de PostgreSQL
db.createView("vw_resumen_calificaciones_productos", "col_products_reviews", [
  { $match: { estado: "publicado" } },
  {
    $group: {
      _id: "$pg_product_id",
      total_resenas: { $sum: 1 },
      promedio_calificacion: { $avg: "$calificacion" },
      calificacion_maxima: { $max: "$calificacion" },
      calificacion_minima: { $min: "$calificacion" }
    }
  },
  { $sort: { promedio_calificacion: -1 } }
]);

// Vista 2: Envíos activos (no entregados) para monitoreo logístico
db.createView("vw_envios_en_curso", "col_shipment_tracking", [
  { $match: { estatus_actual: { $ne: "entregado" } } },
  {
    $project: {
      _id: 0,
      numero_guia: 1,
      pg_user_id: 1,
      pg_product_id: 1,
      paqueteria: 1,
      estatus_actual: 1,
      ultimo_evento: { $arrayElemAt: ["$historial_eventos", -1] },
      fecha_estimada: 1
    }
  }
]);

// Vista 3: Auditoría de operaciones por colección y estado
db.createView("vw_auditoria_logs", "col_logs", [
  {
    $group: {
      _id: { coleccion: "$coleccion", operacion: "$operacion", estado: "$estado" },
      total_eventos: { $sum: 1 },
      ultimo_registro: { $max: "$fecha_hora" }
    }
  }
]);

print("=== CONSULTANDO VISTA vw_resumen_calificaciones_productos ===");
printjson(db.vw_resumen_calificaciones_productos.find().toArray());
print("=== CONSULTANDO VISTA vw_envios_en_curso ===");
printjson(db.vw_envios_en_curso.find().toArray());
