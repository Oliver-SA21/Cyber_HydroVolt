import { apiRequest } from "./client.js";

// ALT-01 a ALT-06 del contrato canónico.
// La API sólo permite las transiciones:
//   pending -> under_investigation -> attended -> under_investigation
// No existe endpoint para crear alertas manualmente ni para eliminarlas.

function consulta(params) {
  const search = new URLSearchParams();

  Object.entries(params).forEach(([clave, valor]) => {
    if (valor !== undefined && valor !== null && valor !== "") {
      search.set(clave, String(valor));
    }
  });

  const texto = search.toString();
  return texto ? `?${texto}` : "";
}

export async function listarAlertasApi({
  status,
  severity,
  limit = 100,
  offset = 0,
} = {}) {
  const respuesta = await apiRequest(
    `/alerts${consulta({ status, severity, limit, offset })}`,
  );

  return {
    alertas: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}

export async function obtenerAlertaApi(alertId) {
  const respuesta = await apiRequest(`/alerts/${alertId}`);
  return respuesta?.data ?? null;
}

export async function actualizarAlertaApi(
  alertId,
  { status, resolutionNote } = {},
) {
  const body = {};
  if (status) body.status = status;
  if (resolutionNote) body.resolution_note = resolutionNote;

  const respuesta = await apiRequest(`/alerts/${alertId}`, {
    method: "PATCH",
    body,
  });

  return respuesta?.data ?? null;
}

export async function listarObservacionesApi(
  alertId,
  { limit = 100, offset = 0 } = {},
) {
  const respuesta = await apiRequest(
    `/alerts/${alertId}/observations${consulta({ limit, offset })}`,
  );

  return {
    observaciones: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}

export async function crearObservacionApi(alertId, contenido) {
  const respuesta = await apiRequest(`/alerts/${alertId}/observations`, {
    method: "POST",
    body: { content: contenido },
  });

  return respuesta?.data ?? null;
}

export async function listarHistorialAlertaApi(
  alertId,
  { limit = 100, offset = 0 } = {},
) {
  const respuesta = await apiRequest(
    `/alerts/${alertId}/status-history${consulta({ limit, offset })}`,
  );

  return {
    historial: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}
