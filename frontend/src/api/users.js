import { apiRequest } from "./client.js";

// GET /users (USER-01). Sólo `admin`; el backend responde 403 para el resto.
export async function listarUsuariosApi({ limit = 50, offset = 0 } = {}) {
  const consulta = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  const respuesta = await apiRequest(`/users?${consulta.toString()}`);

  return {
    usuarios: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}

// POST /users (USER-02). `roles` usa el allowlist del backend:
// admin | admin_tic | operator.
export async function crearUsuarioApi({
  username,
  password,
  displayName,
  roles,
}) {
  const respuesta = await apiRequest("/users", {
    method: "POST",
    body: {
      username,
      password,
      display_name: displayName,
      roles,
    },
  });

  return respuesta?.data ?? null;
}
