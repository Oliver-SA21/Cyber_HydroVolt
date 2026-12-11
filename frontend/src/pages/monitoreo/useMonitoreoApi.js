import { useEffect, useState } from 'react';

export function useMonitoreoApi() {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [checkedAt, setCheckedAt] = useState(null);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch('/api/monitoreo/lecturas/actuales', {
          credentials: 'same-origin', signal: controller.signal,
        });
        if (!response.ok) throw new Error(`No se pudo consultar Monitoreo (${response.status})`);
        const data = await response.json();
        if (!active) return;
        setRows(data.lecturas || []);
        setCheckedAt(new Date());
        setError('');
      } catch (e) {
        if (active && e.name !== 'AbortError') setError(e.message);
      } finally { if (active) setLoading(false); }
    }
    load();
    const timer = setInterval(load, 5000); // Consulta; no implica llegada de lecturas nuevas.
    return () => { active = false; clearInterval(timer); controller.abort(); };
  }, []);

  const byCode = (code) => rows.find((r) => r.sensor_code === code);
  return { rows, byCode, error, loading, checkedAt };
}

export function useSensorHistory(sensorCode, hours = 1) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState('');
  useEffect(() => {
    if (!sensorCode) { setItems([]); return; }
    const controller = new AbortController();
    let active = true;
    const load = async () => {
      try {
        const response = await fetch(`/api/monitoreo/lecturas/historial?sensor=${encodeURIComponent(sensorCode)}&horas=${hours}`, {
          credentials: 'same-origin', signal: controller.signal,
        });
        if (!response.ok) throw new Error(`Error consultando historial (${response.status})`);
        const result = await response.json();
        if (active) { setItems(result.lecturas || []); setError(''); }
      } catch (e) { if (active && e.name !== 'AbortError') setError(e.message); }
    };
    load();
    const timer = setInterval(load, 15000);
    return () => { active = false; clearInterval(timer); controller.abort(); };
  }, [sensorCode, hours]);
  return { items, error };
}

export function formatValue(sensor) {
  if (sensor?.measured_value == null) return '—';
  return String(Number(sensor.measured_value));
}
export function sourceLabel(rows) {
  const present = rows.filter(r => r.measured_value != null);
  if (!present.length) return 'Sin mediciones registradas';
  const origins = new Set(present.map(r => r.data_origin));
  return origins.size === 1 && origins.has('real') ? 'Datos de origen real' :
    origins.size === 1 && origins.has('simulated') ? 'Datos simulados guardados' : 'Datos reales y simulados';
}
