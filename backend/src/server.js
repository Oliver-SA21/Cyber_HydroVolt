import "dotenv/config";
import { app } from "./app.js";
import { comprobarBaseDatos, db } from "./config/database.js";

if (!process.env.JWT_SECRET || process.env.JWT_SECRET.length < 32 || process.env.JWT_SECRET.startsWith("REEMPLAZAR_")) {
  throw new Error("Configura JWT_SECRET aleatorio de al menos 32 caracteres en backend/.env");
}
if (!process.env.APP_ORIGIN) throw new Error("Configura APP_ORIGIN en backend/.env");

const port = Number(process.env.PORT || 4000);
try {
  const conectado = await comprobarBaseDatos();
  console.log(`MySQL conectado: ${conectado.bd} (puerto ${conectado.puerto})`);
  const servidor = app.listen(port, "127.0.0.1", () => {
    console.log(`API disponible en http://127.0.0.1:${port}`);
  });
  const cerrar = () => servidor.close(async () => { await db.end(); process.exit(0); });
  process.on("SIGINT", cerrar);
  process.on("SIGTERM", cerrar);
} catch (error) {
  console.error("No se pudo conectar a MySQL:", error.message);
  await db.end();
  process.exit(1);
}
