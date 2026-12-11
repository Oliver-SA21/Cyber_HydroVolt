import { Router } from 'express';
import { db } from '../config/database.js';
import { autenticarSesion } from '../middlewares/auth.js';

const router = Router();
router.use(autenticarSesion);
const ROLES_LECTURA = new Set(['ADMIN', 'ANALISTA', 'OPERADOR']);
router.use((req, res, next) => ROLES_LECTURA.has(req.usuario?.role_code)
  ? next() : res.status(403).json({ error: 'Sin permiso para consultar Monitoreo.' }));

const SENSOR_COLUMNS = `s.sensor_id, s.sensor_code, s.sensor_name, s.measurement_type,
  s.unit_symbol, s.is_active, a.asset_id, a.asset_code, a.asset_name,
  a.asset_type, a.operational_status`;

router.get('/activos', async (_req, res, next) => {
  try {
    const [rows] = await db.execute(`SELECT a.asset_id, a.asset_code, a.asset_name,
      a.asset_type, a.operational_status, a.description, p.plant_name
      FROM tb_assets a JOIN tb_plants p ON p.plant_id = a.plant_id
      WHERE p.plant_code = 'CHV-001' ORDER BY a.asset_id`);
    res.json({ activos: rows });
  } catch (e) { next(e); }
});

router.get('/sensores', async (_req, res, next) => {
  try {
    const [rows] = await db.execute(`SELECT ${SENSOR_COLUMNS}
      FROM tb_sensors s JOIN tb_assets a ON a.asset_id = s.asset_id
      JOIN tb_plants p ON p.plant_id = a.plant_id
      WHERE p.plant_code = 'CHV-001' ORDER BY s.sensor_id`);
    res.json({ sensores: rows });
  } catch (e) { next(e); }
});

// Última lectura VALIDADA de cada sensor. Captured_at indica cuándo ocurrió, no cuándo se consultó.
router.get('/lecturas/actuales', async (_req, res, next) => {
  try {
    const [rows] = await db.execute(`
      SELECT ${SENSOR_COLUMNS}, m.measurement_id, m.measured_value,
        m.captured_at, m.received_at, m.data_origin, m.quality_status,
        ds.source_name, ds.source_type
      FROM tb_sensors s
      JOIN tb_assets a ON a.asset_id = s.asset_id
      JOIN tb_plants p ON p.plant_id = a.plant_id
      LEFT JOIN tb_measurements m ON m.measurement_id = (
        SELECT m2.measurement_id FROM tb_measurements m2
        WHERE m2.sensor_id = s.sensor_id AND m2.quality_status = 'valid'
        ORDER BY m2.captured_at DESC, m2.measurement_id DESC LIMIT 1
      )
      LEFT JOIN tb_data_sources ds ON ds.source_id = m.source_id
      WHERE p.plant_code = 'CHV-001' ORDER BY s.sensor_id`);
    res.json({ lecturas: rows, consultado_en: new Date().toISOString() });
  } catch (e) { next(e); }
});

router.get('/lecturas/historial', async (req, res, next) => {
  try {
    const sensorCode = String(req.query.sensor || '').trim();
    const hours = Number(req.query.horas || 1);
    if (!/^[A-Z0-9-]{2,50}$/i.test(sensorCode) || ![1, 6, 24, 168].includes(hours)) {
      return res.status(400).json({ error: 'Sensor o período no válido.' });
    }
    // Limitar el tamaño de respuesta: máximo 300 muestras del período solicitado.
    const since = new Date(Date.now() - hours * 3600000);
    const [rows] = await db.execute(`
      SELECT m.measurement_id, s.sensor_code, m.measured_value, m.captured_at,
        m.data_origin, m.quality_status, ds.source_name
      FROM tb_measurements m
      JOIN tb_sensors s ON s.sensor_id = m.sensor_id
      JOIN tb_assets a ON a.asset_id = s.asset_id
      JOIN tb_plants p ON p.plant_id = a.plant_id
      JOIN tb_data_sources ds ON ds.source_id = m.source_id
      WHERE p.plant_code = 'CHV-001' AND s.sensor_code = ?
        AND m.captured_at >= ? AND m.quality_status = 'valid'
      ORDER BY m.captured_at DESC, m.measurement_id DESC LIMIT 300`,
      [sensorCode, since]);
    res.json({ sensor: sensorCode, horas: hours, lecturas: rows.reverse() });
  } catch (e) { next(e); }
});

router.get('/umbrales', async (_req, res, next) => {
  try {
    const [rows] = await db.execute(`SELECT s.sensor_code, s.sensor_name,
      s.unit_symbol, t.min_warning, t.max_warning, t.min_critical, t.max_critical,
      t.updated_at
      FROM tb_sensors s JOIN tb_assets a ON a.asset_id = s.asset_id
      JOIN tb_plants p ON p.plant_id = a.plant_id
      LEFT JOIN tb_sensor_thresholds t ON t.sensor_id = s.sensor_id
      WHERE p.plant_code = 'CHV-001' ORDER BY s.sensor_id`);
    res.json({ umbrales: rows });
  } catch (e) { next(e); }
});

export default router;
