import {
  Wifi,
  Activity,
  WifiOff,
  Timer,
  Radio,
  MessageSquare,
} from "lucide-react";
import { Panel, Tiles, Status, PageHeader, StatusBar } from "./Monitoreo.jsx";

function SignalBars({ intermittent }) {
  return (
    <div
      className="mon-bars"
      aria-label={intermittent ? "Señal intermitente" : "Señal buena"}
    >
      {[8, 14, 21, 27].map((h, i) => (
        <i
          key={i}
          className={"anim-barra-v" + (intermittent && i >= 2 ? " dim" : "")}
          style={{ height: h, animationDelay: `${0.2 + i * 0.08}s` }}
        />
      ))}
    </div>
  );
}
export default function EstadoSensores({ onBack, telemetry }) {
  const rows = telemetry?.rows || [];
  const datos = rows.map((r) => ({
    id: r.sensor_name,
    location: r.asset_name,
    read: r.captured_at
      ? new Date(r.captured_at).toLocaleString("es-MX")
      : "Sin lecturas",
    status: r.measured_value == null ? "Sin datos" : "Registrado",
  }));
  const online = rows.filter((r) => r.measured_value != null).length;
  return (
    <section>
      <PageHeader
        title="Estado de sensores"
        onBack={onBack}
        SubIcon={Radio}
        subtitle="Inventario de sensores registrado en MySQL"
      />
      <Tiles
        items={[
          {
            label: "En línea",
            value: `${online}/${rows.length}`,
            color: "#167c40",
            Icon: Wifi,
          },
          {
            label: "Intermitentes",
            value: 0,
            color: "#a56600",
            Icon: Activity,
          },
          {
            label: "Sin señal",
            value: 0,
            Icon: WifiOff,
          },
          {
            label: "Latencia MQTT",
            value: "0 ms",
            Icon: Timer,
          },
        ]}
      />
      <Panel
        title="Estado de sensores"
        Icon={Radio}
        className="mon-panel-flush"
      >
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
              {datos.map((s) => (
                <tr key={s.id}>
                  <td>{s.id}</td>
                  <td>{s.location}</td>
                  <td>{s.read}</td>
                  <td>
                    <SignalBars intermittent={s.status !== "Registrado"} />
                  </td>
                  <td>
                    <Status tone={s.status === "Registrado" ? "normal" : "variable"}>
                      {s.status}
                    </Status>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel title="Mensajes MQTT recientes" Icon={MessageSquare}>
        <p className="mon-muted">
          Sin conexión MQTT configurada. No se muestran mensajes de demostración
          como reales.
        </p>
      </Panel>
      <StatusBar
        sensores={`${online}/${rows.length}`}
        updatedAt={telemetry?.checkedAt}
        label="Registros de MySQL"
      />
    </section>
  );
}
