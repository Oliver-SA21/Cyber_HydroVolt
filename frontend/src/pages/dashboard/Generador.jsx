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
  Zap,
  Thermometer,
  Activity,
  Cpu,
  CheckCircle2,
  ArrowUpRight,
} from "lucide-react";
import "./css/Generador.css";
const rows = [
  ["14:06", "Potencia", "74.2", "MW"],
  ["14:05", "Temperatura", "61.0", "°C"],
  ["14:04", "Potencia", "73.8", "MW"],
  ["14:03", "Temperatura", "60.8", "°C"],
];
export default function Generador({ numero = 1, onBack }) {
  const power = numero === 1 ? 74 : 73;
  const temp = numero === 1 ? 61 : 63;
  return (
    <section className="ch-premium ch-generador">
      <header className="cp-heading">
        <div>
          <button className="cp-back" onClick={onBack}>
            ‹ Dashboard
          </button>
          <h1>Generador {numero}</h1>
          <p className="cp-subtitle">
            Producción eléctrica y rendimiento del equipo
          </p>
        </div>
        <span className="cp-status">
          <i /> Generación estable
        </span>
      </header>
      <div className="cp-gen-banner">
        <div className="cp-gen-symbol">
          <Zap size={39} />
        </div>
        <div>
          <span className="cp-eyebrow">ENERGÍA PRODUCIDA · SIMULACIÓN</span>
          <h2>{power} MW</h2>
          <p>Potencia actual del Generador {numero}</p>
        </div>
        <span className="cp-gen-chip">
          <CheckCircle2 size={16} /> Operación normal
        </span>
      </div>
      <div className="cp-kpi-row">
        {[
          ["Potencia", power + " MW", "Salida actual", Zap],
          ["Temperatura", temp + " °C", "Dentro del rango", Thermometer],
          [
            "Turbina asociada",
            "Turbina " + numero,
            "Acoplamiento activo",
            Activity,
          ],
          ["Eficiencia", "96.8 %", "Valor ilustrativo", Cpu],
        ].map(([name, val, sub, Icon]) => (
          <div className="cp-kpi" key={name}>
            <div className="cp-kpi-top">
              {name}
              <span className="cp-kpi-icon">
                <Icon size={18} />
              </span>
            </div>
            <strong>{val}</strong>
            <small>{sub}</small>
          </div>
        ))}
      </div>
      <div className="cp-grid">
        <article className="cp-panel">
          <div className="cp-panel-head">
            <div>
              <h2>Potencia generada</h2>
              <p className="cp-muted">
                Tendencia de producción durante la última hora
              </p>
            </div>
            <span className="cp-pill">Estable</span>
          </div>
          <Grafica
            values={[60, 65, 63, 70, 68, 73, 70, 76, 72, 69, 67, 70]}
            max={100}
          />
          <div className="cp-chart-labels">
            <span>10:00</span>
            <span>10:30</span>
            <span>11:00</span>
          </div>
        </article>
        <article className="cp-panel">
          <div className="cp-panel-head">
            <h2>Comparativo de generadores</h2>
            <span className="cp-muted">Potencia actual</span>
          </div>
          <div className="cp-gen-bars">
            <div className="cp-gen-bar-col">
              <strong>74 MW</strong>
              <div className="cp-gen-bar">
                <span style={{ height: "92%" }} />
              </div>
              <small>Generador 1</small>
            </div>
            <div className="cp-gen-bar-col">
              <strong>73 MW</strong>
              <div className="cp-gen-bar secondary">
                <span style={{ height: "90%" }} />
              </div>
              <small>Generador 2</small>
            </div>
          </div>
          <p className="cp-gen-note">
            La producción se mantiene equilibrada entre los dos equipos.
          </p>
        </article>
      </div>
      <article className="cp-panel">
        <div className="cp-panel-head">
          <h2>Historial de mediciones</h2>
          <span className="cp-muted">Últimas lecturas del dispositivo</span>
        </div>
        <div className="cp-table-wrap">
          <table className="cp-table">
            <thead>
              <tr>
                <th>Hora</th>
                <th>Parámetro</th>
                <th>Valor</th>
                <th>Unidad</th>
                <th>Estado</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row, i) => (
                <tr key={i}>
                  {row.map((col, j) => (
                    <td key={j}>{col}</td>
                  ))}
                  <td>
                    <span className="cp-pill">Normal</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </section>
  );
}
