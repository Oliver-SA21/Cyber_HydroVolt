import React, { useState } from "react";
import {
  Title,
  Stats,
  Panel,
  Pill,
  BarChart,
  exampleLogs,
  logTone,
  activar,
} from "./Elementos.jsx";
import TraficoRed from "./TraficoRed.jsx";
import RegistroAccesos from "./RegistroAccesos.jsx";
import DetalleIP from "./DetalleIP.jsx";
import UsuariosRoles from "./UsuariosRoles.jsx";
import IntegridadMensajes from "./IntegridadMensajes.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import "./Ciberseguridad.css";

const incidents = [
  ["Múltiples logins fallidos", "Alta"],
  ["Pérdida de señal sensor 4", "Media"],
  ["Mensaje MQTT alterado", "Alta"],
  ["Tráfico fuera de horario", "Baja"],
];
export default function Ciberseguridad({ onNavigate }) {
  const { puede } = useAuth();
  const [view, setView] = useState("principal");
  const [ip, setIp] = useState("192.168.1.45");
  const [notice, setNotice] = useState("");
  const home = () => {
    setView("principal");
    setNotice("");
  };
  const openIp = (value) => {
    setIp(value);
    setView("ip");
  };
  return (
    <div className="cy-module anim-scope">
      <div className="anim-vista" key={view}>
        {view === "trafico" ? (
          <TraficoRed onBack={home} onIp={openIp} />
        ) : view === "accesos" ? (
          <RegistroAccesos onBack={home} onIp={openIp} />
        ) : view === "ip" ? (
          <DetalleIP
            ip={ip}
            onBack={home}
            onAlerts={() => {
              setNotice("Consulta de alertas relacionadas: demostración.");
              home();
              onNavigate?.("Centro de alertas");
            }}
          />
        ) : view === "usuarios" ? (
          <UsuariosRoles onBack={home} />
        ) : view === "integridad" ? (
          <IntegridadMensajes
            onBack={home}
            onMonitor={() => onNavigate?.("Monitoreo")}
            onAlert={() => setNotice("Alerta de demostración generada.")}
          />
        ) : (
          <>
            <Title aside="Red industrial simulada" />
            <Stats
              items={[
                {
                  label: "Accesos fallidos (24 h)",
                  value: "18",
                  tone: "amber",
                },
                { label: "IPs sospechosas", value: "3", tone: "red" },
                {
                  label: "Sensores sin comunicación",
                  value: "1",
                  tone: "amber",
                },
                { label: "Mensajes alterados", value: "2", tone: "red" },
              ]}
            />
            <div className="cy-cols cy-wide">
              <Panel
                className="cy-flush"
                title={
                  <button
                    className="cy-text-btn"
                    onClick={() => setView("accesos")}
                  >
                    Registro de accesos ›
                  </button>
                }
              >
                <div className="cy-scroll">
                  <table className="cy-table">
                    <thead>
                      <tr>
                        <th>Hora</th>
                        <th>Usuario</th>
                        <th>IP</th>
                        <th>Resultado</th>
                      </tr>
                    </thead>
                    <tbody>
                      {exampleLogs.map((x) => (
                        <tr
                          className="cy-row-click"
                          key={x.id}
                          tabIndex={0}
                          onClick={() => openIp(x.ip)}
                          onKeyDown={activar(() => openIp(x.ip))}
                        >
                          <td>{x.time}</td>
                          <td>{x.user}</td>
                          <td>{x.ip}</td>
                          <td>
                            <Pill tone={logTone(x.result)}>{x.result}</Pill>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Panel>
              <div>
                <Panel
                  title={
                    <button
                      className="cy-text-btn"
                      onClick={() => setView("trafico")}
                    >
                      Tráfico de red industrial (paq./min) ›
                    </button>
                  }
                >
                  <BarChart umbral={60} />
                </Panel>
                <Panel title="Actividad sospechosa">
                  {incidents.map(([label, level]) => (
                    <div className="cy-activity" key={label}>
                      <button
                        onClick={() =>
                          label.includes("logins")
                            ? setView("accesos")
                            : label.includes("MQTT")
                              ? setView("integridad")
                              : label.includes("señal")
                                ? onNavigate?.("Monitoreo")
                                : setView("trafico")
                        }
                      >
                        {label}
                      </button>
                      <Pill
                        tone={
                          level === "Alta"
                            ? "red"
                            : level === "Media"
                              ? "amber"
                              : "neutral"
                        }
                      >
                        {level}
                      </Pill>
                    </div>
                  ))}
                </Panel>
              </div>
            </div>
            <div className="cy-actions">
              <button onClick={() => setView("accesos")}>
                Ver registro completo
              </button>
              {puede("VIEW_USUARIOS") && (
                <button onClick={() => setView("usuarios")}>
                  Usuarios y roles
                </button>
              )}
              <button onClick={() => setView("integridad")}>
                Integridad de mensajes
              </button>
            </div>
          </>
        )}
        {notice && (
          <p role="status" className="cy-muted">
            {notice}
          </p>
        )}
      </div>
    </div>
  );
}

