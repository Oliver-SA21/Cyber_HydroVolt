import jwt from "jsonwebtoken";
import { db } from "../config/database.js";

export const COOKIE_NAME = "chv_session";
const HOURS_8 = 8 * 60 * 60 * 1000;
export const COOKIE_SETTINGS = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "strict",
  path: "/api",
};

export function enviarCookie(res, userId) {
  const token = jwt.sign(
    { sub: String(userId) },
    process.env.JWT_SECRET,
    { expiresIn: "8h", issuer: "cyber-hydrovolt", audience: "chv-web" },
  );
  res.clearCookie(COOKIE_NAME, { ...COOKIE_SETTINGS, path: "/api/auth" });
  res.cookie(COOKIE_NAME, token, { ...COOKIE_SETTINGS, maxAge: HOURS_8 });
}

export function borrarCookie(res) {
  res.clearCookie(COOKIE_NAME, COOKIE_SETTINGS);
  res.clearCookie(COOKIE_NAME, { ...COOKIE_SETTINGS, path: "/api/auth" });
}

export async function autenticarSesion(req, res, next) {
  try {
    const token = req.cookies?.[COOKIE_NAME];
    if (!token) return res.status(401).json({ error: "Sesión no iniciada." });
    const payload = jwt.verify(token, process.env.JWT_SECRET, {
      issuer: "cyber-hydrovolt",
      audience: "chv-web",
      algorithms: ["HS256"],
    });
    if (!/^\d+$/.test(String(payload.sub))) {
      return res.status(401).json({ error: "Sesión inválida." });
    }
    const [filas] = await db.execute(
      `SELECT u.user_id, u.full_name, u.username, u.email, r.role_code
       FROM tb_users u INNER JOIN tb_roles r ON r.role_id = u.role_id
       WHERE u.user_id = ? AND u.is_active = 1 LIMIT 1`,
      [payload.sub],
    );
    if (!filas.length) return res.status(401).json({ error: "Sesión inválida." });
    req.usuario = filas[0];
    next();
  } catch (error) {
    if (error instanceof jwt.JsonWebTokenError) {
      return res.status(401).json({ error: "Sesión inválida o vencida." });
    }
    next(error);
  }
}

export function usuarioPublico(u) {
  return {
    id: String(u.user_id),
    nombre: u.full_name,
    username: u.username,
    email: u.email,
    rol: u.role_code,
  };
}
