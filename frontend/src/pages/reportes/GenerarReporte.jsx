import { useState } from "react";
import { configuracionInicial } from "./DatosReportes.js";
import {
  Cabecera,
  btn,
  blueBtn,
  field,
  panel,
  C,
} from "../centro_alertas/UI.jsx";
export default function GenerarReporte({
  config,
  onChange,
  onBack,
  onPreview,
  onGenerate,
}) {
  const cambiar = (k, v) => onChange({ ...config, [k]: v });
  const opciones = [
    "Resumen general",
    "Telemetría por sensor",
    "Alertas y eventos",
    "Accesos y ciberseguridad",
    "Clasificaciones de IA",
  ];
  return (
    <>
      <Cabecera titulo="Reportes › Generar reporte" onBack={onBack} />
      <div
        style={{ display: "grid", gridTemplateColumns: "1.45fr 1fr", gap: 20 }}
        className="r-grid"
      >
        <section style={panel}>
          <h2 style={{ fontSize: 19, fontWeight: 400, margin: "0 0 24px" }}>
            Configuración del reporte
          </h2>
          <div
            style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}
            className="r-fields"
          >
            {[
              [
                "tipo",
                "Tipo de reporte",
                [
                  "Operación de la central",
                  "Alertas",
                  "Telemetría",
                  "Ciberseguridad",
                  "Inteligencia Artificial",
                ],
              ],
              [
                "periodo",
                "Periodo",
                ["Últimos 7 días", "Últimas 24 horas", "Últimos 30 días"],
              ],
              [
                "componente",
                "Componente",
                [
                  "Toda la central",
                  "Embalse",
                  "Conducción",
                  "Turbina 1",
                  "Turbina 2",
                  "Generador 1",
                  "Generador 2",
                ],
              ],
              [
                "sensor",
                "Sensor",
                [
                  "Todos",
                  "Nivel",
                  "Caudal",
                  "Presión",
                  "RPM",
                  "Temperatura",
                  "Potencia",
                ],
              ],
            ].map(([key, label, values]) => (
              <label key={key} style={{ color: C.muted }}>
                {label}
                <select
                  value={config[key]}
                  onChange={(e) => cambiar(key, e.target.value)}
                  style={{
                    ...field,
                    width: "100%",
                    display: "block",
                    marginTop: 8,
                  }}
                >
                  {values.map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
            ))}
          </div>
          <h3 style={{ fontWeight: 400, marginTop: 40 }}>
            Incluir en el reporte
          </h3>
          {opciones.map((x) => (
            <label key={x} style={{ display: "block", margin: "18px 0" }}>
              <input
                type="checkbox"
                style={{ marginRight: 13 }}
                checked={config.secciones.includes(x)}
                onChange={(e) =>
                  cambiar(
                    "secciones",
                    e.target.checked
                      ? [...config.secciones, x]
                      : config.secciones.filter((y) => y !== x),
                  )
                }
              />
              {x}
            </label>
          ))}
          <h3 style={{ fontWeight: 400, marginTop: 35 }}>Formato</h3>
          <div style={{ display: "flex", gap: 11, flexWrap: "wrap" }}>
            {["PDF", "CSV", "Excel"].map((x) => (
              <button
                key={x}
                type="button"
                style={{
                  ...btn,
                  minWidth: 112,
                  background: config.formato === x ? "#e5f2ff" : "white",
                  color: config.formato === x ? C.blue : C.ink,
                }}
                onClick={() => cambiar("formato", x)}
              >
                {x}
              </button>
            ))}
          </div>
          <div style={{ display: "flex", gap: 22, marginTop: 65 }}>
            <button style={{ ...btn, flex: 1 }} onClick={onPreview}>
              Vista previa
            </button>
            <button style={{ ...blueBtn, flex: 1 }} onClick={onGenerate}>
              Generar reporte
            </button>
          </div>
        </section>
        <section style={panel}>
          <h2 style={{ fontSize: 19, fontWeight: 400, margin: "0 0 36px" }}>
            Resumen de la selección
          </h2>
          {[
            ["Tipo", config.tipo],
            ["Periodo", config.periodo],
            ["Componente", config.componente],
            ["Secciones", `${config.secciones.length} de 5`],
            ["Formato", config.formato],
            [
              "Páginas estimadas",
              `≈ ${Math.max(2, config.secciones.length + 2)}`,
            ],
          ].map(([a, b]) => (
            <div
              key={a}
              style={{
                borderBottom: `1px solid ${C.border}`,
                padding: "13px 0",
              }}
            >
              <div style={{ color: C.muted, fontSize: 15, marginBottom: 7 }}>
                {a}
              </div>
              <div>{b}</div>
            </div>
          ))}
          <p style={{ color: C.muted, marginTop: 30 }}>
            El reporte se genera con datos simulados.
          </p>
        </section>
      </div>
      <style>{`@media(max-width:1000px){.r-grid{grid-template-columns:1fr!important}}@media(max-width:650px){.r-fields{grid-template-columns:1fr!important}}`}</style>
    </>
  );
}