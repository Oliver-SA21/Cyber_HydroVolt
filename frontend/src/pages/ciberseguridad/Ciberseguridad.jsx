import React, { useEffect, useState } from "react";
import {
  Title,
  Stats,
  Panel,
  Pill,
  BarChart,
  logTone,
  activar,
} from "./Elementos.jsx";
import TraficoRed from "./TraficoRed.jsx";
import RegistroAccesos from "./RegistroAccesos.jsx";
import DetalleIP from "./DetalleIP.jsx";
import UsuariosRoles from "./UsuariosRoles.jsx";
import IntegridadMensajes from "./IntegridadMensajes.jsx";
import "./Ciberseguridad.css";

const resultLabel = { success: "Exitoso", failed: "Fallido", blocked: "Bloqueado" };
const formatHour = (date) => date ? date.slice(11, 16) : "—";
const EMPTY = { failed24h: 0, suspiciousIps: 0, accesses: [], suspiciousActivity: [] };

export default function Ciberseguridad({ onNavigate }) {
  const [view, setView] = useState("principal");
  const [ip, setIp] = useState("192.168.1.45");
  const [notice, setNotice] = useState("");
  const [summary, setSummary] = useState(EMPTY);
  const [fetchError, setFetchError] = useState("");
  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const response = await fetch("/api/ciberseguridad/resumen", { credentials: "same-origin", cache: "no-store" });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.error || `No se pudo consultar Ciberseguridad (${response.status})`);
        if (active) { setSummary(data); setFetchError(""); }
      } catch (error) { if (active) setFetchError(error.message); }
    }
    refresh();
    const interval = setInterval(refresh, 15000);
    return () => { active = false; clearInterval(interval); };
  }, []);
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
                  value: fetchError ? "N/D" : summary.failed24h,
                  tone: "amber",
                },
                { label: "IPs sospechosas", value: fetchError ? "N/D" : summary.suspiciousIps, tone: "red" },
                {
                  label: "Sensores sin comunicación (sin fuente)",
                  value: "N/D",
                  tone: "amber",
                },
                { label: "Mensajes alterados (sin fuente)", value: "N/D", tone: "red" },
              ]}
            />
            {fetchError && <p role="alert" className="cy-muted" style={{ color: "#c83239" }}>{fetchError}</p>}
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
                      {(summary.accesses || []).map((x) => (
                        <tr
                          className="cy-row-click"
                          key={x.id}
                          tabIndex={0}
                          onClick={() => openIp(x.ip)}
                          onKeyDown={activar(() => openIp(x.ip))}
                        >
                          <td>{formatHour(x.occurred_at)}</td>
                          <td>{x.username}</td>
                          <td>{x.ip}</td>
                          <td><Pill tone={logTone(resultLabel[x.result] || "Fallido")}>{resultLabel[x.result] || x.result}</Pill></td>
                        </tr>
                      ))}
                      {!summary.accesses?.length && <tr><td colSpan="4">Sin accesos registrados</td></tr>}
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
                      Tráfico de red industrial (simulación) ›
                    </button>
                  }
                >
                  <BarChart umbral={60} />
                  <p className="cy-muted">Gráfica de demostración: aún no hay fuente de paquetes de red en MySQL.</p>
                </Panel>
                <Panel title="Actividad sospechosa">
                  {(summary.suspiciousActivity || []).map(({ ip: address, failures }) => (
                    <div className="cy-activity" key={address}>
                      <button onClick={() => openIp(address)}>IP {address} · {failures} intentos fallidos</button>
                      <Pill tone="red">Alta</Pill>
                    </div>
                  ))}
                  {!summary.suspiciousActivity?.length && <p className="cy-muted">Sin IPs con 5 o más intentos fallidos en las últimas 24 h.</p>}
                </Panel>
              </div>
            </div>
            <div className="cy-actions">
              <button onClick={() => setView("accesos")}>
                Ver registro completo
              </button>
              <button onClick={() => setView("usuarios")}>
                Usuarios y roles
              </button>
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

