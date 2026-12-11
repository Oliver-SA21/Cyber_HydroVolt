import { useEffect, useState } from "react";
import {
  Thermometer,
  TrendingUp,
  ArrowUp,
  ArrowDown,
  ShieldAlert,
} from "lucide-react";
import {
  Graph,
  Tiles,
  Panel,
  Status,
  PageHeader,
  StatusBar,
} from "./Monitoreo.jsx";
import { exportarExcel } from "../../utils/exportarExcel.js";
import { useSensorHistory, formatValue } from "./useMonitoreoApi.js";
import MonitoreoData from "./MonitoreoData.jsx";

const values = [60, 61, 62, 63, 62, 61, 64, 65, 64, 66, 69, 73, 78, 76, 72];

export default function SensorTemperatura({
  onBack,
  onThresholds,
  threshold,
  onNavigate,
  telemetry,
  canEdit = false,
}) {
  const [period, setPeriod] = useState("1 h");
  const [showAlert, setShowAlert] = useState(false);
  const hours = period === "7 días" ? 168 : period === "24 h" ? 24 : period === "6 h" ? 6 : 1;
  const { items: history } = useSensorHistory('S-TEMP-T1', hours);
  const current = telemetry?.byCode('S-TEMP-T1');
  const temps = history.map(r => Number(r.measured_value));
  const average = temps.length ? (temps.reduce((a,b)=>a+b,0)/temps.length).toFixed(1) : '—';
  const max = temps.length ? String(Math.max(...temps)) : '—';
  const min = temps.length ? String(Math.min(...temps)) : '—';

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
    const umbralMax = threshold?.enabled ? Number(threshold.max) : 75;

    if (!history.length) return;
    const filas = history.map(r => ({
      Fecha: new Date(r.captured_at).toLocaleString('es-MX'),
      "Temperatura (°C)": Number(r.measured_value),
      Origen: r.data_origin,
      Estado: threshold?.enabled && Number(r.measured_value) >= umbralMax ? 'Fuera de umbral de demostración' : 'Registrado',
    }));

    exportarExcel({
      datos: filas,
      nombreArchivo: "cyber-hydrovolt-temperatura-historial",
      nombreHoja: "Sensor Temperatura",
      modulo: "monitoreo",
      esCritico: (fila) => Boolean(threshold?.enabled) && fila["Temperatura (°C)"] >= umbralMax,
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
            label: "Valor actual",
            value: `${formatValue(current)} °C`,
            color: "#c83239",
            Icon: Thermometer,
          },
          { label: "Promedio (1 h)", value: `${average} °C`, Icon: TrendingUp },
          { label: "Máximo", value: `${max} °C`, Icon: ArrowUp },
          { label: "Mínimo", value: `${min} °C`, Icon: ArrowDown },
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
        <div key={period}>
          <MonitoreoData sensorCode="S-TEMP-T1" unit="°C" nombre="Temperatura" hours={hours} />
        </div>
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
            <span>Eventos fuera de umbral hoy</span>
            <p>—</p>
          </div>
          <div className="mon-info">
            <span>Última anomalía</span>
            <p>Sin eventos vinculados en MySQL</p>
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
                Requiere revisión. No es confirmación de un ciberataque.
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