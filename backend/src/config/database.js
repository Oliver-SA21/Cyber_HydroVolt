import mysql from "mysql2/promise";

const required = ["DB_USER", "DB_PASSWORD", "DB_NAME"];
for (const key of required) {
  if (!process.env[key]) throw new Error(`Falta ${key} en backend/.env`);
}

export const db = mysql.createPool({
  host: process.env.DB_HOST || "127.0.0.1",
  port: Number(process.env.DB_PORT || 3306),
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,

  // Solo para desarrollo local
  allowPublicKeyRetrieval: true,

  waitForConnections: true,
  connectionLimit: 10,
  queueLimit: 0,
  charset: "utf8mb4",
  enableKeepAlive: true,
});

export async function comprobarBaseDatos() {
  const [filas] = await db.query("SELECT DATABASE() AS bd, @@port AS puerto");
  return filas[0];
}

