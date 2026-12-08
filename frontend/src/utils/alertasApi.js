// Traducción entre el contrato de alertas de la API y la forma que ya usan
// las pantallas del prototipo. No se inventan campos: lo que la API no
// expone (tipo, componente, clasificación de IA) queda como no disponible.

export const SEVERIDAD_UI = {
  low: "Baja",
  medium: "Media",
  high: "Alta",
  critical: "Crítica",
};

export const ESTADO_UI = {
  pending: "Nueva",
  under_investigation: "Revisión",
  attended: "Cerrada",
};

export const ESTADO_API = {
  Nueva: "pending",
  Revisión: "under_investigation",
  Cerrada: "attended",
};

function dosDigitos(valor) {
  return String(valor).padStart(2, "0");
}

function formatearFecha(iso) {
  if (!iso) return "—";
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return "—";

  return `${dosDigitos(fecha.getDate())}/${dosDigitos(
    fecha.getMonth() + 1,
  )} ${dosDigitos(fecha.getHours())}:${dosDigitos(fecha.getMinutes())}`;
}

function formatearHora(iso) {
  if (!iso) return "—";
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return "—";

  return `${dosDigitos(fecha.getHours())}:${dosDigitos(fecha.getMinutes())}`;
}

export function mapAlertaApi(alerta) {
  return {
    apiId: alerta.id,
    id: `ALT-${String(alerta.id).slice(0, 8).toUpperCase()}`,
    evento: alerta.title,
    descripcion: alerta.description,
    tipo: "No disponible",
    componente: null,
    riesgo: SEVERIDAD_UI[alerta.severity] || alerta.severity,
    severidadApi: alerta.severity,
    estado: ESTADO_UI[alerta.status] || alerta.status,
    estadoApi: alerta.status,
    fecha: formatearFecha(alerta.created_at),
    hora: formatearHora(alerta.created_at),
    creadaEn: alerta.created_at,
    actualizadaEn: alerta.updated_at,
    nota: alerta.resolution_note || "",
    sourceEventId: alerta.source_event_id || null,
    sourceAnomalyId: alerta.source_anomaly_id || null,
    origen: "api",
    simulada: false,
  };
}
