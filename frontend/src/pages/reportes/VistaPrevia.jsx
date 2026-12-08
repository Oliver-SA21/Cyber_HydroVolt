import {
  Cabecera,
  Etiqueta,
  btn,
  blueBtn,
  Graph,
  panel,
  C,
} from "../centro_alertas/UI.jsx";
export default function VistaPrevia({ config, onBack, onCSV, onPDF }) {
  return (
    <>
      <Cabecera titulo="Reportes › Vista previa" onBack={onBack} />
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          gap: 12,
          flexWrap: "wrap",
          marginBottom: 20,
        }}
      >
        <button style={btn} onClick={onBack}>
          ← Volver
        </button>
        <div style={{ display: "flex", gap: 12 }}>
          <button style={btn} onClick={onCSV}>
            Descargar CSV
          </button>
          <button style={blueBtn} onClick={onPDF}>
            Guardar como PDF (imprimir)
          </button>
        </div>
      </div>
      <section style={{ background: C.gray, borderRadius: 12, padding: 20 }}>
        <article
          id="ch-reporte-imprimible"
          className="anim-hoja"
          style={{
            background: "white",
            maxWidth: 840,
            margin: "auto",
            padding: 37,
            border: `1px solid ${C.border}`,
            borderRadius: 8,
            minHeight: 720,
          }}
        >
          <h2 style={{ fontSize: 24, fontWeight: 400, margin: "0 0 9px" }}>
            Reporte de {config.tipo.toLowerCase()}
          </h2>
          <p style={{ color: C.muted, margin: "0 0 22px" }}>
            Central Hidroeléctrica Cyber-HydroVolt · {config.periodo} · Datos
            simulados
          </p>
          <hr style={{ border: 0, borderTop: `1px solid ${C.border}` }} />
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(4,1fr)",
              gap: 15,
              margin: "18px 0 27px",
            }}
          >
            {[
              ["Potencia media", "73.8 MW"],
              ["Alertas", "35"],
              ["Accesos fallidos", "18"],
              ["Disponibilidad", "99.2 %"],
            ].map(([a, b]) => (
              <div
                key={a}
                style={{ background: C.gray, padding: 15, borderRadius: 8 }}
              >
                <div style={{ color: C.muted, fontSize: 14 }}>{a}</div>
                <strong style={{ fontSize: 22, fontWeight: 400 }}>{b}</strong>
              </div>
            ))}
          </div>
          <h3 style={{ fontWeight: 400 }}>Potencia generada (MW)</h3>
          <Graph
            points={[35, 43, 39, 51, 48, 54, 51, 58, 55, 52, 48, 51, 44, 54]}
            hot={8}
            threshold={100}
          />
          <table style={{ borderCollapse: "collapse", width: "100%" }}>
            <thead>
              <tr style={{ background: C.gray }}>
                {["Fecha", "Evento", "Tipo", "Riesgo"].map((x) => (
                  <th
                    key={x}
                    style={{ textAlign: "left", padding: 13, fontWeight: 400 }}
                  >
                    {x}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[
                ["26/10", "Temperatura Turbina 1", "Operativa", "Alta"],
                ["26/10", "Accesos fallidos x5", "Ciber", "Alta"],
                ["25/10", "Variación de presión", "Operativa", "Media"],
              ].map((a, i) => (
                <tr key={i} style={{ borderBottom: `1px solid ${C.border}` }}>
                  {a.map((x, j) => (
                    <td key={j} style={{ padding: 12 }}>
                      {j === 3 ? <Etiqueta valor={x} /> : x}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <p
            style={{
              textAlign: "right",
              color: C.muted,
              marginTop: 45,
              fontSize: 13,
            }}
          >
            Vista previa de demostración · Página 1
          </p>
        </article>
      </section>
      <style>{`@media print{body *{visibility:hidden!important}#ch-reporte-imprimible,#ch-reporte-imprimible *{visibility:visible!important}#ch-reporte-imprimible{position:absolute;left:0;top:0;max-width:none!important;border:0!important;width:100%!important} }`}</style>
    </>
  );
}