import React, { useEffect, useMemo, useState } from "react";
import { Title, Pill, logTone } from "./Elementos.jsx";
import { exportarExcel } from "../../utils/exportarExcel.js";

const fechaVisual = (iso) => {
  if (!iso) return "—";
  const [date = "", time = ""] = iso.split(" ");
  const [year, month, day] = date.split("-");
  return `${day}/${month}/${year} ${time}`;
};
const toRow = (x) => ({
  id: x.id,
  date: fechaVisual(x.occurred_at),
  day: (x.occurred_at || "").slice(0, 10),
  user: x.username,
  ip: x.ip,
  origin: "Aplicación web",
  result: x.result === "success" ? "Exitoso" : x.result === "blocked" ? "Bloqueado" : "Fallido",
});

export default function RegistroAccesos({ onBack, onIp }) {
  const [data, setData] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");
  const [res, setRes] = useState("todos");
  const [usr, setUsr] = useState("todos");
  const [date, setDate] = useState("todos");
  const [page, setPage] = useState(0);
  const [orden, setOrden] = useState({ k: null, d: 1 });

  useEffect(() => {
    let mounted = true;
    async function cargar() {
      try {
        const response = await fetch("/api/accesos", { credentials: "same-origin", cache: "no-store" });
        const json = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(json.error || `No se pudieron consultar accesos (${response.status})`);
        if (mounted) { setData((json.accesos || []).map(toRow)); setError(""); }
      } catch (e) { if (mounted) setError(e.message); }
      finally { if (mounted) setLoading(false); }
    }
    cargar();
    const interval = setInterval(cargar, 15000);
    return () => { mounted = false; clearInterval(interval); };
  }, []);

  const rows = useMemo(() => {
    const filtered = data.filter(x =>
      `${x.user} ${x.ip}`.toLowerCase().includes(q.toLowerCase()) &&
      (res === "todos" || x.result === res) &&
      (usr === "todos" || x.user === usr) &&
      (date === "todos" || x.day === date)
    );
    if (!orden.k) return filtered;
    return [...filtered].sort((a,b) => String(a[orden.k]).localeCompare(String(b[orden.k]), "es", {numeric:true}) * orden.d);
  }, [data, q, res, usr, date, orden]);
  const pages = Math.max(1, Math.ceil(rows.length / 7));
  const safePage = Math.min(page, pages - 1);
  const visible = rows.slice(safePage*7, safePage*7+7);
  const limpiar = () => {setQ("");setRes("todos");setUsr("todos");setDate("todos");setPage(0);};
  const ordenar = k => {setOrden(o => o.k === k ? {k,d:-o.d} : {k,d:1});setPage(0);};
  const th = (k, title) => <th aria-sort={orden.k===k ? (orden.d===1 ? "ascending":"descending") : "none"}><button type="button" className="cy-sort" onClick={()=>ordenar(k)}>{title}<span aria-hidden="true"> {orden.k===k ? (orden.d===1 ? "▲":"▼") : "↕"}</span></button></th>;
  const exportar = () => exportarExcel({
    datos: rows.map(x => ({ "Fecha y hora":x.date, Usuario:x.user, IP:x.ip, Origen:x.origin, Resultado:x.result })),
    nombreArchivo:"registro_accesos_mysql", nombreHoja:"Registro Accesos", modulo:"ciberseguridad",
    esCritico: x => x.Resultado !== "Exitoso",
  });

  return <>
    <Title detail="Registro de accesos" onBack={onBack} aside="" />
    <div className="cy-filters">
      <input aria-label="Buscar usuario o IP" placeholder="Buscar usuario o IP" value={q} onChange={e=>{setQ(e.target.value);setPage(0);}}/>
      <select aria-label="Filtrar por resultado" value={res} onChange={e=>{setRes(e.target.value);setPage(0);}}><option value="todos">Resultado</option>{["Fallido","Exitoso","Bloqueado"].map(v=><option key={v} value={v}>{v}</option>)}</select>
      <select aria-label="Filtrar por usuario" value={usr} onChange={e=>{setUsr(e.target.value);setPage(0);}}><option value="todos">Usuario</option>{[...new Set(data.map(x=>x.user))].map(v=><option key={v} value={v}>{v}</option>)}</select>
      <select aria-label="Filtrar por fecha" value={date} onChange={e=>{setDate(e.target.value);setPage(0);}}><option value="todos">Fecha</option>{[...new Set(data.map(x=>x.day))].filter(Boolean).map(v=><option key={v} value={v}>{v}</option>)}</select>
      {(q || res!=="todos" || usr!=="todos" || date!=="todos") && <button type="button" onClick={limpiar}>Limpiar filtros</button>}
      <button className="cy-export" type="button" onClick={exportar} disabled={!rows.length}>Exportar registro (Excel)</button>
    </div>
    {error && <p role="alert" className="cy-muted" style={{color:"#c83239"}}>{error}</p>}
    <section className="cy-panel cy-access-panel">
      <div className="cy-scroll"><table className="cy-table"><thead><tr>{th("date","Fecha y hora")}{th("user","Usuario")}{th("ip","IP")}{th("origin","Origen")}{th("result","Resultado")}<th></th></tr></thead><tbody>
        {visible.map(x=><tr key={x.id}><td>{x.date}</td><td>{x.user}</td><td>{x.ip}</td><td>{x.origin}</td><td><Pill tone={logTone(x.result)}>{x.result}</Pill></td><td><button className="cy-text-btn" type="button" onClick={()=>onIp(x.ip)}>Ver ›</button></td></tr>)}
        {!visible.length && <tr><td colSpan="6">{loading ? "Consultando MySQL…" : "Sin accesos registrados"}</td></tr>}
      </tbody></table></div>
      <div className="cy-pagination"><span>Mostrando {rows.length ? safePage*7+1 : 0}–{Math.min((safePage+1)*7,rows.length)} de {rows.length} accesos registrados en MySQL (máximo 500)</span><div><button disabled={safePage===0} onClick={()=>setPage(p=>Math.max(0,p-1))}>Anterior</button><button disabled={safePage>=pages-1} onClick={()=>setPage(p=>p+1)}>Siguiente</button></div></div>
    </section>
  </>;
}
