import { db } from "../config/database.js";

// No almacena contraseñas, tokens, cookies, ni user agents.
// req.ip procede de Express; NO activar trust proxy sin un proxy confiable.
export async function registrarAcceso(req, { userId = null, username, result, reason = null }) {
  const rawIp = String(req.ip || req.socket?.remoteAddress || "unknown");
  const ip = rawIp.startsWith("::ffff:") ? rawIp.slice(7) : rawIp;
  await db.execute(
    `INSERT INTO tb_access_logs
      (user_id, username_attempted, ip_address, result, failure_reason)
     VALUES (?, ?, ?, ?, ?)`,
    [userId, String(username || "(sin identificador)").slice(0, 190), ip.slice(0, 45), result, reason],
  );
}

// Evita impedir un inicio de sesión válido si la auditoría falla.
// La incidencia queda visible en consola para que el equipo la atienda.
export async function intentarRegistrarAcceso(req, values) {
  try {
    await registrarAcceso(req, values);
  } catch (error) {
    console.error("No se pudo registrar acceso en MySQL:", error);
  }
}
