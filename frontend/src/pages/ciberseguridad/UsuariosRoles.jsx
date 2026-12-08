import React, { useCallback, useEffect, useState } from "react";
import { Title, Pill } from "./Elementos.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { crearUsuarioApi, listarUsuariosApi } from "../../api/users.js";
import {
  getRoleDisplayName,
  normalizarRolesBackend,
} from "../../constants/roles.js";

// Roles del allowlist del backend (USER-02). La interfaz los muestra con su
// nombre equivalente; `admin_tic` conserva su nombre técnico porque su matriz
// de permisos todavía está pendiente en el backend.
const ROLES_API = [
  { valor: "operator", etiqueta: "Operador" },
  { valor: "admin_tic", etiqueta: "Analista (admin_tic)" },
  { valor: "admin", etiqueta: "Administrador" },
];

const FORMULARIO_VACIO = {
  username: "",
  displayName: "",
  password: "",
  role: "operator",
};

function formatearFecha(valor) {
  if (!valor) return "—";

  const fecha = new Date(valor);
  if (Number.isNaN(fecha.getTime())) return "—";

  return fecha.toLocaleString("es-ES", {
    dateStyle: "short",
    timeStyle: "short",
  });
}

function etiquetaRol(roles) {
  const normalizado = normalizarRolesBackend(roles);

  return normalizado
    ? getRoleDisplayName(normalizado)
    : (Array.isArray(roles) ? roles.join(", ") : "Sin rol");
}

export default function UsuariosRoles({ onBack }) {
  const { usuario, puede } = useAuth();
  const autorizado = puede("VIEW_USUARIOS");

  const [users, setUsers] = useState([]);
  const [pagina, setPagina] = useState(null);
  const [q, setQ] = useState("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const [adding, setAdding] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [form, setForm] = useState(FORMULARIO_VACIO);

  const cargar = useCallback(async () => {
    if (!autorizado) return;

    setCargando(true);
    setError("");

    try {
      const { usuarios, pagina: paginacion } = await listarUsuariosApi();
      setUsers(usuarios);
      setPagina(paginacion);
    } catch (err) {
      setError(
        err?.status === 403
          ? "Tu rol no permite consultar usuarios."
          : err?.message || "No se pudo cargar el listado de usuarios.",
      );
    } finally {
      setCargando(false);
    }
  }, [autorizado]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function submit(e) {
    e.preventDefault();

    if (!autorizado || guardando) return;

    if (form.password.length < 12) {
      setError("La contraseña debe tener al menos 12 caracteres.");
      return;
    }

    setGuardando(true);
    setError("");

    try {
      await crearUsuarioApi({
        username: form.username.trim(),
        password: form.password,
        displayName: form.displayName.trim() || form.username.trim(),
        roles: [form.role],
      });

      setAdding(false);
      setForm(FORMULARIO_VACIO);
      await cargar();
    } catch (err) {
      setError(err?.message || "No se pudo crear el usuario.");
    } finally {
      setGuardando(false);
    }
  }

  if (!autorizado) {
    return (
      <>
        <Title detail="Usuarios y roles" onBack={onBack} />
        <p className="cy-muted" role="alert">
          Tu rol ({usuario?.rol || "sin sesión"}) no permite ver la gestión de
          usuarios. Esta operación requiere el rol <code>admin</code>.
        </p>
      </>
    );
  }

  const visibles = users.filter((x) => {
    const texto = `${x.username} ${x.display_name}`.toLowerCase();
    return texto.includes(q.toLowerCase());
  });

  return (
    <>
      <Title detail="Usuarios y roles" onBack={onBack} />
      <div className="cy-filters">
        <input
          placeholder="Buscar usuario"
          aria-label="Buscar usuario"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <button
          className="cy-primary cy-export"
          onClick={() => {
            setError("");
            setAdding(true);
          }}
        >
          + Nuevo usuario
        </button>
      </div>

      {error && (
        <p className="cy-muted" role="alert">
          {error}
        </p>
      )}

      <div className="cy-cols cy-wide">
        <section className="cy-panel cy-access-panel">
          <div className="cy-scroll">
            <table className="cy-table">
              <thead>
                <tr>
                  <th>Usuario</th>
                  <th>Rol</th>
                  <th>Estado</th>
                  <th>Creado</th>
                </tr>
              </thead>
              <tbody>
                {cargando ? (
                  <tr>
                    <td colSpan="4">Cargando usuarios desde la API…</td>
                  </tr>
                ) : visibles.length === 0 ? (
                  <tr>
                    <td colSpan="4">No hay usuarios que coincidan.</td>
                  </tr>
                ) : (
                  visibles.map((x) => (
                    <tr key={x.id}>
                      <td>
                        <strong>{x.username}</strong>
                        {x.display_name && (
                          <div className="cy-muted">{x.display_name}</div>
                        )}
                      </td>
                      <td>
                        <Pill
                          tone={
                            etiquetaRol(x.roles) === "Administrador"
                              ? "blue"
                              : etiquetaRol(x.roles) === "Analista"
                                ? "amber"
                                : "neutral"
                          }
                        >
                          {etiquetaRol(x.roles)}
                        </Pill>
                      </td>
                      <td>
                        <Pill tone={x.is_active ? "green" : "red"}>
                          {x.is_active ? "Activo" : "Inactivo"}
                        </Pill>
                      </td>
                      <td>{formatearFecha(x.created_at)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
          <div className="cy-pagination">
            Mostrando {visibles.length} de {pagina?.total ?? users.length}{" "}
            usuarios
          </div>
        </section>
        <section className="cy-panel">
          <div className="cy-panel-head">
            <h2>Permisos por rol</h2>
          </div>
          <div className="cy-scroll">
            <table className="cy-table cy-permissions">
              <thead>
                <tr>
                  <th></th>
                  <th>Operador</th>
                  <th>Analista</th>
                  <th>Admin</th>
                </tr>
              </thead>
              <tbody>
                {[
                  ["Ver monitoreo", 1, 1, 1],
                  ["Reconocer alertas", 1, 1, 1],
                  ["Escalar alertas", 0, 1, 1],
                  ["Entrenar modelos", 0, 1, 1],
                  ["Exportar reportes", 0, 1, 1],
                  ["Gestionar usuarios", 0, 0, 1],
                ].map((row) => (
                  <tr key={row[0]}>
                    <td>{row[0]}</td>
                    {row.slice(1).map((v, i) => (
                      <td key={i} style={{ color: v ? "#3d791c" : "#96938d" }}>
                        {v ? "✓" : "–"}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="cy-muted cy-bottom-note">
            Acceso con JWT y control de roles del backend.
            <br />
            La matriz detallada de <code>admin_tic</code> sigue pendiente.
          </p>
        </section>
      </div>

      {adding && (
        <div className="cy-overlay" onClick={() => setAdding(false)}>
          <form
            className="cy-dialog"
            onClick={(e) => e.stopPropagation()}
            onSubmit={submit}
          >
            <h2>Nuevo usuario</h2>
            <label>
              Usuario
              <input
                required
                minLength={3}
                maxLength={80}
                value={form.username}
                onChange={(e) =>
                  setForm((actual) => ({ ...actual, username: e.target.value }))
                }
              />
            </label>
            <label>
              Nombre visible
              <input
                required
                maxLength={120}
                value={form.displayName}
                onChange={(e) =>
                  setForm((actual) => ({
                    ...actual,
                    displayName: e.target.value,
                  }))
                }
              />
            </label>
            <label>
              Contraseña
              <input
                required
                type="password"
                minLength={12}
                maxLength={128}
                autoComplete="new-password"
                value={form.password}
                onChange={(e) =>
                  setForm((actual) => ({ ...actual, password: e.target.value }))
                }
              />
            </label>
            <label>
              Rol
              <select
                value={form.role}
                onChange={(e) =>
                  setForm((actual) => ({ ...actual, role: e.target.value }))
                }
              >
                {ROLES_API.map((rol) => (
                  <option key={rol.valor} value={rol.valor}>
                    {rol.etiqueta}
                  </option>
                ))}
              </select>
            </label>
            <p className="cy-muted">
              Se crea una cuenta real en la base de datos a través de POST
              /users. La contraseña debe tener al menos 12 caracteres.
            </p>
            <div className="cy-actions">
              <button
                type="button"
                onClick={() => setAdding(false)}
                disabled={guardando}
              >
                Cancelar
              </button>
              <button className="cy-primary" type="submit" disabled={guardando}>
                {guardando ? "Creando…" : "Crear usuario"}
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}
