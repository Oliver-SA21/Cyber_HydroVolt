import express from "express";
import helmet from "helmet";
import cookieParser from "cookie-parser";
import iaRouter from "./routes/ia.routes.js";
import authRouter from "./routes/auth.routes.js";
import ciberResumenRouter from "./routes/ciber-resumen.routes.js";
import usuariosRouter from "./routes/usuarios.routes.js";
import accesosRouter from "./routes/accesos.routes.js";
import monitoreoRouter from "./routes/monitoreo.routes.js";
import { comprobarBaseDatos } from "./config/database.js";

export const app = express();
app.disable("x-powered-by");
app.use(helmet());
app.use(express.json({ limit: "16kb" }));
app.use(cookieParser());

// Bloquea escrituras desde orígenes distintos al frontend configurado.
app.use("/api", (req, res, next) => {
  if (["POST", "PUT", "PATCH", "DELETE"].includes(req.method)) {
    const origin = req.get("Origin");
    if (origin && origin !== process.env.APP_ORIGIN) {
      return res.status(403).json({ error: "Origen no permitido." });
    }
  }
  next();
});

app.get("/api/health", async (_req, res) => {
  try {
    const resultado = await comprobarBaseDatos();
    res.json({ api: "ok", mysql: "conectado", database: resultado.bd, puerto: resultado.puerto });
  } catch {
    res.status(503).json({ api: "ok", mysql: "sin conexión" });
  }
});

app.use("/api/auth", authRouter);
app.use("/api/ciberseguridad", ciberResumenRouter);
app.use("/api/ia", iaRouter);
app.use("/api/accesos", accesosRouter);
app.use("/api/monitoreo", monitoreoRouter);
app.use("/api/usuarios", usuariosRouter);
app.use((_req, res) => res.status(404).json({ error: "Ruta no encontrada." }));
app.use((error, _req, res, _next) => {
  console.error("Error de backend:", error);
  res.status(500).json({ error: "Ocurrió un problema en el servidor." });
});
