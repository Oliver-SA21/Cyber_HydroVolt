db = db.getSiblingDB("db_ecommerce_nosql");

// Vista 4: direcciones principales por usuario de PostgreSQL
db.createView("vw_direcciones_principales", "col_users_adress", [
  { $match: { es_principal: true } },
  { $project: { _id: 0, pg_user_id: 1, alias: 1, ciudad: 1, estado: 1, codigo_postal: 1 } },
  { $sort: { pg_user_id: 1 } }
]);

// Vista 5: envíos agrupados por paquetería y estatus
db.createView("vw_envios_por_paqueteria", "col_shipment_tracking", [
  { $group: { _id: { paqueteria: "$paqueteria", estatus: "$estatus_actual" }, total: { $sum: 1 } } },
  { $sort: { "_id.paqueteria": 1 } }
]);

// El rol admin puede consultarlas
db.grantPrivilegesToRole("admin", [
  { resource: { db: "db_ecommerce_nosql", collection: "vw_direcciones_principales" }, actions: ["find"] },
  { resource: { db: "db_ecommerce_nosql", collection: "vw_envios_por_paqueteria" }, actions: ["find"] }
]);

print("=== VISTAS ===");
printjson(db.getCollectionInfos({ type: "view" }).map(v => v.name));
print("=== vw_direcciones_principales ===");
printjson(db.vw_direcciones_principales.find().toArray());
print("=== vw_envios_por_paqueteria ===");
printjson(db.vw_envios_por_paqueteria.find().toArray());
