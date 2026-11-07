import { Panel, Tiles, Status } from "./Monitoreo.jsx";

const sensors = [
  { id: "S1 · Nivel", location: "Embalse", read: "Hace 2 s", status: "Normal" },
  {
    id: "S2 · Caudal",
    location: "Conducción",
    read: "Hace 2 s",
    status: "Normal",
  },
  {
    id: "S3 · Presión",
    location: "Conducción",
    read: "Hace 3 s",
    status: "Normal",
  },
  {
    id: "S4 · RPM",
    location: "Turbina 1",
    read: "Hace 38 s",
    status: "Intermitente",
  },
  {
    id: "S5 · Temperatura",
    location: "Turbina 1",
    read: "Hace 2 s",
    status: "Normal",
  },
  {
    id: "S6 · Potencia",
    location: "Generador 1",
    read: "Hace 2 s",
    status: "Normal",
  },
];
const messages = [
  ["14:06:02", "hydro/turbina1/temperatura", "78.0"],
  ["14:06:01", "hydro/turbina1/rpm", "600"],
  ["14:06:00", "hydro/conduccion/presion", "24.1"],
  ["14:05:59", "hydro/embalse/nivel", "412.3"],
];
function SignalBars({ intermittent }) {
  return (
    <div
      className="mon-bars"
      aria-label={intermittent ? "Señal intermitente" : "Señal buena"}
    >
      {[8, 14, 21, 27].map((h, i) => (
        <i
          key={i}
          className={intermittent && i >= 2 ? "dim" : ""}
          style={{ height: h }}
        />
      ))}
    </div>
  );
}
export default function EstadoSensores({ onBack, onSensor }) {
  return (
    <section>
      <header className="mon-head">
        <h1>
          <button className="mon-crumb" onClick={onBack} type="button">
            Monitoreo
          </button>{" "}
          › Estado de sensores
        </h1>
        <span className="mon-note">Red de sensores simulada</span>
      </header>
      <Tiles
        items={[
          { label: "En línea", value: "5/6", color: "#39791e" },
          { label: "Intermitentes", value: "1", color: "#975400" },
          { label: "Sin señal", value: "0" },
          { label: "Latencia MQTT", value: "120 ms" },
        ]}
      />
      <Panel title="Estado de sensores">
        <div className="mon-table-scroll">
          <table className="mon-sensors-table">
            <thead>
              <tr>
                {[
                  "Sensor",
                  "Ubicación",
                  "Última lectura",
                  "Señal",
                  "Estado",
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sensors.map((s) => (
                <tr
                  key={s.id}
                  onClick={s.id.includes("Temperatura") ? onSensor : undefined}
                  style={{
                    cursor: s.id.includes("Temperatura")
                      ? "pointer"
                      : undefined,
                  }}
                >
                  <td>
                    {s.id}
                    {s.id.includes("Temperatura") && (
                      <span
                        style={{
                          color: "#2166ad",
                          marginLeft: 8,
                          fontSize: 13,
                        }}
                      >
                        Ver detalle ›
                      </span>
                    )}
                  </td>
                  <td>{s.location}</td>
                  <td>{s.read}</td>
                  <td>
                    <SignalBars intermittent={s.status === "Intermitente"} />
                  </td>
                  <td>
                    <Status
                      tone={s.status === "Normal" ? "normal" : "variable"}
                    >
                      {s.status}
                    </Status>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel title="Mensajes MQTT recientes">
        {messages.map(([time, topic, value]) => (
          <div className="mon-messages" key={time}>
            <span className="mon-muted">{time}</span>
            <span>{topic}</span>
            <span>{value}</span>
          </div>
        ))}
      </Panel>
      <div className="mon-action-row">
        <button onClick={onSensor} type="button">
          Ver sensor de temperatura
        </button>
      </div>
    </section>
  );
}
