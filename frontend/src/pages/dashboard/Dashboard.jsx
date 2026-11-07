import { useState } from "react";
import NivelRiesgo from "./NivelRiesgo.jsx";
import AlertasAbiertas from "./AlertasAbiertas.jsx";
import EmbalseConduccion from "./EmbalseConduccion.jsx";
import Generador from "./Generador.jsx";
import Turbina from "./Turbina.jsx";
import Monitoreo from "../monitoreo/Monitoreo.jsx";

const powerSamples = [
  47, 52, 49, 58, 55, 61, 58, 64, 61, 67, 64, 61, 58, 55, 58,
];
const alerts = [
  { title: "Temperatura Turbina 1 alta", level: "Alta" },
  { title: "5 accesos fallidos", level: "Media" },
  { title: "Pérdida de señal sensor 4", level: "Media" },
  { title: "Variación de presión", level: "Baja" },
];
const components = [
  { name: "Embalse", status: "Normal" },
  { name: "Conducción", status: "Normal" },
  { name: "Turbina 1", status: "Alerta" },
  { name: "Turbina 2", status: "Normal" },
  { name: "Generador 1", status: "Normal" },
  { name: "Generador 2", status: "Normal" },
];
const menuItems = [
  "Dashboard",
  "Monitoreo",
  "Ciberseguridad",
  "Inteligencia Artificial",
  "Centro de alertas",
  "Reportes",
];

function PowerChart() {
  const left = 12,
    right = 740,
    top = 14,
    bottom = 278;
  const values = powerSamples
    .map((value, index) => {
      const x = left + (index / (powerSamples.length - 1)) * (right - left);
      const y = bottom - (value / 100) * (bottom - top);
      return `${x},${y}`;
    })
    .join(" ");
  return (
    <div className="ch-chart">
      <svg
        viewBox="0 0 760 316"
        role="img"
        aria-label="Gráfica de demostración de potencia generada entre las 10 y las 11, en megavatios"
      >
        <line
          x1="12"
          y1="14"
          x2="12"
          y2="278"
          stroke="#c4c3bd"
          strokeWidth="1.5"
        />
        <line
          x1="12"
          y1="278"
          x2="740"
          y2="278"
          stroke="#c4c3bd"
          strokeWidth="1.5"
        />
        <polyline
          points={values}
          fill="none"
          stroke="#60605b"
          strokeWidth="2.8"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
        <text x="12" y="315" fill="#92918a" fontSize="17">
          10:00
        </text>
        <text x="375" y="315" textAnchor="middle" fill="#92918a" fontSize="17">
          10:30
        </text>
        <text x="740" y="315" textAnchor="end" fill="#92918a" fontSize="17">
          11:00
        </text>
      </svg>
    </div>
  );
}

export default function Dashboard({ onLogout }) {
  const [activeSection, setActiveSection] = useState("Dashboard");
  const [detalle, setDetalle] = useState("principal");
  const [alertasAbiertas, setAlertasAbiertas] = useState(false);
  const irDashboard = () => setDetalle("principal");
  const irMenu = (seccion) => {
    setAlertasAbiertas(false);
    setDetalle("principal");
    setActiveSection(seccion);
  };
  return (
    <div className="ch-app">
      <style>{`
        .ch-app, .ch-app * { box-sizing: border-box; }
        .ch-app { display: flex; min-height: 100vh; width: 100%; background: #fff; color: #383835; font-family: Arial, Helvetica, sans-serif; }
        .ch-sidebar { width: 262px; flex: 0 0 262px; padding: 32px 16px 24px; background: #f7f7f5; border-right: 1px solid #deddd6; display: flex; flex-direction: column; }
        .ch-brand { font-size: 22px; margin: 0 10px 41px; font-weight: 400; white-space: nowrap; }
        .ch-nav { display: flex; flex-direction: column; gap: 4px; }
        .ch-nav-button { display: block; text-align: left; width: 100%; border: 0; background: transparent; color: #666661; border-radius: 9px; font-size: 18px; padding: 14px 21px; cursor: pointer; font-family: inherit; }
        .ch-nav-button:hover { background: #eeefec; }
        .ch-nav-button.is-active { background: #e5f2ff; color: #226ab8; }
        .ch-profile { margin-top: auto; padding: 10px; display: flex; flex-direction: column; gap: 7px; font-size: 17px; }
        .ch-profile small { font-size: 16px; color: #94938d; }
        .ch-profile button { background: none; border: none; padding: 7px 0 0; color: #64645e; font-size: 14px; text-align: left; cursor: pointer; }
        .ch-main { flex: 1; min-width: 0; padding: 36px 30px 30px; }
        .ch-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 37px; }
        .ch-header h1 { font-size: 27px; font-weight: 400; margin: 0; }
        .ch-header p { color: #94938d; font-size: 17px; margin: 0; text-align: right; }
        .ch-metrics { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 21px; margin-bottom: 30px; }
        .ch-metric { background: #f6f6f5; padding: 18px 21px 19px; min-height: 110px; border-radius: 11px; }
        .ch-metric-label { font-size: 18px; color: #70706b; margin-bottom: 12px; }
        .ch-metric-value { font-size: 35px; line-height: 1; font-weight: 400; }
        .ch-risk { color: #955400; }
        .ch-middle { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(330px, 1fr); gap: 20px; margin-bottom: 30px; }
        .ch-panel { border: 1px solid #d8d6ce; background: white; border-radius: 12px; padding: 23px 25px 27px; }
        .ch-panel h2 { font-size: 19px; font-weight: 400; margin: 0 0 12px; }
        .ch-chart { width: 100%; }
        .ch-chart svg { width: 100%; display: block; height: auto; }
        .ch-alert-list { margin-top: 5px; }
        .ch-alert { display: flex; align-items: center; justify-content: space-between; gap: 10px; border-bottom: 1px solid #d8d6ce; padding: 16px 0; min-height: 74px; font-size: 17px; }
        .ch-alert:first-child { padding-top: 0; }
        .ch-badge { padding: 8px 14px; min-width: 79px; text-align: center; font-size: 16px; border-radius: 9px; }
        .ch-badge.alta, .ch-badge.alerta { background: #fdeaea; color: #bd3131; }
        .ch-badge.media { background: #fff0d9; color: #9a590c; }
        .ch-badge.baja { background: #f1f0eb; color: #6e6c66; }
        .ch-badge.normal { background: #e9f5df; color: #497a24; }
        .ch-components { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 16px; margin-top: 16px; }
        .ch-component { background: #f6f6f5; min-height: 126px; border-radius: 11px; padding: 20px 18px; display: flex; flex-direction: column; align-items: flex-start; gap: 23px; font-size: 18px; }
        .ch-component .ch-badge { min-width: 94px; }
        .ch-footer-note { margin: 39px 0 3px; color: #6c6b66; font-size: 17px; }
         .ch-demo-note { padding: 24px; background: #f7f7f5; border: 1px solid #deddd6; border-radius: 10px; color: #676660; }
        .ch-clickable { cursor: pointer; color: inherit; font: inherit; text-align: left; border: 0; width: 100%; transition: box-shadow .15s; }
        .ch-clickable:hover { box-shadow: 0 0 0 2px #a5ccee inset; }
        .ch-clickable:focus-visible, .ch-breadcrumb:focus-visible, .ch-modal button:focus-visible { outline: 3px solid #2c80d5; outline-offset: 2px; }
        .ch-detail-header { display: flex; justify-content: space-between; gap: 16px; align-items: center; margin: 0 0 37px; }
        .ch-detail-header h1 { font-size: 27px; font-weight: 400; margin: 0; }
        .ch-breadcrumb { background: none; border: none; cursor: pointer; font: inherit; color: inherit; padding: 0; }
        .ch-breadcrumb:hover { color: #1b66ad; }
        .ch-detail-metrics { display: grid; gap: 20px; margin-bottom: 30px; }
        .ch-detail-metrics.three { grid-template-columns: repeat(3, minmax(0,1fr)); }
        .ch-detail-metrics.four { grid-template-columns: repeat(4, minmax(0,1fr)); }
        .ch-detail-charts { display: grid; gap: 22px; margin-bottom: 30px; }
        .ch-detail-charts.half { grid-template-columns: 1fr 1fr; }
        .ch-detail-charts.generator { grid-template-columns: 1.55fr 1fr; }
        .ch-detail-svg { display: block; width: 100%; height: auto; }
        .ch-risk-summary { margin-bottom: 25px; }
        .ch-risk-scale { display: grid; grid-template-columns: repeat(3, 1fr); gap: 5px; text-align: center; font-size: 16px; }
        .ch-risk-scale span { padding: 5px; border-radius: 6px; }
        .ch-risk-scale span:nth-child(1) { color: #3b7919; background: #eaf4de; }
        .ch-risk-scale span:nth-child(2) { color: #965b15; background: #fff0d9; }
        .ch-risk-scale span:nth-child(3) { color: #b72d2d; background: #fde9ea; }
        .ch-risk-marker { text-align: center; color: #333; font-size: 23px; height: 29px; }
        .ch-risk-summary p { text-align: center; font-size: 22px; margin: 7px 0 12px; }
        .ch-risk-columns { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 25px; }
        .ch-risk-panel { min-height: 320px; }
        .ch-risk-word { font-size: 33px; margin: 13px 0 26px; }
        .ch-risk-word.medium { color: #965400; } .ch-risk-word.low { color: #39761e; }
        .ch-risk-indicator { margin: 18px 0; color: #777671; font-size: 17px; }
        .ch-risk-track { height: 11px; background: #d4d3cc; border-radius: 10px; overflow: hidden; margin-top: 6px; }
        .ch-risk-track div { height: 100%; border-radius: 10px; }
        .ch-actions p { font-size: 18px; color: #686762; margin: 19px 0; }
        .ch-action-buttons { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 25px; }
        .ch-action-buttons button { font: inherit; font-size: 18px; background: white; padding: 13px 25px; border: 1px solid #97968f; border-radius: 9px; cursor: pointer; }
        .ch-water-flow { min-height: 275px; }
        .ch-water-steps { display: flex; align-items: center; gap: 6px; margin-top: 22px; }
        .ch-water-step-wrap { display: flex; align-items: center; flex: 1; min-width: 0; gap: 5px; }
        .ch-water-step { flex: 1; min-height: 116px; border: 1px solid #d6d4cb; border-radius: 10px; background: #f7f7f5; display: flex; flex-direction: column; justify-content: center; gap: 16px; text-align: center; font-size: 18px; padding: 10px; }
        .ch-water-step small { font-size: 16px; } .ch-water-step small.normal { color: #39761e; } .ch-water-step small.alerta { color: #c73737; }
        .ch-water-arrow { color: #878781; font-size: 25px; }
        .ch-generator-bars { display: flex; justify-content: space-evenly; align-items: flex-end; height: 280px; border-bottom: 1px solid #bdbbb3; margin: 10px 16px 0; }
        .ch-generator-bar { height: 100%; width: 29%; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; }
        .ch-generator-bar span { display: block; width: 100%; background: #3789dc; }
        .ch-generator-bar small { padding: 9px 0; color: #767570; font-size: 14px; }
        .ch-table-wrap { overflow-x: auto; border: 1px solid #d8d6ce; border-radius: 10px; }
        .ch-detail-table { border-collapse: collapse; width: 100%; font-size: 16px; }
        .ch-detail-table th { text-align: left; color: #6c6b66; font-weight: normal; background: #f6f6f5; }
        .ch-detail-table th, .ch-detail-table td { padding: 15px 24px; border-bottom: 1px solid #d8d6ce; }
        .ch-modal-overlay { position: fixed; z-index: 100; inset: 0; background: rgba(0,0,0,.38); display: flex; align-items: center; justify-content: center; padding: 18px; }
        .ch-modal { display: flex; flex-direction: column; background: white; width: min(840px, 100%); max-height: 92vh; min-height: min(690px,92vh); border-radius: 15px; overflow: hidden; box-shadow: 0 20px 70px #0003; }
        .ch-modal-header { padding: 23px 30px 15px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #d8d6ce; }
        .ch-modal-header h2 { margin: 0; font-size: 24px; font-weight: 400; }
        .ch-modal-close { background: none; border: 0; font-size: 30px; color: #676660; cursor: pointer; }
        .ch-modal-list { padding: 12px 30px; flex: 1; overflow-y: auto; }
        .ch-modal-alert { min-height: 86px; display: grid; grid-template-columns: 1fr 80px 75px; align-items: center; gap: 15px; border-bottom: 1px solid #d8d6ce; font-size: 18px; }
        .ch-modal-alert small { display: block; color: #92918a; margin-top: 9px; font-size: 16px; }
        .ch-link { font: inherit; color: #1e68b1; background: none; border: none; cursor: pointer; }
        .ch-modal-footer { padding: 22px 30px 26px; }
        .ch-modal-footer button { width: 100%; padding: 16px; border: none; border-radius: 9px; background: #1f62a6; color: white; cursor: pointer; font: inherit; font-size: 18px; }
        @media(max-width:1000px) { .ch-risk-columns, .ch-detail-charts.half, .ch-detail-charts.generator { grid-template-columns: 1fr; } .ch-detail-metrics.four { grid-template-columns: repeat(2,1fr); } .ch-water-steps { flex-wrap: wrap; } .ch-water-step-wrap { min-width: 42%; } }
        @media(max-width:620px) { .ch-detail-metrics.three, .ch-detail-metrics.four { grid-template-columns: 1fr; } .ch-modal-alert { grid-template-columns: 1fr auto auto; font-size: 14px; } .ch-modal-list { padding: 10px 15px; } .ch-modal-header { padding: 16px; } .ch-water-step-wrap { min-width: 100%; } .ch-action-buttons button { width: 100%; } }
        @media (max-width: 1250px) { .ch-sidebar { width: 225px; flex-basis: 225px; } .ch-brand { font-size: 19px; } .ch-main { padding: 28px 23px; } .ch-metrics { gap: 12px; } .ch-components { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
        @media (max-width: 900px) { .ch-middle { grid-template-columns: 1fr; } .ch-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); } .ch-sidebar { width: 190px; flex-basis: 190px; padding-left: 9px; padding-right: 9px; } .ch-nav-button { font-size: 15px; padding-left: 13px; } }
        @media (max-width: 620px) { .ch-app { flex-direction: column; } .ch-sidebar { width: 100%; flex-basis: auto; padding: 17px; } .ch-brand { margin: 0 0 12px; } .ch-nav { display: flex; flex-direction: row; overflow-x: auto; } .ch-nav-button { width: auto; white-space: nowrap; } .ch-profile { display: none; } .ch-main { padding: 20px 14px; } .ch-header { align-items: flex-start; flex-direction: column; margin-bottom: 20px; } .ch-header p { text-align: left; } .ch-components { grid-template-columns: repeat(2, minmax(0, 1fr)); } .ch-panel { padding: 17px; } .ch-metric-value { font-size: 29px; } }
      `}</style>
      <aside className="ch-sidebar">
        <div className="ch-brand">Cyber-HydroVolt</div>
        <nav className="ch-nav" aria-label="Menú principal">
          {menuItems.map((item) => (
            <button
              key={item}
              type="button"
              className={`ch-nav-button ${activeSection === item ? "is-active" : ""}`}
              onClick={() => irMenu(item)}
            >
              {item}
            </button>
          ))}
        </nav>
        <div className="ch-profile">
          <span>Operador</span>
          <small>Sesión de demostración</small>
          {onLogout && (
            <button type="button" onClick={onLogout}>
              Cerrar sesión
            </button>
          )}
        </div>
      </aside>
      <main className="ch-main">
        {activeSection === "Dashboard" && detalle === "riesgo" ? (
          <NivelRiesgo onBack={irDashboard} onNavigate={irMenu} />
        ) : activeSection === "Dashboard" && detalle === "embalse" ? (
          <EmbalseConduccion onBack={irDashboard} />
        ) : activeSection === "Dashboard" &&
          (detalle === "turbina1" || detalle === "turbina2") ? (
          <Turbina
            numero={detalle === "turbina1" ? 1 : 2}
            onBack={irDashboard}
            onNavigate={irMenu}
            onShowAlerts={() => setAlertasAbiertas(true)}
          />
        ) : activeSection === "Dashboard" &&
          (detalle === "generador1" || detalle === "generador2") ? (
          <Generador
            numero={detalle === "generador1" ? 1 : 2}
            onBack={irDashboard}
          />
        ) : activeSection === "Dashboard" ? (
          <>
            <header className="ch-header">
              <h1>Dashboard</h1>
              <p>Central Hidroeléctrica Cyber-HydroVolt</p>
            </header>
            <section className="ch-metrics" aria-label="Indicadores generales">
              <div className="ch-metric">
                <div className="ch-metric-label">Potencia total</div>
                <div className="ch-metric-value">148 MW</div>
              </div>
              <div className="ch-metric">
                <div className="ch-metric-label">Turbinas activas</div>
                <div className="ch-metric-value">2/2</div>
              </div>
              <button
                type="button"
                className="ch-metric ch-clickable"
                onClick={() => setAlertasAbiertas(true)}
              >
                <div className="ch-metric-label">Alertas abiertas</div>
                <div className="ch-metric-value">5</div>
              </button>
              <button
                type="button"
                className="ch-metric ch-clickable"
                onClick={() => setDetalle("riesgo")}
              >
                <div className="ch-metric-label">Nivel de riesgo</div>
                <div className="ch-metric-value ch-risk">Medio</div>
              </button>
            </section>
            <section className="ch-middle" aria-label="Análisis y alertas">
              <article className="ch-panel">
                <h2>Potencia generada (MW)</h2>
                <PowerChart />
              </article>
              <article className="ch-panel">
                <h2>Alertas recientes</h2>
                <div className="ch-alert-list">
                  {alerts.map((alert) => (
                    <div className="ch-alert" key={alert.title}>
                      <span>{alert.title}</span>
                      <span className={`ch-badge ${alert.level.toLowerCase()}`}>
                        {alert.level}
                      </span>
                    </div>
                  ))}
                </div>
              </article>
            </section>
            <section className="ch-panel" aria-label="Estado de componentes">
              <h2>Estado de componentes</h2>
              <div className="ch-components">
                {components.map((component) => {
                  const destination = ["Embalse", "Conducción"].includes(
                    component.name,
                  )
                    ? "embalse"
                    : component.name === "Generador 1"
                      ? "generador1"
                      : component.name === "Generador 2"
                        ? "generador2"
                        : component.name === "Turbina 1"
                          ? "turbina1"
                          : component.name === "Turbina 2"
                            ? "turbina2"
                            : null;
                  const content = (
                    <>
                      <span>{component.name}</span>
                      <span
                        className={`ch-badge ${component.status.toLowerCase()}`}
                      >
                        {component.status}
                      </span>
                    </>
                  );
                  return destination ? (
                    <button
                      type="button"
                      className="ch-component ch-clickable"
                      key={component.name}
                      onClick={() => setDetalle(destination)}
                    >
                      {content}
                    </button>
                  ) : (
                    <div className="ch-component" key={component.name}>
                      {content}
                    </div>
                  );
                })}
              </div>
              <p className="ch-footer-note">
                Sensores en línea: 6/6 · Última actualización hace 2 s
              </p>
            </section>
          </>
        ) : activeSection === "Monitoreo" ? (
          <Monitoreo onNavigate={irMenu} />
        ) : (
          <>
            <header className="ch-header">
              <h1>{activeSection}</h1>
              <p>Central Hidroeléctrica Cyber-HydroVolt</p>
            </header>
            <div className="ch-demo-note">
              Esta sección se desarrollará en una próxima pantalla del
              prototipo.
            </div>
          </>
        )}
      </main>
      {alertasAbiertas && (
        <AlertasAbiertas
          onClose={() => setAlertasAbiertas(false)}
          onNavigate={irMenu}
        />
      )}
    </div>
  );
}
