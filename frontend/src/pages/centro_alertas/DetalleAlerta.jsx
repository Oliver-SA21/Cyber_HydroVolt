import { useEffect, useState } from "react";
import { Cabecera, Barra, Graph, btn, panel, C } from "./UI.jsx";
import {
  crearObservacionApi,
  listarHistorialAlertaApi,
  listarObservacionesApi,
} from "../../api/alerts.js";
import { obtenerAnomaliaApi, obtenerEventoApi } from "../../api/catalog.js";

function fechaHora(iso) {
  if (!iso) return "—";
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return "—";
  return fecha.toLocaleString("es-MX", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

export default function DetalleAlerta({
  alerta,
  onBack,
  onActualizar,
  onModal,
}) {
  const esApi = alerta.origen === "api";
  const [nota, setNota] = useState(alerta.nota || "");
  const [status, setStatus] = useState(alerta.estado || "Nueva");
  const [observaciones, setObservaciones] = useState([]);
  const [historial, setHistorial] = useState([]);
  const [evento, setEvento] = useState(null);
  const [anomalia, setAnomalia] = useState(null);
  const [nuevaObservacion, setNuevaObservacion] = useState("");
  const [cargandoExtra, setCargandoExtra] = useState(false);
  const [errorExtra, setErrorExtra] = useState("");

  useEffect(() => {
    setStatus(alerta.estado || "Nueva");
    setNota(alerta.nota || "");
  }, [alerta.id, alerta.estado, alerta.nota]);

  useEffect(() => {
    if (!esApi || !alerta.apiId) return;

    let activo = true;

    async function cargar() {
      setCargandoExtra(true);
      setErrorExtra("");

      const [obs, hist, evt, ano] = await Promise.allSettled([
        listarObservacionesApi(alerta.apiId),
        listarHistorialAlertaApi(alerta.apiId),
        alerta.sourceEventId
          ? obtenerEventoApi(alerta.sourceEventId)
          : Promise.resolve(null),
        alerta.sourceAnomalyId
          ? obtenerAnomaliaApi(alerta.sourceAnomalyId)
          : Promise.resolve(null),
      ]);

      if (!activo) return;

      if (obs.status === "fulfilled") {
        setObservaciones(obs.value.observaciones);
      } else {
        setErrorExtra(obs.reason?.message || "No se pudieron cargar las notas.");
      }

      if (hist.status === "fulfilled") {
        setHistorial(hist.value.historial);
      }

      if (evt.status === "fulfilled") {
        setEvento(evt.value);
      }

      if (ano.status === "fulfilled") {
        setAnomalia(ano.value);
      }

      setCargandoExtra(false);
    }

    cargar();

    return () => {
      activo = false;
    };
  }, [
    esApi,
    alerta.apiId,
    alerta.actualizadaEn,
    alerta.sourceEventId,
    alerta.sourceAnomalyId,
  ]);

  const guardarEstado = (v) => {
    setStatus(v);
    onActualizar({ estado: v });
  };

  const guardarNota = () => {
    if (!nota.trim()) return;
    onActualizar({ nota: nota.trim() });
  };

  const agregarObservacion = async () => {
    const texto = nuevaObservacion.trim();
    if (!texto) return;

    try {
      const creada = await crearObservacionApi(alerta.apiId, texto);
      setObservaciones((prev) => [...prev, creada]);
      setNuevaObservacion("");
    } catch (err) {
      setErrorExtra(err?.message || "No se pudo guardar la observación.");
    }
  };

  const ia = alerta.ia;
  const pF = ia ? ia.probabilidades[1][1] : 78;
  const pC = ia ? ia.probabilidades[2][1] : 22;

  const h = alerta.hora;
  const tiempos = h ? [h, h, h] : ["14:06", "14:07", "14:10"];

  const ultimo =
    status === "Revisión"
      ? "En revisión por el analista"
      : status === "Cerrada"
        ? "Alerta cerrada"
        : "Pendiente de reconocimiento";

  return (
    <>
      <Cabecera
        titulo={`Centro de alertas › ${alerta.id}`}
        onBack={onBack}
        badge={alerta.riesgo}
      />

      <p style={{ color: C.muted, marginTop: -8 }}>
        Fuente: {esApi ? "API /api/v1/alerts" : "simulación local"}
      </p>

      <div
        className="ca-grid"
        style={{
          display: "grid",
          gridTemplateColumns: "1.6fr 1fr",
          gap: 22,
        }}
      >
        <div>
          {esApi ? (
            <>
              <section style={{ ...panel, marginBottom: 22 }}>
                <h2 style={{ fontSize: 19, fontWeight: 600 }}>
                  Evento de origen
                </h2>

                {cargandoExtra && (
                  <p style={{ color: C.muted }}>Consultando la API…</p>
                )}

                {!cargandoExtra && evento && (
                  <>
                    <p style={{ fontSize: 18 }}>{evento.event_type}</p>
                    <p style={{ color: C.muted }}>
                      {evento.description}
                    </p>
                    <p style={{ color: C.muted }}>
                      Ocurrió: {fechaHora(evento.occurred_at)} · Severidad:{" "}
                      {evento.severity}
                      {evento.source ? ` · Fuente: ${evento.source}` : ""}
                    </p>
                  </>
                )}

                {!cargandoExtra &&
                  !evento &&
                  (alerta.sourceEventId ? (
                    <p style={{ color: C.muted }}>
                      No se pudo recuperar el evento {alerta.sourceEventId}.
                    </p>
                  ) : (
                    <p style={{ color: C.muted }}>
                      Esta alerta no tiene un evento de origen; puede provenir
                      de una anomalía detectada.
                    </p>
                  ))}

                {!cargandoExtra && anomalia && (
                  <>
                    <h3 style={{ fontSize: 17, fontWeight: 600 }}>
                      Anomalía de origen
                    </h3>
                    <p style={{ color: C.muted }}>
                      Sensor {anomalia.sensor_id} · score {anomalia.score} ·
                      detector {anomalia.detector}
                      {anomalia.model_version
                        ? ` · versión ${anomalia.model_version}`
                        : ""}
                    </p>
                    <p style={{ color: C.muted }}>
                      {anomalia.explanation ||
                        "La API no incluye una explicación adicional."}
                    </p>
                  </>
                )}
              </section>

              <section style={panel}>
                <h2 style={{ fontSize: 19, fontWeight: 600 }}>
                  Línea de tiempo
                </h2>

                <p>
                  🔵　<span style={{ color: C.muted }}>
                    {fechaHora(alerta.creadaEn)}
                  </span>　Alerta creada en la API
                </p>

                {historial.map((cambio) => (
                  <p key={cambio.id}>
                    🔵　<span style={{ color: C.muted }}>
                      {fechaHora(cambio.changed_at)}
                    </span>　{cambio.previous_status} → {cambio.new_status}
                  </p>
                ))}

                <p>
                  🔵　<span style={{ color: C.muted }}>
                    {fechaHora(alerta.actualizadaEn)}
                  </span>　Última actualización
                </p>
              </section>
            </>
          ) : (
            <>
              <section style={{ ...panel, marginBottom: 22 }}>
                <h2 style={{ fontSize: 19, fontWeight: 600 }}>
                  {ia
                    ? "Mediciones alrededor del evento"
                    : "Temperatura Turbina 1 alrededor del evento"}
                </h2>
                <Graph />
                <p style={{ color: C.muted, fontSize: 13 }}>
                  Serie ilustrativa de la simulación local.
                </p>
              </section>

              <section style={{ ...panel, marginBottom: 22 }}>
                <h2 style={{ fontSize: 19, fontWeight: 600 }}>
                  Eventos relacionados
                </h2>

                {(
                  alerta.eventos || [
                    ["14:06", "Lectura fuera de rango", "Sensor S5"],
                    ["14:05", "Variación de presión", "Sensor S3"],
                    ["14:02", "Sin accesos sospechosos", "Red industrial"],
                  ]
                ).map((x, i) => (
                  <div
                    key={i}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      flexWrap: "wrap",
                      gap: 12,
                      borderBottom: `1px solid ${C.border}`,
                      padding: "15px 0",
                    }}
                  >
                    <span style={{ color: C.muted }}>{x[0]}</span>
                    <span>{x[1]}</span>
                    <span style={{ color: C.muted }}>{x[2]}</span>
                  </div>
                ))}
              </section>

              <section style={panel}>
                <h2 style={{ fontSize: 19, fontWeight: 600 }}>
                  Línea de tiempo
                </h2>

                {[
                  [tiempos[0], "Alerta generada por la IA"],
                  [tiempos[1], "Notificada al operador"],
                  [tiempos[2], ultimo],
                ].map((x, i) => (
                  <p key={i}>
                    🔵　<span style={{ color: C.muted }}>{x[0]}</span>　{x[1]}
                  </p>
                ))}
              </section>
            </>
          )}
        </div>

        <div>
          <section
            style={{
              ...panel,
              background: C.gray,
              marginBottom: 22,
            }}
          >
            <h2 style={{ fontSize: 19, fontWeight: 600 }}>
              Clasificación de IA
            </h2>

            {esApi ? (
              <p style={{ color: C.muted }}>
                La API no expone una clasificación de IA para esta alerta. No se
                muestran probabilidades inventadas.
              </p>
            ) : (
              <>
                <p style={{ fontSize: 24 }}>
                  {ia ? ia.claseNombre : "Falla operativa"}
                </p>

                <Barra label="Falla operativa" value={pF} />
                <Barra label="Posible ciberataque" value={pC} color="#e74b4b" />

                <p style={{ color: C.muted, fontSize: 13 }}>
                  Modelo: {alerta.modelo || "Red neuronal"} · Confianza{" "}
                  {(alerta.confianza ?? 0.93).toFixed(2)}
                </p>
              </>
            )}
          </section>

          <section style={panel}>
            <div
              style={{
                display: "flex",
                gap: 8,
                flexWrap: "wrap",
                marginBottom: 25,
              }}
            >
              {(esApi
                ? ["Revisión", "Cerrada"]
                : ["Nueva", "Revisión", "Cerrada"]
              ).map((s) => (
                <button
                  key={s}
                  onClick={() => guardarEstado(s)}
                  disabled={esApi && status === s}
                  style={{
                    ...btn,
                    padding: "9px 13px",
                    background: status === s ? "#e5f2ff" : "white",
                  }}
                >
                  {s === "Revisión" ? "En revisión" : s}
                </button>
              ))}
            </div>

            <div style={{ display: "grid", gap: 12 }}>
              {(!esApi || alerta.estadoApi === "pending") && (
                <button style={btn} onClick={() => guardarEstado("Revisión")}>
                  Reconocer alerta
                </button>
              )}

              {esApi && alerta.estadoApi === "under_investigation" && (
                <button style={btn} onClick={() => guardarEstado("Cerrada")}>
                  Cerrar alerta
                </button>
              )}

              {esApi && alerta.estadoApi === "attended" && (
                <button style={btn} onClick={() => guardarEstado("Revisión")}>
                  Reabrir alerta
                </button>
              )}

              {!esApi && (
                <button style={btn} onClick={() => onModal("escalar")}>
                  Escalar a Ciberseguridad
                </button>
              )}

              <button style={btn} onClick={() => onModal("falso")}>
                Marcar como falso positivo
              </button>
            </div>

            <p style={{ color: C.muted, margin: "25px 0" }}>
              Asignada a: {esApi ? "no disponible en la API" : alerta.escalada || "Analista"}
            </p>

            {esApi ? (
              <>
                {alerta.nota && (
                  <p style={{ color: C.muted }}>
                    Nota de resolución: {alerta.nota}
                  </p>
                )}

                <h3 style={{ fontSize: 17, fontWeight: 600 }}>
                  Observaciones (API)
                </h3>

                {cargandoExtra && (
                  <p style={{ color: C.muted }}>Cargando observaciones…</p>
                )}

                {observaciones.length === 0 && !cargandoExtra && (
                  <p style={{ color: C.muted }}>
                    La alerta no tiene observaciones registradas.
                  </p>
                )}

                {observaciones.map((o) => (
                  <p key={o.id} style={{ color: C.muted }}>
                    {fechaHora(o.created_at)} · {o.content}
                  </p>
                ))}

                {errorExtra && (
                  <p role="alert" style={{ color: "#b72a2a" }}>
                    {errorExtra}
                  </p>
                )}

                <label style={{ display: "block", marginTop: 14 }}>
                  Nueva observación
                  <textarea
                    value={nuevaObservacion}
                    onChange={(e) => setNuevaObservacion(e.target.value)}
                    style={{
                      display: "block",
                      width: "100%",
                      height: 110,
                      marginTop: 10,
                      border: `1px dashed ${C.border}`,
                      borderRadius: 9,
                      padding: 12,
                      font: "inherit",
                    }}
                  />
                </label>
                <button
                  type="button"
                  style={{ ...btn, marginTop: 10 }}
                  onClick={agregarObservacion}
                  disabled={!nuevaObservacion.trim()}
                >
                  Guardar observación
                </button>
              </>
            ) : (
              <label>
                Notas del analista
                <textarea
                  value={nota}
                  onChange={(e) => setNota(e.target.value)}
                  style={{
                    display: "block",
                    width: "100%",
                    height: 140,
                    marginTop: 10,
                    border: `1px dashed ${C.border}`,
                    borderRadius: 9,
                    padding: 12,
                    font: "inherit",
                  }}
                />
                <button
                  type="button"
                  style={{ ...btn, marginTop: 10 }}
                  onClick={guardarNota}
                  disabled={!nota.trim()}
                >
                  Guardar nota
                </button>
              </label>
            )}
          </section>
        </div>
      </div>

      <style>{`
        @media(max-width:1050px){
          .ca-grid{grid-template-columns:1fr!important}
        }
      `}</style>
    </>
  );
}
