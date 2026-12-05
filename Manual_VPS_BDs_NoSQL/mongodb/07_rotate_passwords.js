db = db.getSiblingDB("db_ecommerce_nosql");
const mapa = {
  usr_superadmin: "PASS_SUPERADMIN", usr_admin: "PASS_ADMIN", usr_seller: "PASS_SELLER",
  usr_buyer: "PASS_BUYER", usr_support: "PASS_SUPPORT", usr_common: "PASS_COMMON",
  usr_not_registered: "PASS_NOTREG", usr_api_graphql: "MONGO_APP_PASS"
};
Object.entries(mapa).forEach(([u, v]) => {
  db.changeUserPassword(u, process.env[v]);
  print("Contraseña rotada: " + u);
});
