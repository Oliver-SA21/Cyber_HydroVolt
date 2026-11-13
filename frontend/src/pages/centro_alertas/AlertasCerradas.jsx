import { useState } from "react";
import { Cabecera, Etiqueta, btn, field, panel, C } from "./UI.jsx";
import { exportarExcel } from "../../utils/exportarExcel.js";

export default function AlertasCerradas({ alertas, onBack, onOpen }) {
  const [buscar, setBuscar] = useState(""),
    [res, setRes] = useState(""),
    [tipo, setTipo] = useState(""),
    [pagina, setPagina] = useState(0);

  const items = alertas.filter(
    (a) =>
      (a.id + " " + a.evento).toLowerCase().includes(buscar.toLowerCase()) &&
      (!res || a.resolucion === res) &&
      (!tipo || a.tipo === tipo)
  );

  const handleExport = () => {
    const filas = items.map((a) => ({
      ID: a.id,
      Evento: a.evento,
      Tipo: a.tipo,
      Riesgo: a.riesgo,
      Resolución: a.resolucion || "Resuelta",
      Fecha: a.fecha,
      "Tiempo de atención": a.atencion || "15 min",
    }));

    exportarExcel({
      datos: filas,
      nombreArchivo: "alertas_cerradas",
      nombreHoja: "Alertas Cerradas",
      modulo: "alertas",
      esCritico: (fila) => fila.Riesgo === "Alta" || fila.Riesgo === "Crítica",
    });
  };

  return (
    <>
      <Cabecera titulo="Centro de alertas › Alertas cerradas" onBack={onBack} />
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 25 }}>
        <input
          placeholder="Buscar por ID o evento"
          aria-label="Buscar"
          style={{ ...field, width: 310 }}
          value={buscar}
          onChange={(e) => {
            setBuscar(e.target.value);
            setPagina(0);
          }}
        />
        <select
          value={res}
          onChange={(e) => {
            setRes(e.target.value);
            setPagina(0);
          }}
          style={field}
          aria-label="Resolución"
        >
          <option value="">Resolución</option>
          <option>Resuelta</option>
          <option>Falso positivo</option>
        </select>
        <select
          value={tipo}
          onChange={(e) => {
            setTipo(e.target.value);
            setPagina(0);
          }}
          style={field}
          aria-label="Tipo"
        >
          <option value="">Tipo</option>
          <option>Operativa</option>
          <option>Ciber</option>
        </select>
        <button style={{ ...btn, marginLeft: "auto" }} onClick={handleExport}>
          Exportar lista (Excel)
        </button>
      </div>
      <section style={{ ...panel, padding: 0, minHeight: 670, display: "flex", flexDirection: "column" }}>
        <div style={{ overflowX: "auto", flex: 1 }}>
          <table style={{ borderCollapse: "collapse", width: "100%" }}>
            <thead>
              <tr style={{ background: C.gray }}>
                {["ID", "Evento", "Tipo", "Riesgo", "Resolución", "Cerrada", "Tiempo de atención"].map((k) => (
                  <th key={k} style={{ padding: 18, fontWeight: 400, color: C.muted, textAlign: "left" }}>
                    {k}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.slice(pagina * 7, pagina * 7 + 7).map((a) => (
                <tr key={a.id} onClick={() => onOpen(a.id)} style={{ borderBottom: `1px solid ${C.border}`, cursor: "pointer" }}>
                  <td style={{ padding: 18 }}>{a.id}</td>
                  <td>{a.evento}</td>
                  <td>{a.tipo}</td>
                  <td>
                    <Etiqueta valor={a.riesgo} />
                  </td>
                  <td>
                    <Etiqueta valor={a.resolucion || "Resuelta"} />
                  </td>
                  <td>{a.fecha}</td>
                  <td>{a.atencion || "15 min"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!items.length && <p style={{ padding: 20 }}>No hay alertas con esos filtros.</p>}
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", padding: 20, flexWrap: "wrap", gap: 15 }}>
          <span style={{ color: C.muted }}>
            Mostrando {items.length ? pagina * 7 + 1 : 0}–{Math.min((pagina + 1) * 7, items.length)} de {items.length} alertas cerradas
          </span>
          <div style={{ display: "flex", gap: 10 }}>
            <button style={btn} onClick={() => setPagina((v) => v - 1)} disabled={!pagina}>
              Anterior
            </button>
            <button style={btn} onClick={() => setPagina((v) => v + 1)} disabled={(pagina + 1) * 7 >= items.length}>
              Siguiente
            </button>
          </div>
        </div>
      </section>
    </>
  );
}