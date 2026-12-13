import { useEffect, useState } from "react";
import {
  Thermometer,
  TrendingUp,
  ArrowUp,
  ArrowDown,
  ShieldAlert,
} from "lucide-react";
import {
  Tiles,
  Panel,
  Status,
  PageHeader,
  StatusBar,
} from "./Monitoreo.jsx";
import { exportarExcel } from "../../utils/exportarExcel.js";
import { useSensorHistory, formatValue } from "./useMonitoreoApi.js";
import MonitoreoData from "./MonitoreoData.jsx";

export default function SensorTemperatura({
  onBack,
  onThresholds,
  threshold,
  onNavigate,
  telemetry,
  canEdit = false,
}) {
  const [period, setPeriod] = useState("7 días");
  const [showAlert, setShowAlert] = useState(false);
  const hours = period === "7 días" ? 168 : period === "24 h" ? 24 : period === "6 h" ? 6 : 1;
  const { items: history, error: historyError } = useSensorHistory("S-TEMP-T1", hours);
  const current = telemetry?.byCode("S-TEMP-T1");
  const temperatures = history
    .map((r) => ({ ...r, value: Number(r.measured_value) }))
    .filter((r) => r.measured_value != null && Number.isFinite(r.value));
  const count = temperatures.length;
  const average = count
    ? (temperatures.reduce((total, r) => total + r.value, 0) / count).toFixed(1)
    : null;
  const max = count ? Math.max(...temperatures.map((r) => r.value)).toFixed(1) : null;
  const min = count ? Math.min(...temperatures.map((r) => r.value)).toFixed(1) : null;

  // Son excedencias calculadas de las mediciones disponibles, NO alertas guardadas en tb_alerts.
  const demoMax = threshold?.enabled && Number.isFinite(Number(threshold.max))
    ? Number(threshold.max)
    : null;
  const excedencias = demoMax == null
    ? null
    : temperatures.filter((r) => r.value > demoMax);
  const ultimaExcedencia = excedencias?.length
    ? [...excedencias].sort((a, b) => new Date(b.captured_at) - new Date(a.captured_at))[0]
    : null;
  const temperaturaFormateada = (value) => value == null ? "Sin datos" : `${value} °C`;

  // Escape cierra el modal
  useEffect(() => {
    if (!showAlert) return;
    const cerrar = (e) => {
      if (e.key === "Escape") setShowAlert(false);
    };
    window.addEventListener("keydown", cerrar);
    return () => window.removeEventListener("keydown", cerrar);
  }, [showAlert]);

  const handleExportExcel = () => {
    const umbralMax = demoMax;

    if (!history.length) return;
    const filas = history.map(r => ({
      Fecha: new Date(r.captured_at).toLocaleString('es-MX'),
      "Temperatura (°C)": Number(r.measured_value),
      Origen: r.data_origin,
      Estado: umbralMax != null && Number(r.measured_value) > umbralMax ? 'Fuera de umbral de demostración' : 'Registrado',
    }));

    exportarExcel({
      datos: filas,
      nombreArchivo: "cyber-hydrovolt-temperatura-historial",
      nombreHoja: "Sensor Temperatura",
      modulo: "monitoreo",
      esCritico: (fila) => umbralMax != null && fila["Temperatura (°C)"] > umbralMax,
    });
  };

  return (
    <section>
      <PageHeader
        title="Sensor de temperatura"
        onBack={onBack}
        SubIcon={Thermometer}
        subtitle="Turbina 1 · S-TEMP-T1 (MySQL)"
        right={<Status tone={current?.measured_value == null ? "variable" : "normal"}>{current?.measured_value == null ? "Sin datos" : "Registrado"}</Status>}
      />
      <Tiles
        items={[
          {
            label: "Última lectura registrada",
            value: temperaturaFormateada(current?.measured_value == null ? null : formatValue(current)),
            color: "#c83239",
            Icon: Thermometer,
          },
          { label: `Promedio (${period})`, value: temperaturaFormateada(average), Icon: TrendingUp },
          { label: `Máximo (${period})`, value: temperaturaFormateada(max), Icon: ArrowUp },
          { label: `Mínimo (${period})`, value: temperaturaFormateada(min), Icon: ArrowDown },
        ]}
      />
      <Panel
        title="Temperatura · Turbina 1"
        Icon={TrendingUp}
        extra={
          <div className="mon-times">
            {["1 h", "6 h", "24 h", "7 días"].map((p) => (
              <button
                type="button"
                key={p}
                aria-pressed={period === p}
                className={period === p ? "selected" : ""}
                onClick={() => setPeriod(p)}
              >
                {p}
              </button>
            ))}
          </div>
        }
      >
        {historyError && <p className="mon-muted" role="alert">{historyError}</p>}
        <div key={period}>
          <MonitoreoData sensorCode="S-TEMP-T1" unit="°C" nombre="Temperatura" hours={hours} />
        </div>
        {count === 0 && !historyError && (
          <p className="mon-muted" role="status">
            No hay lecturas registradas en el periodo de {period}. Prueba otro intervalo;
            el valor actual es la última lectura almacenada, no una medición en vivo.
          </p>
        )}
        {period !== "1 h" && (
          <p className="mon-muted" style={{ fontSize: 14, margin: "8px 0 0" }}>
            El historial se limita a 300 registros por consulta.
          </p>
        )}
      </Panel>
      <Panel title="Umbral y eventos" Icon={ShieldAlert}>
        <div className="mon-info-grid">
          <div className="mon-info">
            <span>Umbral actual</span>
            <p>{threshold?.enabled ? `${threshold.max} °C (demo)` : "Sin umbral validado"}</p>
          </div>
          <div className="mon-info">
            <span>Lecturas sobre umbral ({period})</span>
            <p>{excedencias === null ? "Sin umbral configurado" : String(excedencias.length)}</p>
          </div>
          <div className="mon-info">
            <span>Última excedencia del periodo</span>
            <p>{ultimaExcedencia
              ? `${ultimaExcedencia.value.toFixed(1)} °C · ${new Date(ultimaExcedencia.captured_at).toLocaleString("es-MX")}`
              : excedencias === null ? "Sin umbral configurado" : "Sin excedencias registradas"}</p>
          </div>
        </div>
        <div className="mon-action-row">
          {canEdit && <button type="button" onClick={onThresholds}>
            Editar umbral (demostración)
          </button>}
          <button type="button" onClick={() => setShowAlert(true)}>
            Ver ejemplo de alerta (demo)
          </button>
          <button type="button" onClick={handleExportExcel}>
            Exportar datos (Excel)
          </button>
        </div>
        {showAlert && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Alerta ALT-042"
            className="ch-modal-overlay anim-overlay"
            onClick={() => setShowAlert(false)}
          >
            <div
              className="ch-modal anim-modal"
              style={{ minHeight: 0, maxWidth: 520, padding: 25 }}
              onClick={(e) => e.stopPropagation()}
            >
              <div className="mon-head" style={{ marginBottom: 12 }}>
                <h2 style={{ margin: 0, fontWeight: 800, color: "#112b50" }}>
                  Alerta ALT-042
                </h2>
                <button
                  type="button"
                  onClick={() => setShowAlert(false)}
                  className="mon-secondary"
                >
                  Cerrar ×
                </button>
              </div>
              <p>
                <strong>Temperatura alta · Turbina 1</strong>
              </p>
              <p>
                Valor simulado: 78 °C. Umbral configurado: {threshold?.max} °C.
              </p>
              <p className="mon-muted">
                Ejemplo fijo de la interfaz, no generado a partir de MySQL.
                No es confirmación de un ciberataque.
              </p>
              <div className="mon-action-row">
                <button
                  type="button"
                  onClick={() => {
                    setShowAlert(false);
                    onNavigate?.("Centro de alertas");
                  }}
                >
                  Ir al Centro de alertas
                </button>
              </div>
            </div>
          </div>
        )}
      </Panel>
      <StatusBar sensores={telemetry ? `${telemetry.rows.filter(r => r.measured_value != null).length}/${telemetry.rows.length}` : "—"} updatedAt={telemetry?.checkedAt} label="Lecturas registradas en MySQL" />
    </section>
  );
}