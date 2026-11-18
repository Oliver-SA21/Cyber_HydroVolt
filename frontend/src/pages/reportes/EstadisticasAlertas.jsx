import {
  Cabecera,
  Metrica,
  Barra,
  Etiqueta,
  panel,
  C,
} from "../centro_alertas/UI.jsx";
export default function EstadisticasAlertas({ onBack }) {
  return (
    <>
      <Cabecera
        titulo="Reportes › Estadísticas de alertas"
        onBack={onBack}
        subtitulo="Últimos 7 días"
      />
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4,1fr)",
          gap: 20,
          marginBottom: 29,
        }}
        className="r-metrics"
      >
        <Metrica label="Alertas totales" value="35" />
        <Metrica label="Operativas" value="21" />
        <Metrica label="Ciberseguridad" value="14" color="#bd3434" />
        <Metrica label="Tiempo prom. atención" value="18 min" />
      </div>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1.5fr 1fr",
          gap: 25,
          marginBottom: 25,
        }}
        className="r-grid"
      >
        <section style={panel}>
          <h2 style={{ fontSize: 19, fontWeight: 400 }}>Alertas por día</h2>
          <div
            style={{
              display: "flex",
              height: 290,
              alignItems: "flex-end",
              justifyContent: "space-evenly",
              borderBottom: `1px solid ${C.border}`,
              gap: 15,
              marginTop: 24,
            }}
          >
            {[4, 6, 5, 8, 3, 5, 4].map((n, i) => (
              <div
                key={i}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "flex-end",
                  height: "100%",
                  width: "12%",
                }}
              >
                <div
                  title={`${n} alertas`}
                  className="anim-barra-v"
                  style={{
                    background: "#398cdd",
                    height: `${n * 11}%`,
                    width: "80%",
                    animationDelay: `${0.15 + i * 0.07}s`,
                  }}
                />
                <span style={{ fontSize: 14, color: C.muted, padding: 9 }}>
                  {["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"][i]}
                </span>
              </div>
            ))}
          </div>
        </section>
        <section style={panel}>
          <h2 style={{ fontSize: 19, fontWeight: 400 }}>Por nivel de riesgo</h2>
          <Barra label="Alta" value={28} color="#e54c4c" />
          <Barra label="Media" value={45} color="#ffa01c" />
          <Barra label="Baja" value={27} />
          <h2 style={{ fontSize: 19, fontWeight: 400, marginTop: 35 }}>
            Por tipo
          </h2>
          <Barra label="Operativas" value={60} />
          <Barra label="Ciberseguridad" value={40} color="#e54c4c" />
        </section>
      </div>
      <section style={{ ...panel, padding: 0 }}>
        <h2 style={{ padding: "23px 25px 4px", fontSize: 19, fontWeight: 400 }}>
          Componentes con más alertas
        </h2>
        <table style={{ borderCollapse: "collapse", width: "100%" }}>
          <thead>
            <tr style={{ background: C.gray }}>
              {["Componente", "Alertas", "Tipo principal", "Última alerta"].map(
                (s) => (
                  <th
                    key={s}
                    style={{ padding: 15, fontWeight: 400, textAlign: "left" }}
                  >
                    {s}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {[
              ["Turbina 1", 9, "Operativa", "26/10 14:06"],
              ["Sensor S4 (RPM)", 6, "Ciberseguridad", "26/10 13:58"],
              ["Accesos (usuario admin)", 5, "Ciberseguridad", "26/10 14:05"],
              ["Conducción", 3, "Operativa", "25/10 16:40"],
            ].map((x) => (
              <tr key={x[0]}>
                {x.map((s, i) => (
                  <td
                    key={i}
                    style={{
                      padding: 15,
                      borderBottom: `1px solid ${C.border}`,
                    }}
                  >
                    {s}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <style>{`@media(max-width:1100px){.r-grid{grid-template-columns:1fr!important}.r-metrics{grid-template-columns:repeat(2,1fr)!important}}`}</style>
    </>
  );
}