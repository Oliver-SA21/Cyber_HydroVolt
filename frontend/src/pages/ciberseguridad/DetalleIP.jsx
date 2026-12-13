import React, { useEffect, useState } from "react";
import { Title, Stats, Panel, BarChart } from "./Elementos.jsx";

const labels = { suspicious: "Sospechosa", safe: "Segura", blocked: "Bloqueada (registro)", observed: "En observación" };
const showTime = (v) => v ? v.slice(11, 16) : "—";

export default function DetalleIP({ ip, onBack, onAlerts }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  async function load(signal) {
    try {
      const response = await fetch(`/api/ciberseguridad/ip?ip=${encodeURIComponent(ip)}`, {
        credentials: "same-origin", cache: "no-store", signal,
      });
      const json = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(json.error || `No se pudo consultar la IP (${response.status})`);
      setData(json);
      setError("");
    } catch (e) { if (e.name !== "AbortError") setError(e.message); }
  }
  useEffect(() => {
    const controller = new AbortController();
    setData(null);
    setMessage("");
    load(controller.signal);
    return () => controller.abort();
  }, [ip]);

  async function changeStatus(status) {
    setSaving(true);
    setMessage("");
    try {
      const response = await fetch("/api/ciberseguridad/ip/estado", {
        method: "PATCH", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ip, status }),
      });
      const json = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(json.error || `No se pudo guardar (${response.status})`);
      setMessage(json.message || "Clasificación guardada.");
      await load();
    } catch (e) { setError(e.message); }
    finally { setSaving(false); }
  }

  const hourly = data?.failuresByHour || [];
  const userCounts = data?.attemptedUsers || [];
  const maxAttempts = Math.max(1, ...userCounts.map(x => x.attempts));
  return <>
    <Title detail={`IP ${ip}`} badge={labels[data?.status] || "Consultando…"} onBack={onBack} />
    {error && <p role="alert" className="cy-muted" style={{ color: "#c83239" }}>{error}</p>}
    <Stats items={[
      { label: "Intentos fallidos (24 h)", value: data?.failed24h ?? "—", tone: "red" },
      { label: "Usuarios intentados", value: data?.usernames ?? "—" },
      { label: "Primer intento (24 h)", value: showTime(data?.firstAttempt) },
      { label: "Último intento (24 h)", value: showTime(data?.lastAttempt) },
    ]}/>
    <div className="cy-cols cy-wide">
      <Panel title="Intentos por hora (24 h)">
        {hourly.length ? <BarChart values={hourly.map(x => x.attempts)} labels={hourly.map(x => x.hour.slice(11,16))} color="#e74a4a" unit="intentos"/> : <p className="cy-muted">No hay intentos fallidos registrados en las últimas 24 horas.</p>}
      </Panel>
      <Panel title="Usuarios intentados">
        {userCounts.map(({ username, attempts }, i) => (
          <div className="cy-progress" key={username}>
            <div>{username}<span>{attempts} intentos</span></div>
            <div className="cy-track"><div className="anim-barra-fill" style={{width:`${(attempts/maxAttempts)*100}%`,background:"#e74a4a",animationDelay:`${0.2+i*0.12}s`}}/></div>
          </div>
        ))}
        {!userCounts.length && <p className="cy-muted">Sin usuarios intentados en las últimas 24 horas.</p>}
        <p className="cy-muted cy-bottom-note">Origen: accesos registrados por la aplicación web. En desarrollo local la IP puede ser 127.0.0.1.</p>
      </Panel>
    </div>
    <Panel title="Acciones">
      <p>Esta IP acumula {data?.failed24h ?? 0} intentos fallidos en 24 horas.</p>
      <div className="cy-actions">
        <button className="cy-primary" disabled={saving || !data} onClick={() => changeStatus("blocked")}>Marcar como bloqueada</button>
        <button disabled={saving || !data} onClick={() => changeStatus("safe")}>Marcar como segura</button>
        <button onClick={onAlerts}>Ver alertas relacionadas</button>
      </div>
      <p className="cy-muted">Clasificación guardada en MySQL: {labels[data?.status] || "Pendiente"}. Esta acción NO bloquea ninguna IP en la red ni en el servidor.</p>
      {message && <p role="status" className="cy-muted">{message}</p>}
    </Panel>
  </>;
}
