import { apiRequest, clearToken, setToken } from "./client.js";

// POST /auth/token (AUTH-01). El backend autentica por `username`, no por
// correo. El token se guarda sólo después de una respuesta válida.
export async function iniciarSesionApi(username, password) {
  const respuesta = await apiRequest("/auth/token", {
    method: "POST",
    auth: false,
    body: { username, password },
  });

  const token = respuesta?.data?.access_token;

  if (!token) {
    throw new Error("La API no devolvió un token de acceso.");
  }

  setToken(token);
  return respuesta.data;
}

// GET /auth/me (AUTH-02): perfil y roles del usuario autenticado.
export async function obtenerPerfilApi() {
  try {
    const respuesta = await apiRequest("/auth/me");
    return respuesta?.data ?? null;
  } catch (error) {
    if (error?.status === 401) clearToken();
    throw error;
  }
}
