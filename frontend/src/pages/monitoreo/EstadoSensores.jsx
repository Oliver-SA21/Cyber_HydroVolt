import { useEffect, useState } from "react";
import {
  Wifi,
  Activity,
  WifiOff,
  Timer,
  Radio,
  MessageSquare,
} from "lucide-react";
import { Panel, Tiles, Status, PageHeader, StatusBar } from "./Monitoreo.jsx";
import {
  listarDispositivosApi,
  listarMedicionesApi,
  listarSensoresApi,
} from "../../api/catalog.js";

const ESTADOS = {
  active: { etiqueta: "Normal", tono: "normal" },
  inactive: { etiqueta: "Sin señal", tono: "alta" },
  maintenance: { etiqueta: "Mantenimiento", tono: "variable" },
};

function estadoSensor(status) {
  return ESTADOS[status] || { etiqueta: status || "Desconocido", tono: "variable" };
}

function fechaRelativa(iso) {
  if (!iso) return "Sin lecturas";
  const diferencia = Date.now() - new Date(iso).getTime();

  if (!Number.isFinite(diferencia)) return "Sin lecturas";
  if (diferencia < 60_000) {
    return `Hace ${Math.max(1, Math.round(diferencia / 1000))} s`;
  }
  if (diferencia < 3_600_000) {
    return `Hace ${Math.round(diferencia / 60_000)} min`;
  }
  if (diferencia < 86_400_000) {
    return `Hace ${Math.round(diferencia / 3_600_000)} h`;
  }
  return `Hace ${Math.round(diferencia / 86_400_000)} d`;
}

function horaCorta(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleTimeString("es-MX", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
}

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

export default function EstadoSensores({ onBack, onSensor }) {
  const [sensores, setSensores] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let activo = true;

    async function cargar() {
      try {
        const [catalogoDispositivos, catalogoSensores] = await Promise.all([
          listarDispositivosApi(),
          listarSensoresApi(),
        ]);

        const dispositivos = new Map(
          catalogoDispositivos.dispositivos.map((d) => [d.id, d]),
        );

        const conUltima = await Promise.all(
          catalogoSensores.sensores.map(async (sensor) => {
            let ultima = null;

            try {
              const respuesta = await listarMedicionesApi({
                sensorId: sensor.id,
                limit: 1,
              });
              ultima = respuesta.mediciones[0] || null;
            } catch {
              // Una lectura individual puede fallar sin invalidar el catálogo.
              ultima = null;
            }

            return {
              ...sensor,
              dispositivo: dispositivos.get(sensor.device_id) || null,
              ultima,
            };
          }),
        );

        if (activo) {
          setSensores(conUltima);
          setError("");
        }
      } catch (err) {
        if (activo) {
          setError(err?.message || "No se pudo cargar el catálogo de sensores.");
        }
      } finally {
        if (activo) setCargando(false);
      }
    }

    cargar();

    return () => {
      activo = false;
    };
  }, []);

  const total = sensores.length;
  const activos = sensores.filter((s) => s.status === "active").length;
  const inactivos = sensores.filter((s) => s.status === "inactive").length;
  const mantenimiento = sensores.filter(
    (s) => s.status === "maintenance",
  ).length;

  const ultimasMediciones = sensores
    .filter((s) => s.ultima)
    .sort(
      (a, b) =>
        new Date(b.ultima.observed_at).getTime() -
        new Date(a.ultima.observed_at).getTime(),
    )
    .slice(0, 8);

  const hayTemperatura = sensores.some((s) =>
    `${s.measurement_type} ${s.name}`.toLowerCase().includes("temp"),
  );

  return (
    <section>
      <PageHeader
        title={
          <>
            <button className="mon-crumb" onClick={onBack} type="button">
              Monitoreo
            </button>{" "}
            › Estado de sensores
          </>
        }
        SubIcon={Radio}
        subtitle="Catálogo y últimas mediciones de la API"
      />
      <Tiles
        items={[
          {
            label: "En línea",
            value: total ? `${activos}/${total}` : "—",
            color: "#167c40",
            Icon: Wifi,
          },
          {
            label: "Sin señal",
            value: String(inactivos),
            color: inactivos ? "#c83239" : undefined,
            Icon: WifiOff,
          },
          {
            label: "Mantenimiento",
            value: String(mantenimiento),
            color: mantenimiento ? "#a56600" : undefined,
            Icon: Activity,
          },
          {
            label: "Sensores registrados",
            value: String(total),
            Icon: Timer,
          },
        ]}
      />
      <Panel
        title="Estado de sensores"
        Icon={Radio}
        className="mon-panel-flush"
      >
        {cargando && (
          <p className="mon-muted" style={{ padding: 22 }} role="status">
            Cargando sensores desde la API…
          </p>
        )}

        {!cargando && error && (
          <p style={{ padding: 22, color: "#c83239" }} role="alert">
            {error}
          </p>
        )}

        {!cargando && !error && total === 0 && (
          <p className="mon-muted" style={{ padding: 22 }}>
            La API no tiene sensores registrados.
          </p>
        )}

        {!cargando && !error && total > 0 && (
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
                {sensores.map((s) => {
                  const estado = estadoSensor(s.status);
                  const abre =
                    hayTemperatura &&
                    `${s.measurement_type} ${s.name}`
                      .toLowerCase()
                      .includes("temp");

                  return (
                    <tr
                      key={s.id}
                      className={abre ? "clickable" : undefined}
                      tabIndex={abre ? 0 : undefined}
                      onClick={abre ? onSensor : undefined}
                      onKeyDown={
                        abre
                          ? (e) => {
                              if (e.key === "Enter" || e.key === " ") {
                                e.preventDefault();
                                onSensor();
                              }
                            }
                          : undefined
                      }
                    >
                      <td>
                        {s.code} · {s.name}
                        {abre && (
                          <span
                            style={{
                              color: "#1269d0",
                              marginLeft: 8,
                              fontSize: 13,
                              fontWeight: 700,
                            }}
                          >
                            Ver detalle ›
                          </span>
                        )}
                      </td>
                      <td>
                        {s.dispositivo?.name || "Dispositivo no disponible"}
                      </td>
                      <td>
                        {s.ultima
                          ? `${fechaRelativa(s.ultima.observed_at)} · ${s.ultima.value} ${s.ultima.unit}`
                          : "Sin lecturas"}
                      </td>
                      <td>
                        <SignalBars intermittent={s.status !== "active"} />
                      </td>
                      <td>
                        <Status tone={estado.tono}>{estado.etiqueta}</Status>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
      <Panel title="Últimas mediciones (API)" Icon={MessageSquare}>
        {ultimasMediciones.length === 0 ? (
          <p className="mon-muted">
            La API no tiene mediciones registradas para estos sensores.
          </p>
        ) : (
          <div className="anim-stagger">
            {ultimasMediciones.map((s, i) => (
              <div className="mon-messages" key={s.ultima.id} style={{ "--i": i }}>
                <span className="mon-muted">
                  {horaCorta(s.ultima.observed_at)}
                </span>
                <span>
                  {s.code} · {s.name}
                </span>
                <span>
                  {s.ultima.value} {s.ultima.unit}
                </span>
              </div>
            ))}
          </div>
        )}
      </Panel>
      <StatusBar
        sensores={total ? `${activos}/${total}` : "—"}
        titulo="Catálogo de sensores (API)"
        actualizado={
          ultimasMediciones[0]
            ? fechaRelativa(ultimasMediciones[0].ultima.observed_at)
            : "sin lecturas"
        }
        estado="Fuente: /api/v1/sensors"
      />
      {hayTemperatura && (
        <div className="mon-action-row">
          <button onClick={onSensor} type="button">
            Ver sensor de temperatura (demostración)
          </button>
        </div>
      )}
    </section>
  );
}
