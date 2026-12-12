import { Router } from "express";
import { isIP } from "node:net";
import { db } from "../config/database.js";
import { autenticarSesion } from "../middlewares/auth.js";

const router = Router();
router.use(autenticarSesion);
router.use((req, res, next) => {
  if (!["ADMIN", "ANALISTA"].includes(req.usuario?.role_code)) {
    return res.status(403).json({ error: "No tienes permiso para consultar Ciberseguridad." });
  }
  next();
});

const WINDOW = "occurred_at >= NOW(3) - INTERVAL 24 HOUR";
const badResult = "result IN ('failed', 'blocked')";

router.get("/resumen", async (_req, res, next) => {
  try {
    const [[failedRows], [suspectRows], [accessRows], [ipRows]] = await Promise.all([
      db.execute(`SELECT COUNT(*) AS total FROM tb_access_logs WHERE ${WINDOW} AND ${badResult}`),
      db.execute(`SELECT COUNT(*) AS total FROM (
        SELECT a.ip_address FROM tb_access_logs a
        LEFT JOIN tb_ip_reviews r ON r.ip_address = a.ip_address
        WHERE a.${WINDOW} AND a.${badResult} AND COALESCE(r.status, '') <> 'safe'
        GROUP BY a.ip_address HAVING COUNT(*) >= 5
        UNION
        SELECT ip_address FROM tb_ip_reviews WHERE status IN ('suspicious','blocked')
      ) ipset`),
      db.execute(`SELECT access_id AS id, username_attempted AS username, ip_address AS ip,
                result, DATE_FORMAT(occurred_at,'%Y-%m-%d %H:%i:%s') AS occurred_at
                FROM tb_access_logs ORDER BY occurred_at DESC, access_id DESC LIMIT 8`),
      db.execute(`SELECT a.ip_address AS ip, COUNT(*) AS failures
        FROM tb_access_logs a LEFT JOIN tb_ip_reviews r ON r.ip_address=a.ip_address
        WHERE a.${WINDOW} AND a.${badResult} AND COALESCE(r.status,'') <> 'safe'
        GROUP BY a.ip_address HAVING COUNT(*) >= 5 ORDER BY failures DESC LIMIT 5`),
    ]);
    res.set("Cache-Control", "no-store");
    res.json({
      failed24h: Number(failedRows[0]?.total || 0),
      suspiciousIps: Number(suspectRows[0]?.total || 0),
      accesses: accessRows,
      suspiciousActivity: ipRows.map(row => ({ ip: row.ip, failures: Number(row.failures) })),
      // Aun no disponemos de una fuente de eventos MQTT ni de disponibilidad real de red.
      sensorsWithoutSignal: null,
      alteredMessages: null,
      networkTrafficAvailable: false,
    });
  } catch (error) { next(error); }
});

router.get("/ip", async (req, res, next) => {
  const ip = String(req.query.ip ?? "").trim();
  if (!isIP(ip)) return res.status(400).json({ error: "Dirección IP inválida." });
  try {
    const [[totals], [users], [hours], [reviewRows]] = await Promise.all([
      db.execute(`SELECT COUNT(*) AS failed24h,
          COUNT(DISTINCT username_attempted) AS usernames,
          DATE_FORMAT(MIN(occurred_at),'%Y-%m-%d %H:%i:%s') AS firstAttempt,
          DATE_FORMAT(MAX(occurred_at),'%Y-%m-%d %H:%i:%s') AS lastAttempt
          FROM tb_access_logs WHERE ip_address=? AND ${WINDOW} AND ${badResult}`, [ip]),
      db.execute(`SELECT username_attempted AS username, COUNT(*) AS attempts
          FROM tb_access_logs WHERE ip_address=? AND ${WINDOW} AND ${badResult}
          GROUP BY username_attempted ORDER BY attempts DESC LIMIT 10`, [ip]),
      db.execute(`SELECT DATE_FORMAT(occurred_at,'%Y-%m-%d %H:00') AS hour, COUNT(*) AS attempts
          FROM tb_access_logs WHERE ip_address=? AND ${WINDOW} AND ${badResult}
          GROUP BY hour ORDER BY hour DESC LIMIT 24`, [ip]),
      db.execute("SELECT status, note, DATE_FORMAT(updated_at,'%Y-%m-%d %H:%i:%s') AS updatedAt FROM tb_ip_reviews WHERE ip_address=?", [ip]),
    ]);
    const failed24h = Number(totals[0]?.failed24h || 0);
    const review = reviewRows[0] || null;
    const state = review?.status || (failed24h >= 5 ? "suspicious" : "observed");
    res.set("Cache-Control", "no-store");
    res.json({
      ip, status: state, review,
      failed24h, usernames: Number(totals[0]?.usernames || 0),
      firstAttempt: totals[0]?.firstAttempt || null,
      lastAttempt: totals[0]?.lastAttempt || null,
      attemptedUsers: users.map(x => ({ username: x.username, attempts: Number(x.attempts) })),
      failuresByHour: hours.map(x => ({ hour: x.hour, attempts: Number(x.attempts) })).reverse(),
      // blocked solo marca estado en BD; aun no se interceptan solicitudes.
      enforcementActive: false,
    });
  } catch (error) { next(error); }
});

router.patch("/ip/estado", async (req, res, next) => {
  if (req.usuario.role_code !== "ADMIN") return res.status(403).json({ error: "Solo Administrador puede clasificar IPs." });
  const ip = String(req.body?.ip ?? "").trim();
  const status = req.body?.status;
  if (!isIP(ip) || !["suspicious","safe","blocked"].includes(status))
    return res.status(400).json({ error: "IP o estado inválido." });
  if (status === "blocked" && ["127.0.0.1","::1"].includes(ip))
    return res.status(400).json({ error: "No puedes marcar como bloqueada la IP local de desarrollo." });
  try {
    await db.execute(`INSERT INTO tb_ip_reviews (ip_address, status, updated_by)
      VALUES (?, ?, ?) ON DUPLICATE KEY UPDATE status=VALUES(status), updated_by=VALUES(updated_by), updated_at=NOW(3)`,
    [ip, status, req.usuario.user_id]);
    res.set("Cache-Control", "no-store");
    res.json({ ip, status, enforcementActive: false, message: "Clasificación guardada en MySQL. No aplica un bloqueo de red." });
  } catch (error) { next(error); }
});

export default router;
