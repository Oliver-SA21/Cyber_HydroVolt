import { useMemo } from 'react';
import { useSensorHistory } from './useMonitoreoApi.js';
import { Graph } from './Monitoreo.jsx';

// La gráfica no representa información cuando aún no hay registros.
export default function MonitoreoData({ sensorCode, unit = '', nombre = 'Valor', compareCode, threshold, hours = 1 }) {
  const { items, error } = useSensorHistory(sensorCode, hours);
  const comparison = useSensorHistory(compareCode || '', hours);
  const series = useMemo(() => items.map(x => Number(x.measured_value)).filter(Number.isFinite), [items]);
  const other = comparison.items.map(x => Number(x.measured_value)).filter(Number.isFinite);
  if (error) return <p className="mon-muted" role="alert">{error}</p>;
  if (series.length < 2) return <p className="mon-muted">Sin historial suficiente para graficar. Se requieren al menos dos lecturas registradas.</p>;
  const compare = compareCode && other.length === series.length ? other : undefined;
  const joined = compare ? [...series, ...compare] : series;
  const min = Math.min(...joined), max = Math.max(...joined);
  const pad = Math.max((max - min) * .15, 1);
  const origins = new Set(items.map(x => x.data_origin));
  return <>
    <Graph data={series} compare={compare} min={min - pad} max={max + pad} unit={unit}
      nombre={nombre} threshold={threshold} times={items.map(x => x.captured_at)} label={`Historial almacenado de ${nombre}`} />
    <p className="mon-muted" style={{ marginTop: 8 }}>
      {origins.size === 1 && origins.has('real') ? 'Origen: datos reales' :
       origins.size === 1 && origins.has('simulated') ? 'Origen: simulación' : 'Origen: datos mixtos'}
      {' · '}Últimas {series.length} lecturas (período solicitado: {hours} h)
    </p>
  </>;
}
