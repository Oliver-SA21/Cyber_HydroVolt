import { Router } from "express";
import { db } from "../config/database.js";
import { autenticarSesion } from "../middlewares/auth.js";

const router = Router();
router.use(autenticarSesion);
router.use((req, res, next) => {
  if (!["ADMIN", "ANALISTA"].includes(req.usuario?.role_code)) {
    return res.status(403).json({ error: "No tienes permiso para consultar el registro de accesos." });
  }
  next();
});

router.get("/", async (_req, res, next) => {
  try {
    const [rows] = await db.execute(`
      SELECT access_id AS id, username_attempted AS username,
             ip_address AS ip, result, failure_reason,
             DATE_FORMAT(occurred_at, '%Y-%m-%d %H:%i:%s') AS occurred_at
      FROM tb_access_logs
      ORDER BY occurred_at DESC, access_id DESC
      LIMIT 500
    `);
    res.set("Cache-Control", "no-store");
    res.json({ accesos: rows, limite: 500 });
  } catch (error) { next(error); }
});

export default router;
