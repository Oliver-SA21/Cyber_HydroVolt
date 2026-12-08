// Cliente HTTP único del frontend contra la API FastAPI.
//
// La URL se configura con VITE_API_BASE_URL (ver .env.example). Por defecto
// apunta al servidor local de desarrollo, que ya está incluido en
// CHV_CORS_ORIGINS del backend.
const DEFAULT_BASE_URL = "http://localhost:8000/api/v1";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || DEFAULT_BASE_URL
).replace(/\/+$/, "");

// El JWT se conserva en sessionStorage: sobrevive a una recarga de la pestaña
// y desaparece al cerrarla. El backend también emite una cookie HttpOnly.
const TOKEN_KEY = "chv_access_token";

export function getToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token) {
  try {
    sessionStorage.setItem(TOKEN_KEY, token);
  } catch {
    // sessionStorage puede no estar disponible (modo privado estricto).
  }
}

export function clearToken() {
  try {
    sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    // Nada que limpiar.
  }
}

export class ApiError extends Error {
  constructor(
    message,
    { status = 0, code = "NETWORK_ERROR", details = [], requestId = null } = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
  }
}

// Normaliza la envoltura de error del backend:
// { "error": { code, message, details, request_id } }
async function leerRespuesta(response) {
  const contentType = response.headers.get("content-type") || "";

  if (response.status === 204) return null;

  if (contentType.includes("application/json")) {
    try {
      return await response.json();
    } catch {
      return null;
    }
  }

  return response.text();
}

export async function apiRequest(
  path,
  { method = "GET", body, auth = true, headers = {}, signal } = {},
) {
  const url = `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
  const finalHeaders = { Accept: "application/json", ...headers };

  if (body !== undefined) {
    finalHeaders["Content-Type"] = "application/json";
  }

  const token = getToken();
  if (auth && token) {
    finalHeaders.Authorization = `Bearer ${token}`;
  }

  let response;

  try {
    response = await fetch(url, {
      method,
      headers: finalHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials: "include",
      signal,
    });
  } catch (error) {
    if (error?.name === "AbortError") throw error;

    throw new ApiError(
      "No se pudo conectar con la API. Verifica que el backend esté en ejecución.",
    );
  }

  const payload = await leerRespuesta(response);

  if (!response.ok) {
    const detalle = payload && typeof payload === "object" ? payload.error : null;

    throw new ApiError(
      detalle?.message || `La API respondió con el estado ${response.status}.`,
      {
        status: response.status,
        code: detalle?.code || "HTTP_ERROR",
        details: detalle?.details || [],
        requestId: detalle?.request_id || null,
      },
    );
  }

  return payload;
}
