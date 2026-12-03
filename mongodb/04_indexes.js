db = db.getSiblingDB("db_ecommerce_nosql");

// Índices en col_users_adress
db.col_users_adress.createIndex({ pg_user_id: 1, es_principal: -1 }, { name: "idx_user_principal" });
db.col_users_adress.createIndex({ codigo_postal: 1 }, { name: "idx_cp" });

// Índices en col_products_reviews
db.col_products_reviews.createIndex({ pg_product_id: 1, estado: 1, calificacion: -1 }, { name: "idx_product_reviews_state" });
db.col_products_reviews.createIndex({ pg_user_id: 1 }, { name: "idx_review_user" });

// Índices en col_shipment_tracking
db.col_shipment_tracking.createIndex({ numero_guia: 1 }, { unique: true, name: "uk_numero_guia" });
db.col_shipment_tracking.createIndex({ pg_user_id: 1, estatus_actual: 1 }, { name: "idx_shipment_user_status" });

// Índices en col_logs
db.col_logs.createIndex({ fecha_hora: -1, coleccion: 1 }, { name: "idx_logs_fecha_coleccion" });
db.col_logs.createIndex({ usuario: 1, operacion: 1 }, { name: "idx_logs_usuario_op" });

print("=== ÍNDICES CREADOS ===");
["col_users_adress", "col_products_reviews", "col_shipment_tracking", "col_logs"].forEach(c => {
  print(c + ": " + db.getCollection(c).getIndexes().length + " índices");
});
