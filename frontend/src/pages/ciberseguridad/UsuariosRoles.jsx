import React, { useState } from "react";
import { Title, Pill } from "./Elementos.jsx";
const rules = [
  ["Ver monitoreo", 1, 1, 1],
  ["Reconocer alertas", 1, 1, 1],
  ["Escalar alertas", 0, 1, 1],
  ["Entrenar modelos", 0, 1, 1],
  ["Exportar reportes", 0, 1, 1],
  ["Gestionar usuarios", 0, 0, 1],
];
const emptyForm = { fullName: "", username: "", email: "", password: "", roleCode: "OPERADOR" };
const DRAFT_KEY = "chv_nuevo_usuario_borrador";
const ROLES_VALIDOS = ["ADMIN", "ANALISTA", "OPERADOR"];

function readDraft() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(DRAFT_KEY) || "null");
    if (!saved || typeof saved !== "object") return { ...emptyForm };
    return {
      fullName: typeof saved.fullName === "string" ? saved.fullName : "",
      username: typeof saved.username === "string" ? saved.username : "",
      email: typeof saved.email === "string" ? saved.email : "",
      password: "", // Nunca persistir contraseñas en el navegador.
      roleCode: ROLES_VALIDOS.includes(saved.roleCode) ? saved.roleCode : "OPERADOR",
    };
  } catch { return { ...emptyForm }; }
}

function validateForm(form) {
  if (form.fullName.trim().length < 2 || form.fullName.trim().length > 120)
    return "Escribe un nombre completo de 2 a 120 caracteres.";
  if (!/^[A-Za-z0-9_.-]{3,60}$/.test(form.username.trim()))
    return "El usuario debe tener de 3 a 60 caracteres: letras, números, guion, punto o guion bajo.";
  if (form.email.trim().length > 190 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim()))
    return "Escribe un correo electrónico válido.";
  if (form.password.length < 4)
    return "La contraseña debe tener al menos 4 caracteres (solo para pruebas locales).";
  if (form.password.length > 128)
    return "La contraseña no puede superar 128 caracteres.";
  if (!ROLES_VALIDOS.includes(form.roleCode))
    return "Selecciona un rol válido.";
  return "";
}

async function api(url, options = {}) {
  const response = await fetch(url, {
    credentials: "same-origin",
    cache: "no-store",
    ...options,
    headers: { ...(options.body ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || `Error HTTP ${response.status}`);
  return body;
}

export default function UsuariosRoles({ onBack }) {
  const [users, setUsers] = useState([]);
  const [q, setQ] = useState("");
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState(readDraft);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");

  React.useEffect(() => {
    const controller = new AbortController();
    api("/api/usuarios", { signal: controller.signal })
      .then((data) => setUsers(data.usuarios || []))
      .catch((e) => { if (e.name !== "AbortError") setError(e.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, []);

  const visibles = users.filter((u) =>
    `${u.user} ${u.name} ${u.email}`.toLowerCase().includes(q.toLowerCase())
  );

  React.useEffect(() => {
    // Conserva un borrador si se cierra el diálogo o se recarga, excepto la contraseña.
    try {
      sessionStorage.setItem(DRAFT_KEY, JSON.stringify({
        fullName: form.fullName, username: form.username,
        email: form.email, roleCode: form.roleCode,
      }));
    } catch { /* Almacenamiento no disponible. */ }
  }, [form.fullName, form.username, form.email, form.roleCode]);

  const change = (key) => (e) => {
    const value = e.target.value;
    setForm((f) => ({ ...f, [key]: value }));
    setFormError("");
  };

  async function submit(e) {
    e.preventDefault();
    if (saving) return;
    const validationError = validateForm(form);
    if (validationError) {
      setFormError(validationError);
      return;
    }
    setSaving(true);
    setFormError("");
    try {
      const data = await api("/api/usuarios", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          fullName: form.fullName.trim(),
          username: form.username.trim(),
          email: form.email.trim(),
        }),
      });
      setUsers((prev) => [...prev, data.usuario]);
      setForm({ ...emptyForm });
      try { sessionStorage.removeItem(DRAFT_KEY); } catch { /* Sin almacenamiento. */ }
      setAdding(false);
    } catch (e) {
      setFormError(e.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <Title detail="Usuarios y roles" onBack={onBack} />
      <div className="cy-filters">
        <input placeholder="Buscar usuario" aria-label="Buscar usuario" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="cy-primary cy-export" onClick={() => { setAdding(true); setFormError(""); }}>
          + Nuevo usuario
        </button>
      </div>
      {error && <p className="cy-muted" role="alert" style={{ color: "#b91c1c" }}>{error}</p>}
      <div className="cy-cols cy-wide">
        <section className="cy-panel cy-access-panel">
          <div className="cy-scroll">
            <table className="cy-table">
              <thead>
                <tr><th>Usuario</th><th>Rol</th><th>Estado</th><th>Último acceso</th></tr>
              </thead>
              <tbody>
                {visibles.map((u) => (
                  <tr key={u.id}>
                    <td title={`${u.name} · ${u.email}`}>{u.user}</td>
                    <td><Pill tone={u.roleCode === "ADMIN" ? "blue" : u.roleCode === "ANALISTA" ? "amber" : "neutral"}>{u.role}</Pill></td>
                    <td><Pill tone={u.state === "Activo" ? "green" : "red"}>{u.state}</Pill></td>
                    <td>{u.last ? new Date(u.last).toLocaleString("es-MX", { dateStyle: "short", timeStyle: "short" }) : "Sin accesos"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!loading && !error && visibles.length === 0 && <p className="cy-muted" style={{ padding: "14px" }}>No hay usuarios que coincidan.</p>}
            {loading && <p className="cy-muted" style={{ padding: "14px" }}>Cargando usuarios de MySQL...</p>}
          </div>
          <div className="cy-pagination">Mostrando {visibles.length} de {users.length} usuarios</div>
        </section>
        <section className="cy-panel">
          <div className="cy-panel-head"><h2>Permisos por rol</h2></div>
          <div className="cy-scroll">
            <table className="cy-table cy-permissions">
              <thead><tr><th></th><th>Operador</th><th>Analista</th><th>Admin</th></tr></thead>
              <tbody>
                {rules.map((row) => (
                  <tr key={row[0]}>
                    <td>{row[0]}</td>
                    {row.slice(1).map((v, i) => (
                      <td key={i} style={{ color: v ? "#3d791c" : "#96938d" }}>{v ? "✓" : "–"}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="cy-muted cy-bottom-note">Los permisos visibles son informativos. La API de usuarios requiere rol Administrador.</p>
        </section>
      </div>
      {adding && (
        <div className="cy-overlay" onClick={() => { if (!saving) setAdding(false); }}>
          <form className="cy-dialog" noValidate onClick={(e) => e.stopPropagation()} onSubmit={submit}>
            <h2>Nuevo usuario</h2>
            <label>Nombre completo<input required maxLength={120} minLength={2} autoComplete="name" value={form.fullName} onChange={change("fullName")} /></label>
            <label>Usuario<input required minLength={3} maxLength={60} pattern="[A-Za-z0-9_.-]+" autoComplete="off" value={form.username} onChange={change("username")} /></label>
            <label>Correo electrónico<input required type="email" maxLength={190} autoComplete="off" value={form.email} onChange={change("email")} /></label>
            <label>Contraseña<input required type="password" minLength={4} maxLength={128} autoComplete="new-password" value={form.password} onChange={change("password")} /></label>
            <label>Rol
              <select value={form.roleCode} onChange={change("roleCode")}>
                <option value="OPERADOR">Operador</option>
                <option value="ANALISTA">Analista</option>
                <option value="ADMIN">Administrador</option>
              </select>
            </label>
            <p className="cy-muted">Se creará una cuenta real en MySQL. Para pruebas locales se permiten 4 caracteres, pero recomendamos contraseñas largas antes de publicar.</p>
            {formError && <p role="alert" style={{ color: "#b91c1c" }}>{formError}</p>}
            <div className="cy-actions">
              <button type="button" disabled={saving} onClick={() => setAdding(false)}>Cancelar</button>
              <button className="cy-primary" type="submit" disabled={saving}>{saving ? "Guardando..." : "Crear usuario"}</button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}
