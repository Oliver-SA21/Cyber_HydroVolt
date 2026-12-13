import { Router } from "express";
import argon2 from "argon2";
import { rateLimit } from "express-rate-limit";
import { db } from "../config/database.js";
import { intentarRegistrarAcceso } from "../services/accessLog.js";
import {
  autenticarSesion,
  enviarCookie,
  borrarCookie,
  usuarioPublico,
} from "../middlewares/auth.js";

const router = Router();

const limiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 10,
  standardHeaders: "draft-8",
  legacyHeaders: false,
  handler: async (req, res) => {
    await intentarRegistrarAcceso(req, { username: req.body?.identificador, result: "blocked", reason: "rate_limited" });
    res.status(429).json({ error: "Demasiados intentos. Intenta nuevamente más tarde." });
  },
});

router.post("/login", limiter, async (req, res, next) => {
  try {
    const identificador = typeof req.body?.identificador === "string"
      ? req.body.identificador.trim()
      : "";
    const password = typeof req.body?.password === "string"
      ? req.body.password
      : "";

    if (!identificador || !password || identificador.length > 190 || password.length > 1024) {
      return res.status(400).json({ error: "Ingresa usuario o correo y contraseña." });
    }

    const [usuarios] = await db.execute(
      `SELECT u.user_id, u.full_name, u.username, u.email, u.password_hash,
              r.role_code
       FROM tb_users u INNER JOIN tb_roles r ON r.role_id = u.role_id
       WHERE (u.username = ? OR u.email = ?) AND u.is_active = 1
       LIMIT 1`,
      [identificador, identificador],
    );

    // No diferenciamos si el usuario existe o si la clave es incorrecta.
    const user = usuarios[0];
    const ok = user ? await argon2.verify(user.password_hash, password) : false;
    if (!ok) {
      await intentarRegistrarAcceso(req, { username: identificador, result: "failed", reason: "invalid_credentials" });
      return res.status(401).json({ error: "Usuario, correo o contraseña incorrectos." });
    }

    await db.execute("UPDATE tb_users SET last_login_at = NOW(3) WHERE user_id = ?", [user.user_id]);
    await intentarRegistrarAcceso(req, { userId: user.user_id, username: user.username, result: "success" });
    enviarCookie(res, user.user_id);
    return res.json({ usuario: usuarioPublico(user) });
  } catch (error) {
    next(error);
  }
});

router.get("/me", autenticarSesion, (req, res) => {
  res.json({ usuario: usuarioPublico(req.usuario) });
});

router.post("/logout", (_req, res) => {
  borrarCookie(res);
  res.json({ mensaje: "Sesión cerrada." });
});

export default router;
