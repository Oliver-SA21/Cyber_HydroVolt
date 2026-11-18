import React from "react";
export function Grafica({
  values,
  threshold,
  max = 100,
  color = "#2c82ed",
  height = 220,
  fill = true,
  marker = false,
}) {
  const w = 700,
    p = 24,
    b = height - 20;
  const xy = values.map((v, i) => [
    p + (i * (w - 2 * p)) / (values.length - 1),
    b - (v / max) * (height - 48),
  ]);
  const pts = xy.map((q) => q.join(",")).join(" ");
  const line = xy.map((q, i) => (i ? "L" : "M") + q[0] + " " + q[1]).join(" ");
  const area = line + ` L${xy.at(-1)[0]} ${b} L${p} ${b} Z`;
  const ty = threshold == null ? null : b - (threshold / max) * (height - 48);
  const peak = xy.reduce((a, c) => (c[1] < a[1] ? c : a), xy[0]);
  return (
    <svg
      className="cp-chart"
      viewBox={`0 0 ${w} ${height}`}
      role="img"
      aria-label="Gráfica ilustrativa con datos simulados"
    >
      <defs>
        <linearGradient id="cpArea" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity=".18" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      {[0, 1, 2, 3].map((i) => (
        <line
          key={i}
          x1={p}
          x2={w - p}
          y1={30 + (i * (b - 30)) / 3}
          y2={30 + (i * (b - 30)) / 3}
          stroke="#e6eef8"
          strokeDasharray="4 6"
        />
      ))}
      {ty !== null && (
        <>
          <line
            x1={p}
            x2={w - p}
            y1={ty}
            y2={ty}
            stroke="#ef9b3b"
            strokeDasharray="7 6"
            strokeWidth="1.5"
          />
          <text
            x={w - p}
            y={ty - 9}
            textAnchor="end"
            fill="#b17c2d"
            fontSize="12"
          >
            Umbral
          </text>
        </>
      )}
      {fill && <path d={area} fill="url(#cpArea)" />}
      <polyline
        points={pts}
        fill="none"
        stroke={color}
        strokeWidth="3.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {marker && (
        <>
          <circle
            cx={peak[0]}
            cy={peak[1]}
            r="9"
            fill="white"
            stroke="#e54b59"
            strokeWidth="3"
          />
          <circle cx={peak[0]} cy={peak[1]} r="3" fill="#e54b59" />
        </>
      )}
    </svg>
  );
}
import {
  Gauge,
  Thermometer,
  Activity,
  Zap,
  AlertTriangle,
  CheckCircle2,
  ArrowUpRight,
  ShieldCheck,
  Clock3,
} from "lucide-react";
import "./css/Turbina.css";
const data = {
  1: {
    temp: 78,
    pressure: "24.1",
    power: 74,
    values: [49, 51, 53, 50, 55, 57, 54, 62, 72, 88, 83, 75],
    alert: true,
    model: "Falla operativa",
    confidence: 78,
  },
  2: {
    temp: 61,
    pressure: "24.0",
    power: 74,
    values: [55, 56, 57, 56, 58, 59, 58, 59, 60, 58, 59, 58],
    alert: false,
    model: "Comportamiento normal",
    confidence: 94,
  },
};
export default function Turbina({
  numero = 1,
  onBack,
  onNavigate,
  onShowAlerts,
}) {
  const d = data[numero] || data[1];
  const jump = (s) => onNavigate?.(s);
  return (
    <section className="ch-premium ch-turbina">
      <header className="cp-heading">
        <div>
          <button className="cp-back" onClick={onBack}>
            ‹ Dashboard
          </button>
          <h1>
            Turbina {numero}{" "}
            <span className="cp-muted">/ Supervisión operativa</span>
          </h1>
          <p className="cp-subtitle">
            Parámetros de operación y detección de anomalías
          </p>
        </div>
        <span className={"cp-status " + (d.alert ? "danger" : "")}>
          <i />
          {d.alert ? "Atención requerida" : "Operación normal"}
        </span>
      </header>
      <div className={"cp-turbine-banner " + (d.alert ? "issue" : "")}>
        <div className="cp-banner-symbol">
          <Gauge size={35} />
        </div>
        <div className="cp-banner-copy">
          <span className="cp-eyebrow">ESTADO EN TIEMPO REAL · SIMULADO</span>
          <h2>
            {d.alert
              ? "Temperatura fuera de umbral"
              : "Todos los indicadores estables"}
          </h2>
          <p>
            {d.alert
              ? "La Turbina 1 registró una lectura de 78 °C. Se recomienda verificar el sistema de refrigeración."
              : "La Turbina 2 se encuentra dentro de los rangos de operación establecidos."}
          </p>
        </div>
        <div className="cp-banner-number">
          <span>{d.temp}°C</span>
          <small>Temperatura actual</small>
        </div>
      </div>
      <div className="cp-kpi-row">
        {[
          ["RPM", "600", "Velocidad nominal", Gauge],
          [
            "Temperatura",
            `${d.temp} °C`,
            d.alert ? "Sobre el umbral" : "Dentro del rango",
            Thermometer,
          ],
          ["Presión", `${d.pressure} bar`, "Estable", Activity],
          ["Potencia", `${d.power} MW`, "Generación activa", Zap],
        ].map(([title, val, sub, Icon]) => (
          <div className="cp-kpi" key={title}>
            <div className="cp-kpi-top">
              {title}
              <span className="cp-kpi-icon">
                <Icon size={17} />
              </span>
            </div>
            <strong
              className={title === "Temperatura" && d.alert ? "cp-hot" : ""}
            >
              {val}
            </strong>
            <small>{sub}</small>
          </div>
        ))}
      </div>
      <div className="cp-grid">
        <article className="cp-panel">
          <div className="cp-panel-head">
            <div>
              <h2>Comportamiento térmico</h2>
              <p className="cp-muted">Lecturas de la última hora</p>
            </div>
            <span className="cp-pill amber">Umbral: 72 °C</span>
          </div>
          <Grafica
            values={d.values}
            threshold={72}
            max={110}
            marker={d.alert}
          />
          <div className="cp-chart-labels">
            <span>10:00</span>
            <span>10:30</span>
            <span>11:00</span>
          </div>
        </article>
        <article className="cp-panel cp-alerts">
          <div className="cp-panel-head">
            <h2>Eventos y alertas</h2>
            <span className={"cp-pill " + (d.alert ? "red" : "")}>
              {d.alert ? "3 eventos" : "Sin eventos"}
            </span>
          </div>
          {d.alert ? (
            [
              ["Temperatura elevada", "Alta", Thermometer],
              ["Variación de presión", "Media", Activity],
              ["RPM fuera de rango", "Baja", Gauge],
            ].map(([title, level, Icon]) => (
              <div className="cp-alert-entry" key={title}>
                <span className="cp-alert-icon">
                  <Icon size={18} />
                </span>
                <div>
                  <strong>{title}</strong>
                  <small>Evento operativo · Simulado</small>
                </div>
                <span
                  className={
                    "cp-pill " +
                    (level === "Alta"
                      ? "red"
                      : level === "Media"
                        ? "amber"
                        : "")
                  }
                >
                  {level}
                </span>
              </div>
            ))
          ) : (
            <div className="cp-empty">
              <CheckCircle2 size={42} />
              <strong>Sin alertas activas</strong>
              <p>Los indicadores de la turbina permanecen estables.</p>
            </div>
          )}
          <button
            className="cp-btn cp-alert-button"
            onClick={() => jump("Centro de alertas")}
          >
            Abrir centro de alertas <ArrowUpRight size={15} />
          </button>
        </article>
      </div>
      <article className="cp-panel cp-bottom">
        <div className="cp-panel-head">
          <h2>Diagnóstico y acciones</h2>
          <span className="cp-muted">Resultado de IA de demostración</span>
        </div>
        <div className="cp-diagnosis">
          <div>
            <Zap size={19} />
            <span>Generador asociado</span>
            <strong>Generador {numero}</strong>
          </div>
          <div>
            <ShieldCheck size={19} />
            <span>Clasificación IA</span>
            <strong>{d.model}</strong>
          </div>
          <div>
            <Activity size={19} />
            <span>Confianza</span>
            <strong>{d.confidence} %</strong>
          </div>
          <div>
            <Clock3 size={19} />
            <span>Última lectura</span>
            <strong>Hace 2 s</strong>
          </div>
        </div>
        <div className="cp-actions">
          <button className="cp-btn primary" onClick={() => jump("Monitoreo")}>
            Ver en Monitoreo
          </button>
          <button className="cp-btn" onClick={() => onShowAlerts?.()}>
            Ver alertas
          </button>
          <button className="cp-btn" onClick={() => jump("Reportes")}>
            Generar reporte
          </button>
        </div>
      </article>
    </section>
  );
}
