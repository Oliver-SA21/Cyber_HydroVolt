db = db.getSiblingDB("db_ecommerce_nosql");

db.createRole({
  role: "superadmin",
  privileges: [
    { resource: { db: "db_ecommerce_nosql", collection: "" }, actions: ["find", "insert", "update", "remove", "createCollection", "dropCollection", "createIndex", "dropIndex", "collMod", "listCollections", "listIndexes", "viewRole", "createRole", "grantRole", "viewUser", "createUser"] }
  ],
  roles: []
});

db.createRole({
  role: "admin",
  privileges: [
    { resource: { db: "db_ecommerce_nosql", collection: "col_users_adress" }, actions: ["find", "insert", "update", "remove"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_products_reviews" }, actions: ["find", "insert", "update", "remove"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_shipment_tracking" }, actions: ["find", "insert", "update", "remove"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_logs" }, actions: ["find", "insert"] },
    { resource: { db: "db_ecommerce_nosql", collection: "vw_resumen_calificaciones_productos" }, actions: ["find"] },
    { resource: { db: "db_ecommerce_nosql", collection: "vw_envios_en_curso" }, actions: ["find"] },
    { resource: { db: "db_ecommerce_nosql", collection: "vw_auditoria_logs" }, actions: ["find"] },
    { resource: { db: "db_ecommerce_nosql", collection: "" }, actions: ["listCollections"] }
  ],
  roles: []
});

db.createRole({
  role: "seller",
  privileges: [
    { resource: { db: "db_ecommerce_nosql", collection: "col_shipment_tracking" }, actions: ["find", "insert", "update"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_products_reviews" }, actions: ["find"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_logs" }, actions: ["insert"] }
  ],
  roles: []
});

db.createRole({
  role: "buyer",
  privileges: [
    { resource: { db: "db_ecommerce_nosql", collection: "col_users_adress" }, actions: ["find", "insert", "update"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_products_reviews" }, actions: ["find", "insert", "update"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_shipment_tracking" }, actions: ["find"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_logs" }, actions: ["insert"] }
  ],
  roles: []
});

db.createRole({
  role: "support",
  privileges: [
    { resource: { db: "db_ecommerce_nosql", collection: "col_users_adress" }, actions: ["find"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_products_reviews" }, actions: ["find"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_shipment_tracking" }, actions: ["find", "update"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_logs" }, actions: ["find", "insert"] }
  ],
  roles: []
});

db.createRole({
  role: "common",
  privileges: [
    { resource: { db: "db_ecommerce_nosql", collection: "col_products_reviews" }, actions: ["find"] },
    { resource: { db: "db_ecommerce_nosql", collection: "col_users_adress" }, actions: ["find"] }
  ],
  roles: []
});

db.createRole({
  role: "not_registered",
  privileges: [
    { resource: { db: "db_ecommerce_nosql", collection: "col_products_reviews" }, actions: ["find"] }
  ],
  roles: []
});

const cuentas = [
  { user: "usr_superadmin", pwd: process.env.PASS_SUPERADMIN, role: "superadmin" },
  { user: "usr_admin", pwd: process.env.PASS_ADMIN, role: "admin" },
  { user: "usr_seller", pwd: process.env.PASS_SELLER, role: "seller" },
  { user: "usr_buyer", pwd: process.env.PASS_BUYER, role: "buyer" },
  { user: "usr_support", pwd: process.env.PASS_SUPPORT, role: "support" },
  { user: "usr_common", pwd: process.env.PASS_COMMON, role: "common" },
  { user: "usr_not_registered", pwd: process.env.PASS_NOTREG, role: "not_registered" },
  { user: "usr_api_graphql", pwd: process.env.MONGO_APP_PASS, role: "admin" }
];

cuentas.forEach(c => {
  db.createUser({
    user: c.user,
    pwd: c.pwd,
    roles: [{ role: c.role, db: "db_ecommerce_nosql" }]
  });
});
