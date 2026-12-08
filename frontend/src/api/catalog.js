import { apiRequest } from "./client.js";

// Catálogo y telemetría de sólo lectura. Contratos:
// DEV-01 GET /devices, SEN-01 GET /sensors, TEL-02 GET /telemetry/measurements.
// EVT-02/EVT-03 y ANO-01/ANO-02 se incluyen porque las alertas pueden
// referenciar un evento o una anomalía de origen.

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

export async function listarDispositivosApi({ limit = 100, offset = 0 } = {}) {
  const respuesta = await apiRequest(
    `/devices${consulta({ limit, offset })}`,
  );

  return {
    dispositivos: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}

export async function listarSensoresApi({ limit = 100, offset = 0 } = {}) {
  const respuesta = await apiRequest(`/sensors${consulta({ limit, offset })}`);

  return {
    sensores: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}

export async function listarMedicionesApi({
  sensorId,
  deviceId,
  from,
  to,
  limit = 100,
  offset = 0,
} = {}) {
  const respuesta = await apiRequest(
    `/telemetry/measurements${consulta({
      sensor_id: sensorId,
      device_id: deviceId,
      from,
      to,
      limit,
      offset,
    })}`,
  );

  return {
    mediciones: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}

export async function listarEventosApi({
  from,
  to,
  deviceId,
  eventType,
  severity,
  limit = 50,
  offset = 0,
} = {}) {
  const respuesta = await apiRequest(
    `/events${consulta({
      from,
      to,
      device_id: deviceId,
      event_type: eventType,
      severity,
      limit,
      offset,
    })}`,
  );

  return {
    eventos: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}

export async function obtenerEventoApi(eventId) {
  const respuesta = await apiRequest(`/events/${eventId}`);
  return respuesta?.data ?? null;
}

export async function listarAnomaliasApi({
  sensorId,
  limit = 50,
  offset = 0,
} = {}) {
  const respuesta = await apiRequest(
    `/anomalies${consulta({ sensor_id: sensorId, limit, offset })}`,
  );

  return {
    anomalias: respuesta?.data ?? [],
    pagina: respuesta?.page ?? null,
  };
}

export async function obtenerAnomaliaApi(anomalyId) {
  const respuesta = await apiRequest(`/anomalies/${anomalyId}`);
  return respuesta?.data ?? null;
}
