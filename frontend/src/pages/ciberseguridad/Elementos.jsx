import React from "react";
export const colors = {
  red: "#bb3030",
  green: "#3f791e",
  amber: "#975500",
  blue: "#1d63aa",
  muted: "#8d8b84",
};
export function Title({
  section = "Ciberseguridad",
  detail,
  aside,
  onBack,
  badge,
}) {
  return (
    <div className="cy-header">
      <h1>
        {detail ? (
          <>
            <button className="cy-back" onClick={onBack}>
              {section}
            </button>
            <span> › {detail}</span>
          </>
        ) : (
          section
        )}
      </h1>
      {badge ? (
        <Pill tone={badge === "Sospechosa" ? "red" : "green"}>{badge}</Pill>
      ) : (
        <span className="cy-muted">{aside || "Red industrial simulada"}</span>
      )}
    </div>
  );
}
export function Pill({ tone = "neutral", children }) {
  return <span className={"cy-pill cy-" + tone}>{children}</span>;
}
export function Stats({ items }) {
  return (
    <div className="cy-stats">
      {items.map((x, i) => (
        <div className="cy-stat" key={i}>
          <span>{x.label}</span>
          <strong style={{ color: x.tone ? colors[x.tone] : undefined }}>
            {x.value}
          </strong>
        </div>
      ))}
    </div>
  );
}
export function Panel({ title, children, extra, className = "" }) {
  return (
    <section className={"cy-panel " + className}>
      <div className="cy-panel-head">
        <h2>{title}</h2>
        {extra}
      </div>
      {children}
    </section>
  );
}
export function BarChart({
  values = [30, 33, 31, 36, 75, 37, 33, 34],
  color = "#3889dc",
  labels = ["10", "11", "12", "13", "14", "15", "16", "17"],
}) {
  const max = Math.max(...values, 1);
  return (
    <div className="cy-bars">
      {values.map((v, i) => (
        <div className="cy-bar-cell" key={i}>
          <div
            className="cy-bar"
            style={{ height: `${(v / max) * 82}%`, background: color }}
          />
          <small>{labels[i] || i}</small>
        </div>
      ))}
    </div>
  );
}
export function LineChart({
  values,
  threshold,
  anomalyIndex,
  low = 0,
  high = 100,
}) {
  const x = (i) => 14 + i * (986 / (values.length - 1));
  const y = (v) => 232 - ((v - low) / (high - low)) * 205;
  const points = values.map((v, i) => `${x(i)},${y(v)}`).join(" ");
  return (
    <svg
      className="cy-chart"
      viewBox="0 0 1010 280"
      role="img"
      aria-label="Gráfica de tráfico simulado"
    >
      <line x1="14" y1="12" x2="14" y2="232" stroke="#b9b7b0" />
      <line x1="14" y1="232" x2="1000" y2="232" stroke="#b9b7b0" />
      {threshold !== undefined && (
        <>
          <line
            x1="14"
            x2="1000"
            y1={y(threshold)}
            y2={y(threshold)}
            stroke="#99978e"
            strokeDasharray="6 6"
          />
          <text x="22" y={y(threshold) - 8} fill="#929088" fontSize="16">
            umbral
          </text>
        </>
      )}
      <polyline
        points={points}
        fill="none"
        stroke="#63635f"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      {Number.isInteger(anomalyIndex) && (
        <>
          <circle
            cx={x(anomalyIndex)}
            cy={y(values[anomalyIndex])}
            r="9"
            fill="none"
            stroke="#e64747"
            strokeWidth="3"
          />
          <text
            x={x(anomalyIndex) - 18}
            y={y(values[anomalyIndex]) - 20}
            textAnchor="end"
            fontSize="16"
            fill="#c32c2c"
          >
            anomalía
          </text>
        </>
      )}
      <text x="14" y="273" fontSize="16" fill="#93918a">
        10:00
      </text>
      <text x="505" y="273" fontSize="16" textAnchor="middle" fill="#93918a">
        10:30
      </text>
      <text x="1000" y="273" fontSize="16" textAnchor="end" fill="#93918a">
        11:00
      </text>
    </svg>
  );
}
export function DownloadCsv(name, headers, rows) {
  const csv = [headers, ...rows]
    .map((row) =>
      row.map((v) => '"' + String(v).replaceAll('"', '""') + '"').join(","),
    )
    .join("\r\n");
  const blob = new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export const exampleLogs = [
  {
    id: 1,
    date: "26/10 14:06",
    time: "14:06",
    user: "admin",
    ip: "192.168.1.45",
    origin: "Interno",
    result: "Fallido",
  },
  {
    id: 2,
    date: "26/10 14:05",
    time: "14:05",
    user: "admin",
    ip: "192.168.1.45",
    origin: "Interno",
    result: "Fallido",
  },
  {
    id: 3,
    date: "26/10 13:58",
    time: "13:58",
    user: "operador1",
    ip: "10.0.0.12",
    origin: "Interno",
    result: "Exitoso",
  },
  {
    id: 4,
    date: "26/10 13:40",
    time: "13:40",
    user: "desconocido",
    ip: "203.0.113.8",
    origin: "Externo",
    result: "Bloqueado",
  },
  {
    id: 5,
    date: "26/10 13:22",
    time: "13:22",
    user: "analista",
    ip: "10.0.0.20",
    origin: "Interno",
    result: "Exitoso",
  },
  {
    id: 6,
    date: "26/10 13:05",
    time: "13:05",
    user: "admin",
    ip: "192.168.1.45",
    origin: "Interno",
    result: "Fallido",
  },
  {
    id: 7,
    date: "26/10 12:51",
    time: "12:51",
    user: "operador2",
    ip: "10.0.0.15",
    origin: "Interno",
    result: "Exitoso",
  },
  {
    id: 8,
    date: "26/10 12:30",
    time: "12:30",
    user: "desconocido",
    ip: "198.51.100.4",
    origin: "Externo",
    result: "Bloqueado",
  },
];
export const logTone = (r) =>
  r === "Exitoso" ? "green" : r === "Fallido" ? "amber" : "red";
