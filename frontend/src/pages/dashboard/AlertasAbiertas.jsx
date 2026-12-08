import { useEffect } from "react";
import {
  X,
  BellRing,
  Thermometer,
  ShieldAlert,
  Radio,
  Gauge,
  Activity,
  ArrowUpRight,
  CircleAlert,
} from "lucide-react";
import "./css/AlertasAbiertas.css";
const items = [
  {
    id: "ALT-042",
    name: "Temperatura Turbina 1 alta",
    source: "Operativa",
    time: "14:06",
    level: "Alta",
    icon: Thermometer,
  },
  {
    id: "ALT-041",
    name: "Accesos fallidos x5",
    source: "Ciberseguridad",
    time: "14:05",
    level: "Alta",
    icon: ShieldAlert,
  },
  {
    id: "ALT-040",
    name: "Pérdida de señal sensor 4",
    source: "Ciberseguridad",
    time: "13:58",
    level: "Media",
    icon: Radio,
  },
  {
    id: "ALT-039",
    name: "Variación de presión",
    source: "Operativa",
    time: "13:40",
    level: "Media",
    icon: Activity,
  },
  {
    id: "ALT-037",
    name: "RPM fuera de rango",
    source: "Operativa",
    time: "13:22",
    level: "Baja",
    icon: Gauge,
  },
];
export default function AlertasAbiertas({ onClose, onNavigate }) {
  useEffect(() => {
    const handler = (e) => {
      if (e.key === "Escape") onClose?.();
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);
  const go = () => {
    onClose?.();
    onNavigate?.("Centro de alertas");
  };
  return (
    <div
      className="cp-alert-overlay"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose?.();
      }}
    >
      <section
        className="cp-alert-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="cp-alert-heading"
      >
        <header className="cp-alert-top">
          <div className="cp-alert-heading-icon">
            <BellRing size={24} />
          </div>
          <div>
            <span className="cp-alert-kicker">CENTRO DE OPERACIONES</span>
            <h2 id="cp-alert-heading">Alertas que requieren atención</h2>
            <p>5 eventos abiertos · Datos de simulación</p>
          </div>
          <button className="cp-close" aria-label="Cerrar" onClick={onClose}>
            <X size={20} />
          </button>
        </header>
        <div className="cp-alert-summary">
          <div>
            <strong>02</strong>
            <span>Prioridad alta</span>
          </div>
          <div>
            <strong>02</strong>
            <span>Prioridad media</span>
          </div>
          <div>
            <strong>01</strong>
            <span>Prioridad baja</span>
          </div>
        </div>
        <div className="cp-alert-list">
          {items.map((a) => (
            <div className="cp-alert-row" key={a.id}>
              <div className="cp-alert-row-icon">
                <a.icon size={20} />
              </div>
              <div className="cp-alert-row-text">
                <strong>{a.name}</strong>
                <small>
                  {a.id} · {a.source} · {a.time}
                </small>
              </div>
              <span className={"cp-level " + a.level.toLowerCase()}>
                {a.level}
              </span>
              <button
                className="cp-row-go"
                onClick={go}
                aria-label={"Ver " + a.id}
              >
                <ArrowUpRight size={19} />
              </button>
            </div>
          ))}
        </div>
        <footer className="cp-alert-footer">
          <span>
            <CircleAlert size={16} /> Las acciones son demostrativas
          </span>
          <button onClick={go}>
            Abrir Centro de alertas <ArrowUpRight size={16} />
          </button>
        </footer>
      </section>
    </div>
  );
}
