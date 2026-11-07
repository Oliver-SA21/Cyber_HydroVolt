import { useState } from "react";
import { Graph, Tiles, Panel, Status } from "./Monitoreo.jsx";
const values = [60, 61, 62, 63, 62, 61, 64, 65, 64, 66, 69, 73, 78, 76, 72];
export default function SensorTemperatura({
  onBack,
  onThresholds,
  threshold,
  onNavigate,
}) {
  const [period, setPeriod] = useState("1 h");
  const [showAlert, setShowAlert] = useState(false);
  const exportCsv = () => {
    const csv =
      "hora,temperatura_c\n" +
      values
        .map((v, i) => `10:${String(i * 4).padStart(2, "0")},${v}`)
        .join("\n");
    const url = URL.createObjectURL(
      new Blob([csv], { type: "text/csv;charset=utf-8" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "cyber-hydrovolt-temperatura-simulada.csv";
    a.click();
    URL.revokeObjectURL(url);
  };
  return (
    <section>
      <header className="mon-head">
        <h1>
          <button type="button" className="mon-crumb" onClick={onBack}>
            Monitoreo
          </button>{" "}
          › Sensor de temperatura
        </h1>
        <Status tone="alta">Alta</Status>
      </header>
      <Tiles
        items={[
          { label: "Valor actual", value: "78 °C", color: "#b63434" },
          { label: "Promedio (1 h)", value: "66.4 °C" },
          { label: "Máximo", value: "78 °C" },
          { label: "Mínimo", value: "60 °C" },
        ]}
      />
      <Panel
        title="Temperatura · Turbina 1"
        extra={
          <div className="mon-times">
            {["1 h", "6 h", "24 h", "7 días"].map((p) => (
              <button
                type="button"
                key={p}
                className={period === p ? "selected" : ""}
                onClick={() => setPeriod(p)}
              >
                {p}
              </button>
            ))}
          </div>
        }
      >
        <Graph
          data={values}
          min={50}
          max={90}
          threshold={threshold?.enabled ? Number(threshold.max) : null}
          anomalyIndex={12}
          label={`Serie de temperatura de demostración, selección ${period}`}
        />
        {period !== "1 h" && (
          <p className="mon-muted" style={{ fontSize: 14 }}>
            Vista de demostración: aún no contamos con series históricas
            diferentes para {period}.
          </p>
        )}
      </Panel>
      <Panel title="Umbral y eventos">
        <div
          className="mon-generator-grid"
          style={{
            gridTemplateColumns: "repeat(3,minmax(0,1fr))",
            marginBottom: 8,
          }}
        >
          <div>
            <span className="mon-muted">Umbral actual</span>
            <p style={{ fontSize: 20, margin: "7px 0" }}>
              {threshold?.enabled ? `${threshold.max} °C` : "Desactivado"}
            </p>
          </div>
          <div>
            <span className="mon-muted">Eventos fuera de umbral hoy</span>
            <p style={{ fontSize: 20, margin: "7px 0" }}>3</p>
          </div>
          <div>
            <span className="mon-muted">Última anomalía</span>
            <p style={{ fontSize: 20, margin: "7px 0" }}>
              14:06 · Alerta ALT-042
            </p>
          </div>
        </div>
        <div className="mon-action-row">
          <button type="button" onClick={onThresholds}>
            Editar umbral
          </button>
          <button type="button" onClick={() => setShowAlert(true)}>
            Ver alerta ALT-042
          </button>
          <button type="button" onClick={exportCsv}>
            Exportar datos (CSV)
          </button>
        </div>
        {showAlert && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Alerta ALT-042"
            className="ch-modal-overlay"
            onClick={() => setShowAlert(false)}
          >
            <div
              className="ch-modal"
              style={{ minHeight: 0, maxWidth: 520, padding: 25 }}
              onClick={(e) => e.stopPropagation()}
            >
              <div className="mon-head">
                <h2 style={{ margin: 0, fontWeight: 400 }}>Alerta ALT-042</h2>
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
    </section>
  );
}
