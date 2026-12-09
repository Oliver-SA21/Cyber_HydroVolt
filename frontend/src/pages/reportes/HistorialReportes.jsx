import { useState } from "react";
import { reportesIniciales, lecturas } from "./DatosReportes.js";
import {
  Cabecera,
  Etiqueta,
  btn,
  blueBtn,
  field,
  panel,
  C,
} from "../centro_alertas/UI.jsx";
import { exportarExcel } from "../../utils/exportarExcel.js";

const mapModulo = {
  Operación: "monitoreo",
  Telemetría: "monitoreo",
  Ciberseguridad: "ciberseguridad",
  "Inteligencia Artificial": "ia",
  Alertas: "alertas",
};

export default function HistorialReportes({
  onBack,
  onNuevo,
  onPreview,
  reportes = reportesIniciales,
}) {
  const [texto, setTexto] = useState("");
  const [tipo, setTipo] = useState("");
  const [formato, setFormato] = useState("");
  const [pagina, setPagina] = useState(0);

  const arr = reportes.filter(
    (x) =>
      x.nombre.toLowerCase().includes(texto.toLowerCase()) &&
      (!tipo || x.tipo === tipo) &&
      (!formato || x.formato === formato),
  );

  const descargarReporteExcel = (r) => {
    const filas = lecturas.map((x) => ({
      "Fecha y hora": x.fecha,
      Sensor: x.sensor,
      Valor: x.valor,
      Unidad: x.unidad,
      Estado: x.estado,
    }));

    exportarExcel({
      datos: filas,
      nombreArchivo: `reporte_${r.nombre.toLowerCase().replace(/\s+/g, "_")}`,
      nombreHoja: r.tipo || "Reporte",
      modulo: mapModulo[r.tipo] || "default",
      esCritico: (fila) => fila.Estado !== "Normal",
    });
  };

  return (
    <div className="rp-historial">
      <Cabecera titulo="Reportes › Historial" onBack={onBack} />

      <div className="rp-historial-toolbar">
        <input
          className="rp-historial-search"
          placeholder="Buscar reporte"
          aria-label="Buscar reporte"
          style={field}
          value={texto}
          onChange={(e) => {
            setTexto(e.target.value);
            setPagina(0);
          }}
        />
        <select
          aria-label="Tipo"
          value={tipo}
          onChange={(e) => {
            setTipo(e.target.value);
            setPagina(0);
          }}
          style={field}
        >
          <option value="">Tipo</option>
          {[
            "Operación",
            "Ciberseguridad",
            "Telemetría",
            "Inteligencia Artificial",
            "Alertas",
          ].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          aria-label="Formato"
          value={formato}
          onChange={(e) => {
            setFormato(e.target.value);
            setPagina(0);
          }}
          style={field}
        >
          <option value="">Formato</option>
          <option>PDF</option>
          <option>CSV</option>
          <option>Excel</option>
        </select>
        <button
          className="rp-historial-new"
          style={blueBtn}
          onClick={onNuevo}
        >
          + Nuevo reporte
        </button>
      </div>

      <section className="rp-historial-panel" style={{ ...panel, padding: 0 }}>
        <div className="rp-historial-scroll">
          <table className="ch-data-table rp-historial-table">
            <thead>
              <tr style={{ background: C.gray }}>
                {["Nombre", "Tipo", "Periodo", "Formato", "Generado", ""].map(
                  (t, i) => (
                    <th key={i}>{t}</th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {arr.slice(pagina * 7, pagina * 7 + 7).map((r, i) => (
                <tr key={`${r.nombre}-${i}`}>
                  <td className="rp-historial-name">{r.nombre}</td>
                  <td>{r.tipo}</td>
                  <td>{r.periodo}</td>
                  <td className="rp-historial-format">
                    <Etiqueta valor={r.formato} />
                  </td>
                  <td className="rp-historial-date">{r.generado}</td>
                  <td className="rp-historial-action">
                    <button
                      type="button"
                      className="rp-historial-link"
                      style={{ ...btn, border: 0 }}
                      onClick={() =>
                        r.formato === "CSV" || r.formato === "Excel"
                          ? descargarReporteExcel(r)
                          : onPreview(r)
                      }
                    >
                      {r.formato === "CSV" || r.formato === "Excel"
                        ? "Descargar Excel"
                        : "Ver ↗"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="rp-historial-footer">
          <span className="rp-historial-count" style={{ color: C.muted }}>
            Mostrando {arr.length ? pagina * 7 + 1 : 0}–
            {Math.min((pagina + 1) * 7, arr.length)} de {arr.length} reportes de
            demostración
          </span>
          <div className="rp-historial-pagination">
            <button
              disabled={!pagina}
              style={btn}
              onClick={() => setPagina((p) => p - 1)}
            >
              Anterior
            </button>
            <button
              disabled={(pagina + 1) * 7 >= arr.length}
              style={btn}
              onClick={() => setPagina((p) => p + 1)}
            >
              Siguiente
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
