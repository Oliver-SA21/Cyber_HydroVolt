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
  Waves,
  Gauge,
  Droplets,
  Activity,
  ArrowRight,
  CheckCircle2,
  Zap,
} from "lucide-react";
import "./css/EmbalseConduccion.css";
const pasos = [
  {
    name: "Embalse",
    subtitle: "Reserva hídrica",
    icon: Droplets,
    state: "Normal",
  },
  {
    name: "Conducción",
    subtitle: "Transporte de agua",
    icon: Waves,
    state: "Normal",
  },
  {
    name: "Turbinas 1 y 2",
    subtitle: "Conversión mecánica",
    icon: Gauge,
    state: "1 en alerta",
  },
  {
    name: "Generadores",
    subtitle: "Energía eléctrica",
    icon: Zap,
    state: "Normal",
  },
];
export default function EmbalseConduccion({ onBack }) {
  return (
    <section className="ch-premium ch-embalse">
      <header className="cp-heading">
        <div>
          <button className="cp-back" onClick={onBack}>
            ‹ Dashboard
          </button>
          <h1>Embalse y conducción</h1>
          <p className="cp-subtitle">
            Supervisión del circuito hidráulico · Datos simulados
          </p>
        </div>
        <span className="cp-status">
          <i /> Operación estable
        </span>
      </header>
      <div className="cp-embalse-hero">
        <div>
          <span className="cp-eyebrow">CIRCUITO HIDRÁULICO</span>
          <h2>El agua que impulsa nuestra energía</h2>
          <p>
            Visualiza el estado del embalse, el caudal y la presión durante el
            proceso de generación.
          </p>
          <span className="cp-hero-chip">
            <CheckCircle2 size={15} /> 2 componentes hidráulicos normales
          </span>
        </div>
        <div className="cp-hero-visual">
          <Droplets size={66} strokeWidth={1.2} />
          <span>
            412.3 <small>m</small>
          </span>
          <label>Nivel actual del embalse</label>
        </div>
      </div>
      <div className="cp-kpi-row cp-three">
        <div className="cp-kpi">
          <div className="cp-kpi-top">
            Nivel del embalse{" "}
            <span className="cp-kpi-icon">
              <Waves size={18} />
            </span>
          </div>
          <strong>412.3 m</strong>
          <small>Dentro del rango operativo</small>
        </div>
        <div className="cp-kpi">
          <div className="cp-kpi-top">
            Caudal{" "}
            <span className="cp-kpi-icon">
              <Droplets size={18} />
            </span>
          </div>
          <strong>85 m³/s</strong>
          <small>Flujo continuo</small>
        </div>
        <div className="cp-kpi">
          <div className="cp-kpi-top">
            Presión{" "}
            <span className="cp-kpi-icon">
              <Gauge size={18} />
            </span>
          </div>
          <strong>24.1 bar</strong>
          <small>Conducción estable</small>
        </div>
      </div>
      <div className="cp-grid equal">
        <article className="cp-panel">
          <div className="cp-panel-head">
            <h2>Nivel del embalse</h2>
            <span className="cp-pill">Normal</span>
          </div>
          <Grafica
            values={[45, 49, 49, 53, 53, 53, 57, 53, 53, 53, 53, 53]}
            max={90}
          />
          <div className="cp-chart-labels">
            <span>10:00</span>
            <span>10:30</span>
            <span>11:00</span>
          </div>
        </article>
        <article className="cp-panel">
          <div className="cp-panel-head">
            <h2>Caudal de agua</h2>
            <span className="cp-muted">m³/s</span>
          </div>
          <Grafica
            values={[65, 70, 82, 78, 82, 86, 82, 82, 78, 82, 82, 82]}
            max={110}
            color="#14a8b6"
          />
          <div className="cp-chart-labels">
            <span>10:00</span>
            <span>10:30</span>
            <span>11:00</span>
          </div>
        </article>
      </div>
      <article className="cp-panel">
        <div className="cp-panel-head">
          <div>
            <h2>Recorrido del agua</h2>
            <p className="cp-muted">
              De la reserva hídrica a la producción eléctrica
            </p>
          </div>
          <Activity size={19} color="#337fdf" />
        </div>
        <div className="cp-flow">
          {pasos.map((p, i) => (
            <React.Fragment key={p.name}>
              <div className="cp-flow-step">
                <div className="cp-flow-icon">
                  <p.icon size={25} />
                </div>
                <strong>{p.name}</strong>
                <small>{p.subtitle}</small>
                <span className={p.state === "Normal" ? "good" : "bad"}>
                  {p.state}
                </span>
              </div>
              {i < 3 && <ArrowRight className="cp-flow-arrow" size={20} />}
            </React.Fragment>
          ))}
        </div>
      </article>
    </section>
  );
}
