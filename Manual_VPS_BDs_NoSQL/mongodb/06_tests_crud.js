db = db.getSiblingDB("db_ecommerce_nosql");

print("=== 1. PRUEBA CRUD COMPLETO CON REGISTRO EN col_logs ===");
// CREATE
const ins = db.col_users_adress.insertOne({
  pg_user_id: Int32(2),
  alias: "Sede Temporal Prueba",
  calle: "Calle 5 de Febrero",
  numero_ext: "50",
  colonia: "Centro",
  ciudad: "Xicotepec",
  estado: "Puebla",
  codigo_postal: "73080",
  pais: "México",
  es_principal: false,
  fecha_registro: new Date()
});
db.col_logs.insertOne({
  fecha_hora: new Date(), operacion: "CREATE", usuario: "usr_admin", rol: "admin",
  ip: "127.0.0.1", coleccion: "col_users_adress", documento_id: ins.insertedId.toString(),
  descripcion: "Inserción de dirección de prueba", datos_anteriores: null,
  datos_posteriores: { alias: "Sede Temporal Prueba" }, estado: "EXITOSO"
});
print("CREATE OK -> ID: " + ins.insertedId);

// READ
const docLeido = db.col_users_adress.findOne({ _id: ins.insertedId });
print("READ OK -> Alias: " + docLeido.alias);

// UPDATE
db.col_users_adress.updateOne({ _id: ins.insertedId }, { $set: { alias: "Sede Actualizada Prueba" } });
db.col_logs.insertOne({
  fecha_hora: new Date(), operacion: "UPDATE", usuario: "usr_admin", rol: "admin",
  ip: "127.0.0.1", coleccion: "col_users_adress", documento_id: ins.insertedId.toString(),
  descripcion: "Actualización de alias", datos_anteriores: { alias: "Sede Temporal Prueba" },
  datos_posteriores: { alias: "Sede Actualizada Prueba" }, estado: "EXITOSO"
});
print("UPDATE OK");

// DELETE
db.col_users_adress.deleteOne({ _id: ins.insertedId });
db.col_logs.insertOne({
  fecha_hora: new Date(), operacion: "DELETE", usuario: "usr_admin", rol: "admin",
  ip: "127.0.0.1", coleccion: "col_users_adress", documento_id: ins.insertedId.toString(),
  descripcion: "Eliminación de dirección de prueba", datos_anteriores: { alias: "Sede Actualizada Prueba" },
  datos_posteriores: null, estado: "EXITOSO"
});
print("DELETE OK");

print("=== 2. PRUEBA DE VALIDACIÓN JSON SCHEMA (RECHAZO DE DATO INVÁLIDO) ===");
try {
  db.col_products_reviews.insertOne({
    pg_product_id: Int32(1),
    pg_user_id: Int32(1),
    calificacion: Int32(9), // Inválido: máximo es 5
    titulo: "Error",
    comentario: "Intento fuera de rango",
    verificado: true,
    estado: "publicado",
    fecha_creacion: new Date()
  });
} catch (e) {
  print("VALIDACIÓN SCHEMA OK (Rechazado correctamente): " + e.message);
}
