import { useState } from "react";
import EstadoSensores from "./EstadoSensores.jsx";
import SensorTemperatura from "./SensorTemperatura.jsx";
import ConfigurarUmbrales from "./ConfigurarUmbrales.jsx";
import ContadorAnimado from "../../components/ContadorAnimado.jsx";
import GraficaHover from "../../components/GraficaHover.jsx";

const INITIAL = [
  { id: "nivel", name: "Nivel", unit: "m", min: 405, max: 416, enabled: true, modified: "Hoy 09:12" },
  { id: "caudal", name: "Caudal", unit: "m³/s", min: 70, max: 95, enabled: true, modified: "Hoy 09:12" },
  { id: "presion", name: "Presión", unit: "bar", min: 20, max: 28, enabled: true, modified: "Ayer" },
  { id: "rpm", name: "RPM", unit: "rpm", min: 580, max: 620, enabled: true, modified: "Ayer" },
  { id: "temperatura", name: "Temperatura", unit: "°C", min: 50, max: 72, enabled: true, modified: "Hoy 10:40" },
  { id: "potencia", name: "Potencia", unit: "MW", min: 60, max: 80, enabled: false, modified: "Hace 3 días" },
];
const temp1 = [60, 61, 62, 63, 62, 61, 64, 65, 64, 66, 69, 73, 78, 76, 72];
const temp2 = [59, 60, 60, 61, 60, 61, 60, 61, 62, 61, 60, 61, 61, 60, 61];
const reservoir = [410.9, 411.4, 411.4, 411.9, 411.9, 411.9, 412.4, 411.9, 411.9, 411.9, 411.9, 411.9];
const generator1 = [68, 70, 69, 72, 71, 73, 72, 74, 73, 72, 71, 72];
const generator2 = [66, 68, 70, 69, 71, 70, 72, 71, 73, 72, 70, 71];
const TABS = ["Turbina 1", "Turbina 2", "Generadores", "Embalse"];
const TONE_COLOR = { normal: "#3989e1", alta: "#e64b4b", variable: "#e8a13a" };

export function MiniLine({ data, color = "#3989e1" }) {
  const min = Math.min(...data) - 2;
  const range = Math.max(...data) - min + 2;
  const points = data
    .map((value, i) => `${(i / (data.length - 1)) * 190},${45 - ((value - min) / range) * 38}`)
    .join(" ");
  return (
    <svg viewBox="0 0 190 50" width="100%" height="50" preserveAspectRatio="none" role="img" aria-label="Tendencia de demostración">
      <polyline className="anim-linea" pathLength={1} fill="none" stroke={color} strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" points={points} />
    </svg>
  );
}

export function Graph({
  data, min = 0, max = 100, threshold, anomalyIndex, color = "#3989e1",
  compare, label, unit = "", nombre = "Valor", nombreCompare = "Comparación",
}) {
  const w = 1020, h = 290, x0 = 12, x1 = 1004, top = 15, bottom = 244;
  const y = (v) => bottom - ((v - min) / (max - min)) * (bottom - top);
  const x = (i, n) => x0 + (i / (n - 1)) * (x1 - x0);
  const pts = (values) => values.map((v, i) => `${x(i, values.length)},${y(v)}`).join(" ");
  const hora = (i, n) => {
    const m = Math.round((i / (n - 1)) * 60);
    return m >= 60 ? "11:00" : `10:${String(m).padStart(2, "0")}`;
  };
  const fmt = (v) => (unit ? `${v} ${unit}` : String(v));
  const puntos = data.map((v, i) => ({
    x: x(i, data.length),
    y: y(v),
    titulo: hora(i, data.length),
    filas: [
      { nombre, valor: fmt(v), color },
      ...(compare && compare[i] != null ? [{ nombre: nombreCompare, valor: fmt(compare[i]), color: "#b2b0a9" }] : []),
    ],
  }));
  const isMark = Number.isInteger(anomalyIndex) && anomalyIndex >= 0 && anomalyIndex < data.length;
  const area = `${x0},${bottom} ${pts(data)} ${x1},${bottom}`;
  return (
    <GraficaHover ancho={w} alto={h} puntos={puntos}>
      <svg className="mon-graph" viewBox={`0 0 ${w} ${h}`} role="img" aria-label={label || "Gráfica con datos simulados"}>
        {[0.25, 0.5, 0.75].map((f) => (
          <line key={f} x1={x0} x2={x1} y1={bottom - f * (bottom - top)} y2={bottom - f * (bottom - top)} stroke="#ecebe6" strokeWidth="1" />
        ))}
        <line x1={x0} x2={x0} y1={top} y2={bottom} stroke="#bcbab4" strokeWidth="1.4" />
        <line x1={x0} x2={x1} y1={bottom} y2={bottom} stroke="#bcbab4" strokeWidth="1.4" />
        {threshold != null && threshold >= min && threshold <= max && (
          <g className="anim-fade">
            <line x1={x0} x2={x1} y1={y(threshold)} y2={y(threshold)} stroke="#a29f98" strokeDasharray="6 6" strokeWidth="1.4" />
            <text x="20" y={y(threshold) - 9} fill="#99958e" fontSize="16">umbral</text>
          </g>
        )}
        <polygon className="anim-fade" points={area} fill={color} fillOpacity="0.08" />
        <polyline className="anim-linea" pathLength={1} points={pts(data)} stroke={color} strokeWidth="2.6" strokeLinejoin="round" strokeLinecap="round" fill="none" />
        {compare && (
          <polyline className="anim-fade" points={pts(compare)} stroke="#b2b0a9" strokeWidth="2.5" strokeDasharray="6 5" strokeLinejoin="round" fill="none" />
        )}
        {isMark && (
          <>
            <circle className="anim-punto" cx={x(anomalyIndex, data.length)} cy={y(data[anomalyIndex])} r="9" stroke="#ed4444" strokeWidth="3" fill="none" />
            <text className="anim-fade" x={x(anomalyIndex, data.length) - 16} y={y(data[anomalyIndex]) - 18} fill="#bd3333" textAnchor="end" fontSize="16">anomalía</text>
          </>
        )}
        <text x="12" y="282" fill="#99958e" fontSize="16">10:00</text>
        <text x="510" y="282" textAnchor="middle" fill="#99958e" fontSize="16">10:30</text>
        <text x="1004" y="282" textAnchor="end" fill="#99958e" fontSize="16">11:00</text>
      </svg>
    </GraficaHover>
  );
}

export function Status({ children, tone = "normal" }) {
  return <span className={`mon-status mon-${tone}`}>{children}</span>;
}
export function Panel({ title, children, extra, className = "" }) {
  return (
    <section className={`mon-panel ${className}`}>
      <div className="mon-panel-title">
        <h2>{title}</h2>
        {extra}
      </div>
      {children}
    </section>
  );
}
export function Tiles({ items }) {
  return (
    <div className="mon-stats anim-stagger">
      {items.map((item, i) => (
        <div className="mon-stat anim-metrica" key={item.label} style={{ "--i": i }}>
          <span>{item.label}</span>
          <strong style={{ color: item.color || undefined }}>
            <ContadorAnimado valor={item.value} />
          </strong>
        </div>
      ))}
    </div>
  );
}

export default function Monitoreo({ onNavigate }) {
  const [view, setView] = useState("resumen");
  const [tab, setTab] = useState("Turbina 1");
  const [thresholds, setThresholds] = useState(INITIAL);
  const [notice, setNotice] = useState("");
  const threshold = (id) => thresholds.find((v) => v.id === id);
  const openSensor = () => { setNotice(""); setView("sensor"); };
  const openThresholds = () => { setNotice(""); setView("umbrales"); };
  const returnToMonitor = () => { setNotice(""); setView("resumen"); };
  const currentTurbine = tab === "Turbina 2" ? 2 : 1;
  const temp = currentTurbine === 1 ? temp1 : temp2;
  const display = currentTurbine === 1 ? 78 : 61;
  const pressure = currentTurbine === 1 ? "24.1" : "24.0";
  const metrics = [
    { label: "Nivel (m)", value: "412.3", tone: "normal", data: reservoir },
    { label: "Caudal (m³/s)", value: "85", tone: "normal", data: [82, 80, 83, 85, 83, 84, 85, 83] },
    { label: "Presión (bar)", value: pressure, tone: tab === "Embalse" || currentTurbine === 2 ? "normal" : "variable", data: [24, 24, 25, 23.5, 25.5, 24, 24.5, 24] },
    { label: "RPM", value: "600", tone: "normal", data: [600, 600, 600, 600, 600, 600] },
    { label: "Temperatura (°C)", value: String(display), tone: currentTurbine === 1 ? "alta" : "normal", data: temp, clickable: true },
    { label: "Potencia (MW)", value: currentTurbine === 1 ? "74" : "73", tone: "normal", data: currentTurbine === 1 ? generator1 : generator2 },
  ];
  const tarjeta = (m, i) => {
    const content = (
      <>
        <span className="mon-metric-label">{m.label}</span>
        <div className="mon-metric-body">
          <strong><ContadorAnimado valor={m.value} /></strong>
          <MiniLine data={m.data} color={TONE_COLOR[m.tone]} />
        </div>
        <Status tone={m.tone}>{m.tone === "alta" ? "Alta" : m.tone === "variable" ? "Variable" : "Normal"}</Status>
      </>
    );
    return m.clickable ? (
      <button className="mon-metric mon-metric-button anim-metrica anim-nolift" key={m.label} type="button" title="Ver detalle del sensor" style={{ "--i": i }} onClick={openSensor}>
        {content}
      </button>
    ) : (
      <div className="mon-metric anim-metrica" key={m.label} style={{ "--i": i }}>{content}</div>
    );
  };

  return (
    <section className="mon-root anim-scope">
      <style>{ESTILOS}</style>
      <div className="anim-vista" key={view}>
        {view === "sensores" ? (
          <EstadoSensores onBack={returnToMonitor} onSensor={openSensor} />
        ) : view === "sensor" ? (
          <SensorTemperatura onBack={returnToMonitor} onThresholds={openThresholds} threshold={threshold("temperatura")} onNavigate={onNavigate} />
        ) : view === "umbrales" ? (
          <ConfigurarUmbrales
            onBack={returnToMonitor}
            current={thresholds}
            defaults={INITIAL}
            onSave={(values) => {
              setThresholds(values);
              setNotice("Cambios guardados en esta demostración.");
              setView("sensor");
            }}
          />
        ) : (
          <>
            <header className="mon-head">
              <h1>Monitoreo hidroeléctrico{tab !== "Turbina 1" ? ` › ${tab}` : ""}</h1>
              <span className="mon-note">Telemetría en tiempo real · Datos simulados</span>
            </header>
            <div className="mon-tabs">
              <div className="mon-tab-list">
                {TABS.map((name) => (
                  <button className={`mon-tab ${tab === name ? "active" : ""}`} type="button" key={name} aria-pressed={tab === name} onClick={() => setTab(name)}>
                    {name}
                  </button>
                ))}
              </div>
              <span className="mon-live"><i className="gh-live" />En vivo (simulado)</span>
            </div>
            <div className="mon-toolbar">
              <button type="button" className="mon-secondary" onClick={() => setView("sensores")}>Estado de sensores ›</button>
              <button type="button" className="mon-secondary" onClick={openThresholds}>Configurar umbrales ›</button>
            </div>
            <div key={tab}>
              {tab === "Generadores" ? (
                <>
                  <div className="mon-generator-grid">
                    {[1, 2].map((n) => (
                      <Panel title={`Generador ${n}`} key={n} extra={<Status>Normal</Status>}>
                        <div className="mon-generator-metrics">
                          <div><span>Potencia</span><strong><ContadorAnimado valor={String(n === 1 ? 74 : 73)} /> MW</strong></div>
                          <div><span>Temperatura</span><strong><ContadorAnimado valor={String(n === 1 ? 61 : 63)} /> °C</strong></div>
                        </div>
                        <MiniLine data={n === 1 ? generator1 : generator2} />
                      </Panel>
                    ))}
                  </div>
                  <Panel title="Potencia generada (MW)" extra={<span style={{ color: "#85827b", fontSize: 14 }}>🔵 Generador 1　 ┄ Generador 2</span>}>
                    <Graph data={generator1} compare={generator2} min={50} max={90} unit="MW" nombre="Generador 1" nombreCompare="Generador 2" label="Potencia simulada comparativa de los generadores" />
                  </Panel>
                </>
              ) : tab === "Embalse" ? (
                <>
                  <div className="mon-cards anim-stagger">
                    {metrics.slice(0, 3).map((m, i) => tarjeta({ ...m, tone: "normal", clickable: false }, i))}
                  </div>
                  <Panel title="Nivel del embalse (m)" extra={<Status>Dentro de rango</Status>}>
                    <Graph data={reservoir} min={408} max={419} unit="m" nombre="Nivel" threshold={threshold("nivel")?.max} label="Nivel simulado del embalse" />
                    <p className="mon-muted" style={{ textAlign: "right" }}>Nivel máximo operativo: 416 m</p>
                  </Panel>
                </>
              ) : (
                <>
                  <div className="mon-cards anim-stagger">{metrics.map(tarjeta)}</div>
                  <Panel title={`Tendencia: Temperatura Turbina ${currentTurbine} (°C)`}>
                    <Graph
                      data={temp} min={50} max={90} unit="°C" nombre="Temperatura"
                      threshold={threshold("temperatura")?.enabled ? threshold("temperatura").max : null}
                      anomalyIndex={currentTurbine === 1 ? 12 : undefined}
                      label={`Temperatura simulada Turbina ${currentTurbine}`}
                    />
                  </Panel>
                </>
              )}
            </div>
          </>
        )}
        {notice && view === "sensor" && <p className="mon-message" role="status">{notice}</p>}
      </div>
    </section>
  );
}

const ESTILOS = `
.mon-root,.mon-root *{box-sizing:border-box}
.mon-root{width:100%;color:#393936;font-family:Arial,Helvetica,sans-serif;font-size:17px}
.mon-root button,.mon-root input{font:inherit}
.mon-root button:focus-visible,.mon-root input:focus-visible{outline:3px solid #3989e1;outline-offset:2px}
.mon-head{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:27px;flex-wrap:wrap}
.mon-head h1{font-size:27px;font-weight:400;margin:0}
.mon-note{color:#94938d;font-size:16px}
.mon-tabs{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:18px}
.mon-tab-list{display:flex;gap:12px;flex-wrap:wrap}
.mon-tab{border:1px solid #d2d0c8;background:#fff;min-width:142px;border-radius:9px;padding:11px 16px;cursor:pointer;color:#3d3d3a;font-size:17px}
.mon-tab:hover{background:#eaf3fc}
.mon-tab.active{background:#e6f3ff;color:#1c65ac;border-color:#e6f3ff}
.mon-live{color:#36761a;font-size:17px;display:inline-flex;align-items:center}
.mon-toolbar{display:flex;gap:12px;margin-bottom:22px;flex-wrap:wrap}
.mon-secondary{border:1px solid #c9c7be;background:#fff;border-radius:9px;padding:10px 17px;color:#1c65ac;cursor:pointer}
.mon-secondary:hover{background:#eaf3fc;border-color:#9fc3e8}
.mon-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:20px;margin-bottom:30px}
.mon-stat{padding:19px 21px;background:#f6f6f5;border-radius:11px;min-height:110px}
.mon-stat>span{display:block;color:#74736e;font-size:17px;margin-bottom:12px}
.mon-stat>strong{display:block;font-weight:400;font-size:34px;line-height:1.1}
.mon-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px 28px;margin-bottom:24px}
.mon-metric{border:1px solid #d4d1c8;border-radius:11px;background:#fff;padding:22px 25px;min-height:166px;display:flex;flex-direction:column;align-items:stretch;text-align:left}
.mon-metric-button{cursor:pointer;color:inherit}
.mon-metric-button:hover{background:#f4f9ff;border-color:#7ba8d7}
.mon-metric-label{color:#706e69;font-size:18px}
.mon-metric-body{display:flex;justify-content:space-between;align-items:center;gap:14px;margin-top:22px}
.mon-metric-body strong{font-weight:400;font-size:35px}
.mon-metric-body svg{width:46%;max-width:190px}
.mon-status{display:inline-block;align-self:flex-start;border-radius:8px;padding:7px 15px;min-width:84px;text-align:center;font-size:16px;margin-top:9px}
.mon-normal{color:#467924;background:#eaf4df}
.mon-alta{color:#b82e2e;background:#fdeaea}
.mon-variable{color:#93550c;background:#fff0da}
.mon-panel{background:#fff;border:1px solid #d4d1c8;border-radius:11px;padding:24px 25px;margin-bottom:24px;min-width:0}
.mon-panel-title{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:12px;flex-wrap:wrap}
.mon-panel-title h2{font-size:19px;font-weight:400;margin:0}
.mon-panel-flush{padding:0;overflow:hidden}
.mon-panel-flush .mon-panel-title{padding:20px 24px 14px;margin:0}
.mon-panel-flush .mon-sensors-table th,.mon-panel-flush .mon-sensors-table td{padding:16px 24px}
.mon-graph{display:block;width:100%;height:auto}
.mon-generator-grid{display:grid;grid-template-columns:1fr 1fr;gap:15px;margin-bottom:24px}
.mon-generator-metrics{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;margin:24px 0}
.mon-generator-metrics span{display:block;color:#918e88;font-size:16px}
.mon-generator-metrics strong{font-weight:400;font-size:33px}
.mon-sensors-table{width:100%;border-collapse:collapse;min-width:690px}
.mon-sensors-table th,.mon-sensors-table td{padding:15px 25px;border-bottom:1px solid #d5d3cb;text-align:left;font-weight:400}
.mon-sensors-table th{background:#f5f5f3;color:#6d6c66;font-size:16px}
.mon-sensors-table tr.clickable{cursor:pointer}
.mon-sensors-table tr.clickable:hover,.mon-sensors-table tr.clickable:focus-visible{background:#edf5ff;outline:none}
.mon-table-scroll{overflow-x:auto}
.mon-bars{height:30px;display:flex;align-items:flex-end;gap:4px}
.mon-bars i{display:block;width:9px;background:#3789dc;border-radius:2px 2px 0 0}
.mon-bars i.dim{background:#c7c6c0}
.mon-messages{display:grid;grid-template-columns:125px 1fr auto;gap:16px;padding:12px 0;font-size:17px;border-bottom:1px solid #ecebe6}
.mon-messages:last-child{border-bottom:0}
.mon-muted{color:#94938d}
.mon-action-row{display:flex;gap:20px;margin-top:32px;flex-wrap:wrap}
.mon-action-row button{background:#fff;border:1px solid #aaa89f;border-radius:9px;padding:14px 22px;min-width:220px;cursor:pointer;color:#383835}
.mon-action-row button:hover{background:#eaf3fc}
.mon-action-row button.primary{background:#1e62a6;color:#fff;border-color:#1e62a6}
.mon-action-row button.primary:hover{background:#16518c}
.mon-status-pill{border:0;background:transparent;cursor:pointer}
.mon-crumb{background:none;border:0;padding:0;cursor:pointer;color:inherit;font:inherit}
.mon-crumb:hover{color:#1865ac;text-decoration:underline}
.mon-form-table{width:100%;border-collapse:collapse;min-width:940px}
.mon-form-table th,.mon-form-table td{padding:15px 18px;text-align:left;border-bottom:1px solid #d5d3cb;font-weight:400}
.mon-form-table th{background:#f5f5f3;color:#6d6c66}
.mon-form-table input[type=number]{width:150px;border:1px solid #b8b6ac;border-radius:9px;padding:12px 16px;color:#383835;background:#fff}
.mon-switch{border:none;background:#b7b6b0;border-radius:50px;width:58px;height:31px;cursor:pointer;padding:4px;text-align:left;display:inline-flex;align-items:center;transition:background-color .2s ease}
.mon-switch.on{background:#1e62a6;justify-content:flex-end}
.mon-switch i{height:23px;width:23px;border-radius:50%;background:#fff;display:block}
.mon-alert{color:#b82e2e}
.mon-message{padding:12px 15px;border-radius:8px;background:#eaf4df;color:#447524;margin-top:16px;font-size:15px}
.mon-message.error{background:#fdeaea;color:#a12b2b}
.mon-times{display:flex;gap:9px;flex-wrap:wrap}
.mon-times button{padding:9px 21px;border:1px solid #d2d0c8;background:#fff;border-radius:8px;cursor:pointer}
.mon-times button:hover{background:#eaf3fc}
.mon-times button.selected{background:#e6f3ff;border-color:#e6f3ff;color:#1c65ac}
@media(max-width:1100px){.mon-stats{grid-template-columns:repeat(2,minmax(0,1fr))}.mon-cards{grid-template-columns:repeat(2,minmax(0,1fr))}.mon-generator-grid{grid-template-columns:1fr}.mon-tab{min-width:110px}}
@media(max-width:700px){.mon-cards{grid-template-columns:1fr}.mon-head{align-items:flex-start;flex-direction:column}.mon-stat strong{font-size:25px}.mon-tabs{align-items:flex-start}.mon-panel{padding:16px}.mon-messages{grid-template-columns:80px 1fr auto;font-size:13px}.mon-action-row button{min-width:0;width:100%}}
`;