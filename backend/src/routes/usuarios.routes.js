import { Router } from "express";
import argon2 from "argon2";
import { db } from "../config/database.js";
import { autenticarSesion } from "../middlewares/auth.js";

const router = Router();
router.use(autenticarSesion);
router.use((req, res, next) => {
  if (req.usuario?.role_code !== "ADMIN") {
    return res.status(403).json({ error: "Solo el administrador puede gestionar usuarios." });
  }
  next();
});

function usuarioSeguro(fila) {
  return {
    id: String(fila.user_id),
    user: fila.username,
    name: fila.full_name,
    email: fila.email,
    role: fila.role_name,
    roleCode: fila.role_code,
    state: fila.is_active ? "Activo" : "Bloqueado",
    last: fila.last_login_at,
  };
}

router.get("/", async (_req, res, next) => {
  try {
    const [filas] = await db.execute(`
      SELECT u.user_id, u.username, u.full_name, u.email, u.is_active,
             u.last_login_at, r.role_code, r.role_name
      FROM tb_users u
      INNER JOIN tb_roles r ON r.role_id = u.role_id
      ORDER BY u.user_id
    `);
    res.set("Cache-Control", "no-store");
    res.json({ usuarios: filas.map(usuarioSeguro) });
  } catch (error) { next(error); }
});

router.post("/", async (req, res, next) => {
  try {
    const fullName = typeof req.body?.fullName === "string" ? req.body.fullName.trim() : "";
    const username = typeof req.body?.username === "string" ? req.body.username.trim() : "";
    const email = typeof req.body?.email === "string" ? req.body.email.trim().toLowerCase() : "";
    const password = typeof req.body?.password === "string" ? req.body.password : "";
    const roleCode = typeof req.body?.roleCode === "string" ? req.body.roleCode.trim().toUpperCase() : "";

    // Mensajes concretos por campo, coherentes con el formulario de React.
    if (fullName.length < 2 || fullName.length > 120)
      return res.status(400).json({ error: "Escribe un nombre completo de 2 a 120 caracteres.", field: "fullName" });
    if (!/^[A-Za-z0-9_.-]{3,60}$/.test(username))
      return res.status(400).json({ error: "El usuario debe tener de 3 a 60 caracteres: letras, números, guion, punto o guion bajo.", field: "username" });
    if (email.length > 190 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))
      return res.status(400).json({ error: "Escribe un correo electrónico válido.", field: "email" });
    if (password.length < 4)
      return res.status(400).json({ error: "La contraseña debe tener al menos 4 caracteres (solo para pruebas locales).", field: "password" });
    if (password.length > 128)
      return res.status(400).json({ error: "La contraseña no puede superar 128 caracteres.", field: "password" });
    if (!["ADMIN", "ANALISTA", "OPERADOR"].includes(roleCode))
      return res.status(400).json({ error: "Selecciona un rol válido.", field: "roleCode" });
    const [roles] = await db.execute("SELECT role_id FROM tb_roles WHERE role_code = ? LIMIT 1", [roleCode]);
    if (!roles.length) return res.status(400).json({ error: "El rol seleccionado no existe en MySQL." });

    const hash = await argon2.hash(password, { type: argon2.argon2id });
    const [resultado] = await db.execute(
      `INSERT INTO tb_users (role_id, full_name, username, email, password_hash, is_active)
       VALUES (?, ?, ?, ?, ?, 1)`,
      [roles[0].role_id, fullName, username, email, hash],
    );
    const [filas] = await db.execute(`
      SELECT u.user_id, u.username, u.full_name, u.email, u.is_active,
             u.last_login_at, r.role_code, r.role_name
      FROM tb_users u INNER JOIN tb_roles r ON r.role_id = u.role_id
      WHERE u.user_id = ? LIMIT 1`, [resultado.insertId]);
    res.set("Cache-Control", "no-store");
    return res.status(201).json({ usuario: usuarioSeguro(filas[0]) });
  } catch (error) {
    if (error.code === "ER_DUP_ENTRY") {
      return res.status(409).json({ error: "El nombre de usuario o correo ya está registrado." });
    }
    next(error);
  }
});

export default router;
