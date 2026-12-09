import "./css/UI.css";
import React, { useId } from "react";
import ContadorAnimado from "../../components/ContadorAnimado.jsx";

export const C = {
  border: "#d7e6fb",
  gray: "#f0f6ff",
  ink: "#102f55",
  muted: "#66809f",
  blue: "#0969d9",
  navy: "#15375e",
  green: "#12b76a",
  red: "#ef4444",
  orange: "#f59e0b",
};

export const panel = {
  border: `1px solid ${C.border}`,
  borderRadius: 13,
  background: "#ffffff",
  padding: 22,
  boxShadow: "0 5px 18px rgba(30,91,160,.055)",
};

export const field = {
  background: "#ffffff",
  border: `1px solid ${C.border}`,
  borderRadius: 9,
  padding: "11px 15px",
  font: "inherit",
  fontSize: 15,
  color: C.ink,
  minWidth: 0,
  outlineColor: C.blue,
};

export const btn = {
  ...field,
  cursor: "pointer",
  textAlign: "center",
  transition: "all .2s ease",
};

export const blueBtn = {
  ...btn,
  background: C.blue,
  color: "#ffffff",
  borderColor: C.blue,
  fontWeight: 600,
  boxShadow: "0 3px 8px rgba(9,105,217,.16)",
};

export function Cabecera({ titulo, subtitulo, onBack, badge }) {
  return (
    <div className="ch-shared-header">
      <div>
        {onBack && titulo.includes(" › ") ? (
          <>
            <button
              type="button"
              className="ch-shared-back anim-link"
              onClick={onBack}
            >
              ‹ {titulo.split(" › ")[0]}
            </button>
            <h1 className="ch-shared-header-title">
              {titulo.split(" › ").slice(1).join(" › ")}
            </h1>
          </>
        ) : (
          <h1 className="ch-shared-header-title">{titulo}</h1>
        )}

        {subtitulo && (
          <p className="ch-shared-header-subtitle" style={{ margin: 0 }}>
            {subtitulo}
          </p>
        )}
      </div>

      {badge && <Etiqueta valor={badge} />}
    </div>
  );
}

export function Etiqueta({ valor }) {
  const cls = String(valor || "").toLowerCase();

  let bg = "#edf2f8";
  let fg = "#64748b";

  if (
    cls.includes("alta") ||
    cls.includes("fuera") ||
    cls.includes("crítica")
  ) {
    bg = "#fee8e9";
    fg = "#d92d36";
  } else if (cls.includes("media")) {
    bg = "#fff1d6";
    fg = "#b76b00";
  } else if (cls.includes("resuelta") || cls.includes("normal")) {
    bg = "#dcf7e9";
    fg = "#07864b";
  } else if (cls.includes("nueva")) {
    bg = "#e3efff";
    fg = "#0969d9";
  }

  return (
    <span
      style={{
        display: "inline-block",
        background: bg,
        color: fg,
        borderRadius: 7,
        padding: "6px 12px",
        minWidth: 66,
        textAlign: "center",
        fontSize: 12,
        fontWeight: 650,
        whiteSpace: "nowrap",
      }}
    >
      {valor}
    </span>
  );
}

export function Metrica({ label, value, color }) {
  return (
    <div
      className="anim-metrica"
      style={{
        background: "#ffffff",
        border: `1px solid ${C.border}`,
        borderRadius: 13,
        padding: "17px 20px",
        minHeight: 88,
        boxShadow: "0 4px 15px rgba(30,91,160,.05)",
      }}
    >
      <div
        style={{
          color: C.muted,
          marginBottom: 9,
          fontSize: 14,
          fontWeight: 500,
        }}
      >
        {label}
      </div>

      <div
        style={{
          fontSize: 29,
          fontWeight: 750,
          color: color || C.ink,
        }}
      >
        <ContadorAnimado valor={value} />
      </div>
    </div>
  );
}

export function Barra({ label, value, color = "#2584e8", suffix = "%" }) {
  return (
    <div style={{ margin: "17px 0" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          gap: 10,
          color: C.muted,
          fontSize: 14,
          fontWeight: 500,
        }}
      >
        <span>{label}</span>
        <span style={{ color: C.ink, fontWeight: 650 }}>
          {value}
          {suffix}
        </span>
      </div>

      <div
        style={{
          height: 8,
          background: "#e6edf6",
          borderRadius: 20,
          marginTop: 8,
          overflow: "hidden",
        }}
      >
        <div
          className="anim-barra-fill"
          style={{
            height: "100%",
            width: `${Math.min(100, Math.max(0, value))}%`,
            background: color,
            borderRadius: 20,
            transition: "width .6s ease",
          }}
        />
      </div>
    </div>
  );
}

export function Modal({ title, onClose, children, footer }) {
  return (
    <div
      role="presentation"
      className="anim-overlay"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(10,35,65,.48)",
        backdropFilter: "blur(3px)",
        zIndex: 200,
        display: "grid",
        placeItems: "center",
        padding: 16,
      }}
    >
      <section
        role="dialog"
        className="anim-modal"
        aria-modal="true"
        aria-label={title}
        style={{
          width: "min(680px,100%)",
          maxHeight: "94vh",
          overflow: "auto",
          background: "white",
          border: `1px solid ${C.border}`,
          borderRadius: 16,
          boxShadow: "0 15px 50px rgba(15,50,90,.20)",
        }}
      >
        <header
          style={{
            padding: "22px 30px",
            borderBottom: `1px solid ${C.border}`,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <h2
            style={{
              fontSize: 21,
              fontWeight: 700,
              color: C.ink,
              margin: 0,
            }}
          >
            {title}
          </h2>

          <button
            aria-label="Cerrar"
            onClick={onClose}
            style={{
              border: 0,
              background: "none",
              color: C.muted,
              cursor: "pointer",
              fontSize: 27,
            }}
          >
            ×
          </button>
        </header>

        <div style={{ padding: 30 }}>{children}</div>

        {footer && (
          <footer
            style={{
              display: "flex",
              gap: 16,
              padding: "0 30px 30px",
            }}
          >
            {footer}
          </footer>
        )}
      </section>
    </div>
  );
}

export function Graph({
  points = [39, 42, 45, 43, 48, 50, 49, 55, 62, 77, 91, 85, 77],
  threshold = 75,
  hot = 10,
}) {
  // Se mantienen las lecturas originales; los ejes se calculan desde ellas.
  const id = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const fillId = `ch-graph-fill-${id}`;
  const safePoints = Array.isArray(points) && points.length
    ? points.map(Number).filter(Number.isFinite)
    : [0];
  if (!safePoints.length) safePoints.push(0);

  const validThreshold = Number.isFinite(Number(threshold)) ? Number(threshold) : 75;
  const lowest = Math.min(...safePoints, validThreshold);
  const highest = Math.max(...safePoints, validThreshold);
  const minValue = Math.floor((lowest - 8) / 10) * 10;
  const maxValue = Math.ceil((highest + 8) / 10) * 10;
  const valueRange = Math.max(1, maxValue - minValue);

  const left = 64;
  const right = 742;
  const top = 48;
  const bottom = 257;
  const xFor = (i) => left + (i / Math.max(1, safePoints.length - 1)) * (right - left);
  const yFor = (v) => bottom - ((v - minValue) / valueRange) * (bottom - top);
  const coords = safePoints.map((v, i) => ({ x: xFor(i), y: yFor(v) }));
  const linePath = coords.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x.toFixed(2)} ${p.y.toFixed(2)}`).join(" ");
  const fillPath = `${linePath} L ${coords.at(-1).x} ${bottom} L ${coords[0].x} ${bottom} Z`;
  const anomalousIndex = Math.min(Math.max(Math.round(Number(hot) || 0), 0), coords.length - 1);
  const anomaly = coords[anomalousIndex];
  const end = coords.at(-1);
  const ticks = Array.from({ length: 5 }, (_, i) => minValue + (valueRange * i) / 4);
  const thresholdY = yFor(validThreshold);
  const labelX = Math.max(left + 45, Math.min(right - 45, anomaly.x));
  const labelY = anomaly.y < top + 28 ? anomaly.y + 28 : anomaly.y - 17;
  const bubbleX = right - 95;
  const bubbleY = Math.max(top, Math.min(bottom - 36, end.y - 45));

  return (
    <svg
      className="ch-monitor-graph"
      viewBox="0 0 780 313"
      role="img"
      aria-label={`Gráfica de mediciones simuladas. Valor final ${safePoints.at(-1)}. Umbral ${validThreshold}. Anomalía señalada en la lectura ${anomalousIndex + 1}.`}
    >
      <defs>
        <linearGradient id={fillId} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="#64adf7" stopOpacity="0.32" />
          <stop offset="100%" stopColor="#64adf7" stopOpacity="0.025" />
        </linearGradient>
      </defs>

      {ticks.map((value, i) => {
        const y = yFor(value);
        return (
          <g key={i}>
            <line x1={left} y1={y} x2={right} y2={y} stroke="#d5e4f7" strokeDasharray="4 5" />
            <text className="ch-monitor-graph-tick" x={left - 13} y={y + 4} textAnchor="end">
              {Number.isInteger(value) ? value : value.toFixed(1)}
            </text>
          </g>
        );
      })}

      <line x1={left} y1={thresholdY} x2={right} y2={thresholdY}
        stroke="#94a9c4" strokeDasharray="7 6" strokeWidth="1.5" />
      <text x={left + 8} y={thresholdY < top + 18 ? thresholdY + 17 : thresholdY - 9}
        className="ch-monitor-graph-threshold">umbral</text>

      <path d={fillPath} fill={`url(#${fillId})`} />
      <path d={linePath} className="anim-linea" pathLength="1"
        fill="none" stroke="#1265d2" strokeWidth="3.5"
        strokeLinecap="round" strokeLinejoin="round" />

      <circle className="anim-punto" cx={anomaly.x} cy={anomaly.y} r="9"
        fill="#ffffff" stroke="#ef4444" strokeWidth="3" />
      <text className="ch-monitor-graph-anomaly anim-fade" x={labelX} y={labelY}
        textAnchor="middle">anomalía</text>

      <circle cx={end.x} cy={end.y} r="5.5" fill="#1265d2" stroke="#ffffff" strokeWidth="2.5" />
      <g transform={`translate(${bubbleX}, ${bubbleY})`}>
        <rect width="95" height="33" rx="9" fill="#ffffff" stroke="#b6d2f5" />
        <text x="47.5" y="22" textAnchor="middle" className="ch-monitor-graph-value">{safePoints.at(-1)}</text>
      </g>

      <text className="ch-monitor-graph-time" x={left} y="294">10:00</text>
      <text className="ch-monitor-graph-time" x={(left + right) / 2} y="294" textAnchor="middle">10:30</text>
      <text className="ch-monitor-graph-time" x={right} y="294" textAnchor="end">11:00</text>
    </svg>
  );
}

export function Acciones({ children }) {
  return (
    <div
      style={{
        display: "flex",
        flexWrap: "wrap",
        gap: 14,
        marginTop: 25,
      }}
    >
      {children}
    </div>
  );
}

export function descargar(nombre, texto, tipo = "text/csv;charset=utf-8") {
  let blob = new Blob([texto], { type: tipo });
  let url = URL.createObjectURL(blob);
  let a = document.createElement("a");
  a.href = url;
  a.download = nombre;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
