import React from "react";
import {
  ShieldAlert,
  ShieldCheck,
  Thermometer,
  Activity,
  Radio,
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  TrendingUp,
} from "lucide-react";
import "./css/NivelRiesgo.css";
const operativo = [
  ["Temperatura Turbina 1", 80, "#e85461"],
  ["Variación de presión", 50, "#f3a83b"],
  ["RPM", 20, "#3689e8"],
];
const ciber = [
  ["Accesos fallidos", 40, "#f3a83b"],
  ["Pérdida de comunicación", 30, "#f3a83b"],
  ["Mensajes alterados", 15, "#3689e8"],
];
function Factores({ title, items, icon: Icon, level, desc }) {
  return (
    <article className="cp-panel cp-factors">
      <div className="cp-panel-head">
        <div className="cp-factor-title">
          <span className="cp-factor-icon">
            <Icon size={20} />
          </span>
          <div>
            <h2>{title}</h2>
            <p className="cp-muted">{desc}</p>
          </div>
        </div>
        <span className={"cp-pill " + (level === "Medio" ? "amber" : "")}>
          {level}
        </span>
      </div>
      {items.map(([name, pct, color]) => (
        <div className="cp-risk-item" key={name}>
          <div className="cp-risk-label">
            <span>{name}</span>
            <strong>{pct}%</strong>
          </div>
          <div className="cp-risk-track">
            <span style={{ width: pct + "%", background: color }} />
          </div>
        </div>
      ))}
    </article>
  );
}
export default function NivelRiesgo({ onBack, onNavigate }) {
  return (
    <section className="ch-premium ch-riesgo">
      <header className="cp-heading">
        <div>
          <button className="cp-back" onClick={onBack}>
            ‹ Dashboard
          </button>
          <h1>Análisis del nivel de riesgo</h1>
          <p className="cp-subtitle">
            Evaluación conjunta de operación y ciberseguridad
          </p>
        </div>
        <span className="cp-status warn">
          <i /> Riesgo moderado
        </span>
      </header>
      <div className="cp-risk-hero">
        <div className="cp-risk-copy">
          <span className="cp-eyebrow">
            EVALUACIÓN ACTUAL · DATOS SIMULADOS
          </span>
          <h2>La central requiere seguimiento preventivo</h2>
          <p>
            Se han identificado desviaciones operativas que necesitan revisión,
            aunque el riesgo general se mantiene en nivel medio.
          </p>
          <div className="cp-hero-meta">
            <span>
              <AlertTriangle size={15} /> Temperatura elevada
            </span>
            <span>
              <ShieldCheck size={15} /> Ciberseguridad en nivel bajo
            </span>
          </div>
        </div>
        <div className="cp-gauge">
          <svg viewBox="0 0 210 120" role="img" aria-label="Riesgo 52 de 100">
            <path
              d="M25 100 A80 80 0 0 1 185 100"
              fill="none"
              stroke="#dce7f6"
              strokeWidth="18"
              strokeLinecap="round"
            />
            <path
              d="M25 100 A80 80 0 0 1 185 100"
              fill="none"
              stroke="#f3ad42"
              strokeDasharray="130 252"
              strokeWidth="18"
              strokeLinecap="round"
            />
          </svg>
          <div className="cp-gauge-inner">
            <strong>
              52<small>/100</small>
            </strong>
            <span>RIESGO MEDIO</span>
          </div>
        </div>
      </div>
      <div className="cp-risk-level">
        <div>
          <span className="cp-risk-dot green" /> Bajo <small>0–33</small>
        </div>
        <div className="active">
          <span className="cp-risk-dot orange" /> Medio <small>34–66</small>
        </div>
        <div>
          <span className="cp-risk-dot red" /> Alto <small>67–100</small>
        </div>
      </div>
      <div className="cp-grid equal">
        <Factores
          title="Riesgo operativo"
          desc="Variables industriales monitoreadas"
          icon={Activity}
          level="Medio"
          items={operativo}
        />
        <Factores
          title="Riesgo de ciberseguridad"
          desc="Incidencias de seguridad informática"
          icon={ShieldCheck}
          level="Bajo"
          items={ciber}
        />
      </div>
      <article className="cp-panel cp-suggestions">
        <div className="cp-panel-head">
          <h2>Acciones recomendadas</h2>
          <span className="cp-pill amber">3 pendientes</span>
        </div>
        <div className="cp-suggestion-list">
          {[
            [
              "01",
              "Revisar temperatura de Turbina 1",
              "Validar lecturas y el estado del sistema de refrigeración.",
              Thermometer,
            ],
            [
              "02",
              "Inspeccionar accesos fallidos",
              "Analizar los intentos de autenticación inusuales.",
              ShieldAlert,
            ],
            [
              "03",
              "Validar la clasificación de IA",
              "Confirmar la alerta y documentar las observaciones.",
              TrendingUp,
            ],
          ].map(([num, name, desc, Icon]) => (
            <div key={num} className="cp-suggestion">
              <span className="cp-suggestion-n">{num}</span>
              <Icon size={19} />
              <div>
                <strong>{name}</strong>
                <small>{desc}</small>
              </div>
            </div>
          ))}
        </div>
        <div className="cp-actions">
          <button
            className="cp-btn primary"
            onClick={() => onNavigate?.("Monitoreo")}
          >
            Ir a Monitoreo <ArrowUpRight size={14} />
          </button>
          <button
            className="cp-btn"
            onClick={() => onNavigate?.("Ciberseguridad")}
          >
            Ir a Ciberseguridad
          </button>
          <button
            className="cp-btn"
            onClick={() => onNavigate?.("Centro de alertas")}
          >
            Centro de alertas
          </button>
        </div>
      </article>
    </section>
  );
}
